"""Runs every case of destructive.spec.json against destructive.py, plus the junction-escape check
and the hook stdin/stdout contract. Run: python core/guards/test_destructive.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import destructive  # noqa: E402

SPEC = json.loads((HERE / "destructive.spec.json").read_text(encoding="utf-8"))
SCRIPT = HERE / "destructive.py"


def tokens() -> dict:
    tmp = destructive.canonical(os.path.abspath(tempfile.gettempdir())).replace("\\", "/")
    root = Path(tmp).anchor.replace("\\", "/")
    return {"{TMP}": tmp, "{PROJ}": root + "guard-test-project", "{ROOT}": root}


def fill(s: str, toks: dict) -> str:
    for k, v in toks.items():
        s = s.replace(k, v)
    return s


class SpecCases(unittest.TestCase):
    def test_cases(self):
        toks = tokens()
        defaults = SPEC["case_defaults"]
        self.assertGreater(len(SPEC["cases"]), 0)
        for case in SPEC["cases"]:
            command = fill(case["command"], toks)
            cwd = fill(case.get("cwd", defaults["cwd"]), toks)
            allow_temp = case.get("temp_exception", defaults["temp_exception"])
            with self.subTest(command=command, cwd=cwd):
                hit = destructive.find_violation(command, cwd, allow_temp)
                if case["expect"] == "allow":
                    self.assertIsNone(hit)
                else:
                    self.assertIsNotNone(hit)
                    if "reason" in case:
                        self.assertEqual(hit, case["reason"])


class JunctionEscape(unittest.TestCase):
    def test_link_inside_temp_pointing_outside_is_not_temp(self):
        # The link target lives next to this file (outside the OS temp dir); removed on exit.
        with tempfile.TemporaryDirectory(dir=HERE) as outside_root, tempfile.TemporaryDirectory() as tmp:
            outside = Path(outside_root) / "victim"
            outside.mkdir()
            link = Path(tmp) / "link"
            try:
                if os.name == "nt":
                    r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)], capture_output=True)
                    if r.returncode != 0:
                        raise OSError(r.stderr)
                else:
                    os.symlink(outside, link, target_is_directory=True)
            except OSError as e:
                self.skipTest(f"cannot create link: {e}")
            real_tmp = destructive.lc(destructive.canonical(os.path.abspath(tempfile.gettempdir())))
            if destructive.lc(destructive.canonical(str(outside))).startswith(real_tmp):
                self.skipTest("kit dir is inside temp on this machine")
            self.assertEqual(destructive.find_violation(f'rm -rf "{link}"', str(link.parent)), "rm recursive")
            self.assertEqual(destructive.find_violation("rm -rf victim", str(link)), "rm recursive")


def run_hook(payload: dict, env_extra=None):
    env = dict(os.environ)
    env.pop(destructive.ENV_DISABLE, None)
    env.update(env_extra or {})
    return subprocess.run([sys.executable, str(SCRIPT)], input=json.dumps(payload), capture_output=True,
                          text=True, env=env)


class HookContract(unittest.TestCase):
    PROJ = tokens()["{PROJ}"]

    def check_block(self, payload):
        r = run_hook(payload)
        self.assertEqual(r.returncode, 2, r.stderr)
        expected = SPEC["message"].format(pattern="git stash")
        self.assertEqual(r.stderr.strip(), expected)
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "PreToolUse")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertEqual(out["permissionDecisionReason"], expected)

    def test_claude_code_payload_blocks(self):
        self.check_block({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": self.PROJ,
                          "tool_input": {"command": "git stash"}})

    def test_bare_payload_blocks(self):
        self.check_block({"command": "git stash", "cwd": self.PROJ})

    def test_allow(self):
        for payload in ({"tool_name": "Bash", "cwd": self.PROJ, "tool_input": {"command": "git status"}},
                        {"command": "git status"},
                        {"tool_name": "Edit", "tool_input": {"file_path": "x"}}):
            r = run_hook(payload)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, "")

    def test_tool_input_cwd_in_temp_allows(self):
        tmp = tokens()["{TMP}"]
        r = run_hook({"cwd": self.PROJ, "tool_input": {"command": "rm -rf build", "cwd": tmp + "/guard-x"}})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_env_disables_temp_exception(self):
        tmp = tokens()["{TMP}"]
        r = run_hook({"cwd": tmp + "/guard-x", "command": "rm -rf build"}, {destructive.ENV_DISABLE: "1"})
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
