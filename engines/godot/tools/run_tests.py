#!/usr/bin/env python3
"""Run Godot automated tests headless and judge them from the JUnit XML report.

Frameworks: gdUnit4 (default) or GUT. The verdict never comes from the Godot exit
code alone, because both frameworks exit 0 when they found no tests, and GUT also
exits 0 when the project's classes are not imported yet. The XML decides.

Exit codes:
  0  PASS     report found, tests > 0, no failure and no error
  1  FAIL     report found, at least one failure or error
  2  INVALID  no report, zero tests, script errors, timeout, Godot missing

Usage:
  python run_tests.py run --godot <godot.exe> --project <dir> [--framework gdunit4|gut]
                          [--add res://test] [--ignore NAME] [--report-dir DIR]
                          [--timeout 900] [-- extra args for the framework]
  python run_tests.py parse <results.xml>

Env fallbacks: GODOT_BIN for --godot (gdUnit4 uses the same name), GODOT_PROJECT_DIR for --project.
Python 3.11+, standard library only.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

EXIT_PASS, EXIT_FAIL, EXIT_INVALID = 0, 1, 2

# gdUnit4 return codes, from addons/gdUnit4/src/core/runners/GdUnitTestSessionRunner.gd (master, 2026-11-08)
GDUNIT_CODES = {
    0: "success",
    100: "test failures or errors",
    101: "warnings (orphan nodes)",
    104: "Godot version not supported by this gdUnit4",
    105: "script errors during test discovery",
}


@dataclass
class Summary:
    tests: int = 0
    failures: int = 0
    errors: int = 0
    skipped: int = 0
    failed_cases: list[str] = field(default_factory=list)

    @property
    def verdict(self) -> str:
        if self.tests == 0:
            return "INVALID"
        return "FAIL" if (self.failures or self.errors) else "PASS"


def parse_junit(path: Path) -> Summary:
    """Count from <testcase> children, not from header attributes.

    gdUnit4 writes no `errors` attribute on <testsuites>; GUT writes no `errors` at all and
    marks pending tests as <skipped>. Counting the cases works for both.
    """
    root = ET.parse(path).getroot()
    s = Summary()
    for case in root.iter("testcase"):
        s.tests += 1
        name = f"{case.get('classname', '?')}::{case.get('name', '?')}"
        failure = case.find("failure")
        error = case.find("error")
        if failure is not None or error is not None:
            node = failure if failure is not None else error
            if failure is not None:
                s.failures += 1
            else:
                s.errors += 1
            first = (node.get("message") or "").strip()
            body = (node.text or "").strip().splitlines()
            detail = body[0].strip() if body else ""
            s.failed_cases.append(f"{name} | {first} | {detail}".rstrip(" |"))
        elif case.find("skipped") is not None:
            s.skipped += 1
    return s


def print_summary(s: Summary, report: Path) -> int:
    print(f"RESULT={s.verdict} tests={s.tests} failures={s.failures} errors={s.errors} "
          f"skipped={s.skipped} report={report.as_posix()}")
    for line in s.failed_cases:
        print(f"FAILED {line}")
    if s.verdict == "INVALID":
        print("INVALID: the report has zero test cases (wrong --add path, tests not imported, or no tests).")
        return EXIT_INVALID
    return EXIT_FAIL if s.verdict == "FAIL" else EXIT_PASS


def newest_report(report_dir: Path, since: float) -> Path | None:
    found = [p for p in report_dir.rglob("*.xml") if p.stat().st_mtime >= since - 1]
    return max(found, key=lambda p: p.stat().st_mtime) if found else None


def build_command(a: argparse.Namespace, report_dir: Path) -> list[str]:
    godot = a.godot
    base = [godot, "--headless", "--path", str(a.project)]
    if a.framework == "gdunit4":
        # --remote-debug to port 0 keeps Godot out of its interactive stdout debugger
        # on parse errors (same trick as gdUnit4's own runtest.cmd).
        cmd = base + ["-s", "-d", "--remote-debug", "tcp://127.0.0.1:0",
                      "res://addons/gdUnit4/bin/GdUnitCmdTool.gd"]
        for p in a.add:
            cmd += ["-a", p]
        for p in a.ignore:
            cmd += ["-i", p]
        cmd += ["-c", "-rd", str(report_dir), "-rc", "1"]
    else:
        xml = report_dir / "gut_results.xml"
        cmd = base + ["-s", "res://addons/gut/gut_cmdln.gd", "-gexit", "-ginclude_subdirs",
                      f"-gjunit_xml_file={xml}"]
        for p in a.add:
            cmd.append(f"-gdir={p}")
        # GUT has no ignore list; -gselect narrows instead.
        if a.ignore:
            print("NOTE: --ignore is not supported for GUT; use -gselect after --.")
    return cmd + a.extra


def cmd_run(a: argparse.Namespace) -> int:
    a.godot = a.godot or os.environ.get("GODOT_BIN")
    a.project = Path(a.project or os.environ.get("GODOT_PROJECT_DIR", "")).resolve()
    if not a.godot or not Path(a.godot).exists():
        print(f"INVALID: Godot executable not found: {a.godot!r} (pass --godot or set GODOT_BIN)")
        return EXIT_INVALID
    if not (a.project / "project.godot").exists():
        print(f"INVALID: no project.godot in {a.project}")
        return EXIT_INVALID
    addon = "addons/gdUnit4" if a.framework == "gdunit4" else "addons/gut"
    if not (a.project / addon).is_dir():
        print(f"INVALID: {addon} is not installed in {a.project}")
        return EXIT_INVALID
    if not (a.project / ".godot").is_dir():
        print("INVALID: .godot/ import cache missing. Ask the Lead to run "
              "godot_editor.py refresh (fresh clone or deleted cache).")
        return EXIT_INVALID
    a.add = a.add or ["res://test"]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    report_dir = Path(a.report_dir or Path.cwd() / ".qa" / "godot-tests" / stamp).resolve()
    report_dir.mkdir(parents=True, exist_ok=True)
    cmd = build_command(a, report_dir)
    log = report_dir / "godot_stdout.log"
    print("RUN " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
    started = time.time()
    try:
        with log.open("w", encoding="utf-8", errors="replace") as fh:
            proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT,
                                  timeout=a.timeout)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        print(f"INVALID: timeout after {a.timeout}s (hung test or debugger prompt). Log: {log.as_posix()}")
        return EXIT_INVALID
    print(f"GODOT_EXIT={code}" + (f" ({GDUNIT_CODES[code]})" if a.framework == "gdunit4" and code in GDUNIT_CODES else ""))
    print(f"LOG={log.as_posix()}")
    if a.framework == "gdunit4" and code in (104, 105):
        print("INVALID: gdUnit4 stopped before running tests; read the log for the script error.")
        return EXIT_INVALID
    report = newest_report(report_dir, started)
    if report is None:
        print("INVALID: no JUnit XML written. Read the log (missing import, parse error, wrong addon version).")
        return EXIT_INVALID
    result = print_summary(parse_junit(report), report)
    if result == EXIT_PASS and a.framework == "gdunit4" and code == 101:
        print("WARNING: gdUnit4 reported orphan nodes (exit 101). Tests passed; list the leak as a non-blocking finding.")
    if result == EXIT_PASS and code not in (0, 101):
        print(f"INVALID: report says PASS but Godot exited {code}; treat as not passed and read the log.")
        return EXIT_INVALID
    return result


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run tests headless and judge the JUnit report")
    r.add_argument("--godot", help="Godot editor executable (absolute path); env GODOT_BIN")
    r.add_argument("--project", help="folder holding project.godot; env GODOT_PROJECT_DIR")
    r.add_argument("--framework", choices=["gdunit4", "gut"], default="gdunit4")
    r.add_argument("--add", action="append", default=[], help="test dir or suite (res://...), repeatable")
    r.add_argument("--ignore", action="append", default=[], help="gdUnit4 suite or suite:test to skip")
    r.add_argument("--report-dir", help="output dir (default ./.qa/godot-tests/<stamp>, outside res://)")
    r.add_argument("--timeout", type=int, default=900, help="seconds before the run is killed (default 900)")
    r.add_argument("extra", nargs="*", help="after --: passed to the framework unchanged")
    q = sub.add_parser("parse", help="summarise an existing JUnit XML file")
    q.add_argument("xml", type=Path)
    a = p.parse_args()
    if a.cmd == "parse":
        if not a.xml.exists():
            print(f"INVALID: {a.xml} does not exist")
            return EXIT_INVALID
        try:
            return print_summary(parse_junit(a.xml), a.xml)
        except ET.ParseError as e:
            print(f"INVALID: not well-formed XML: {e}")
            return EXIT_INVALID
    return cmd_run(a)


if __name__ == "__main__":
    sys.exit(main())
