#!/usr/bin/env python3
"""Lead-only Unity "rebuild": compile the scripts in the running Editor, or open/restart it.

Subagents must never run this script (editor lifecycle belongs to the Lead, kit lesson L21).

Unity has no separate editor build: the Editor recompiles C# itself (domain reload). So the
Unity counterpart of the Unreal "close -> build -> reopen -> ready check" is:

  recompile (default)  Editor already open: `unity recompile --project-path P` (exit 0 ok,
                       6 compile errors, 7 no reachable Editor). With --open, an absent Editor
                       is opened first and awaited with `unity status --until-ready`.
  open                 `unity open P`, then `unity status --until-ready` (the ready check).
  restart              Package / settings changes that need a fresh Editor:
                       [save] -> `unity close P` -> `unity open P` -> `unity status --until-ready`
                       -> `unity recompile`. `unity close` exits WITHOUT saving, so restart
                       refuses to run unless you pass --save (runs `unity command editor save_all`
                       first) or --discard-unsaved (you accept losing unsaved scene edits).

Needs the official Unity CLI (`unity`, https://docs.unity.com/en-us/unity-cli) and the
`com.unity.pipeline` package in the project (`unity pipeline install --project-path P`).

Examples:
  python unity_lead_rebuild.py --project C:/Work/MyGame
  python unity_lead_rebuild.py --project C:/Work/MyGame --open --strict
  python unity_lead_rebuild.py --project C:/Work/MyGame --mode restart --save
  python unity_lead_rebuild.py --project C:/Work/MyGame --dry-run

Environment: UNITY_CLI (CLI executable, default `unity`), UNITY_PROJECT_PATH (default --project).

Exit codes: 0 compiled and ready; 1 compile errors; 2 bad arguments or CLI missing;
3 Editor not reachable / not ready (open it, or answer its dialog); 4 restart refused (no --save
or --discard-unsaved); other CLI failures pass through as 5.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

DRY_RUN = False


def run(cmd: list[str], timeout: int | None = None) -> tuple[int, str]:
    """Run one CLI call, echo it, return (exit code, stdout)."""
    print("$ " + " ".join(f'"{c}"' if " " in c else c for c in cmd), flush=True)
    if DRY_RUN:
        return 0, ""
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        print(f"  timed out after {timeout}s", file=sys.stderr)
        return 14, ""
    if proc.stderr.strip():
        print(proc.stderr.rstrip(), file=sys.stderr)
    return proc.returncode, proc.stdout


def editor_ready(cli: str, project: str) -> bool:
    """True when `unity status` reports a ready Editor for this project."""
    code, out = run([cli, "status", "--project-path", project, "--format", "json"], timeout=60)
    if DRY_RUN:
        return True
    if code != 0:
        return False
    try:
        doc = json.loads(out)
    except json.JSONDecodeError:
        return False
    items = (doc.get("data") or {}).get("items") or []
    return any(str(i.get("state", "")).lower() == "ready" for i in items)


def wait_ready(cli: str, project: str, timeout: int) -> int:
    code, out = run([cli, "status", "--until-ready", "--project-path", project,
                     "--timeout", str(timeout), "--format", "json"], timeout=timeout + 30)
    if code != 0:
        print("NOT READY: the Editor did not reach `ready`. Check for a modal dialog "
              "(`unity command editor dialog`), the 'Enter Safe Mode?' prompt (the user answers it), "
              "or a missing com.unity.pipeline package (STATUS_PIPELINE_LOAD_PENDING: focus the "
              "Editor window once).", file=sys.stderr)
        return 3
    return 0


def recompile(cli: str, project: str, strict: bool, timeout: int) -> int:
    cmd = [cli, "recompile", "--project-path", project, "--format", "json",
           "--timeout", str(timeout)]
    if strict:
        cmd.append("--strict")
    code, out = run(cmd, timeout=timeout + 30)
    if DRY_RUN:
        print("DRY RUN: no command executed")
        return 0
    errors: list = []
    warnings: list = []
    try:
        data = json.loads(out).get("data") or {}
        errors = data.get("errors") or []
        warnings = data.get("warnings") or []
    except (json.JSONDecodeError, AttributeError):
        pass
    for kind, rows in (("error", errors), ("warning", warnings)):
        for d in rows:
            if isinstance(d, dict):
                loc = f"{d.get('file', '?')}({d.get('line', '?')},{d.get('column', '?')})"
                print(f"{kind}: {loc} {d.get('code', '')} {d.get('message', '')}".rstrip())
            else:
                print(f"{kind}: {d}")
    if code == 0:
        print(f"REBUILD OK: compiled ({len(warnings)} warning(s))")
        return 0
    if code == 6:
        print(f"REBUILD FAILED: {len(errors)} compile error(s) (or several Editors: pass the "
              "right --project)")
        return 1
    if code == 7:
        print("REBUILD UNKNOWN: no reachable Editor (closed, hung, or booted into Safe Mode). "
              "Rerun with --open, or read <project>/Logs or the Editor log for CS errors.")
        return 3
    print(f"REBUILD UNKNOWN: unity recompile exited {code}")
    return 5


def main() -> int:
    global DRY_RUN
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=os.environ.get("UNITY_PROJECT_PATH"),
                    help="Unity project folder (the one holding Assets/ and ProjectSettings/)")
    ap.add_argument("--cli", default=os.environ.get("UNITY_CLI", "unity"),
                    help="Unity CLI executable (default: env UNITY_CLI or `unity`)")
    ap.add_argument("--mode", choices=["recompile", "open", "restart"], default="recompile")
    ap.add_argument("--open", action="store_true",
                    help="recompile mode: open the Editor first when none is ready")
    ap.add_argument("--save", action="store_true",
                    help="restart mode: save all dirty scenes/assets before closing")
    ap.add_argument("--discard-unsaved", action="store_true",
                    help="restart mode: close without saving (unsaved edits are lost)")
    ap.add_argument("--strict", action="store_true", help="warnings fail the recompile")
    ap.add_argument("--timeout", type=int, default=600,
                    help="seconds for ready waits and the recompile (default 600)")
    ap.add_argument("--dry-run", action="store_true", help="print the CLI calls, run nothing")
    a = ap.parse_args()
    DRY_RUN = a.dry_run

    if not a.project:
        ap.error("--project (or env UNITY_PROJECT_PATH) is required")
    project = os.path.abspath(a.project)
    if not a.dry_run:
        if not os.path.isdir(os.path.join(project, "ProjectSettings")):
            print(f"not a Unity project (no ProjectSettings/): {project}", file=sys.stderr)
            return 2
        if shutil.which(a.cli) is None:
            print(f"Unity CLI not found: {a.cli} (install: `winget install Unity.CLI`)",
                  file=sys.stderr)
            return 2

    if a.mode == "open":
        run([a.cli, "open", project], timeout=120)
        return wait_ready(a.cli, project, a.timeout)

    if a.mode == "restart":
        if not (a.save or a.discard_unsaved):
            print("RESTART REFUSED: `unity close` exits without saving. Pass --save or "
                  "--discard-unsaved (ask the user first when the Editor is theirs).",
                  file=sys.stderr)
            return 4
        if a.save:
            code, _ = run([a.cli, "command", "editor", "save_all", "--project-path", project],
                          timeout=120)
            if code != 0:
                print("save_all failed; not closing the Editor.", file=sys.stderr)
                return 5
        code, _ = run([a.cli, "close", project, "--timeout", "60"], timeout=120)
        if code != 0:
            print("unity close failed; the Editor may still hold Temp/UnityLockfile.",
                  file=sys.stderr)
            return 5
        run([a.cli, "open", project], timeout=120)
        rc = wait_ready(a.cli, project, a.timeout)
        if rc:
            return rc
        return recompile(a.cli, project, a.strict, a.timeout)

    # recompile (default)
    if not editor_ready(a.cli, project):
        if not a.open:
            print("NO EDITOR READY for this project. Rerun with --open (Lead only).",
                  file=sys.stderr)
            return 3
        run([a.cli, "open", project], timeout=120)
        rc = wait_ready(a.cli, project, a.timeout)
        if rc:
            return rc
    return recompile(a.cli, project, a.strict, a.timeout)


if __name__ == "__main__":
    sys.exit(main())
