#!/usr/bin/env python3
"""Run Unity Test Framework tests from the command line and summarize the NUnit 3 result.

Two backends:
  cli    (default) `unity test <project> --mode M --output F [--filter X]` through the official
         Unity CLI. Exit 0 pass, 8 tests failed, 6 no verdict, 14 timeout.
  batch  The Editor binary directly (no CLI installed):
         `<UNITY_EXE> -batchmode -projectPath P -runTests -testPlatform M -testResults F
          -logFile L [-testFilter X] [-assemblyNames A]`
         Never pass -quit with -runTests: the runner quits by itself and -quit can end the run
         before results are written (Unity Test Framework command-line reference).

Both backends start their OWN batch Editor, so both fail when the project is already open in an
Editor (one Editor per project, Temp/UnityLockfile). Never close the user's Editor to run tests:
on an open Editor, QA runs `unity command test run` instead (see engines/unity/testing.md).

The result file goes to <project>/Logs/QA/ by default: `Logs/` is ignored by the standard Unity
.gitignore, so the report never shows up as a project change.

Examples:
  python unity_test.py --project C:/Work/MyGame --mode EditMode
  python unity_test.py --project C:/Work/MyGame --mode PlayMode --filter "MyGame.Tests.Shop"
  python unity_test.py --project C:/Work/MyGame --backend batch --unity-exe "C:/Program Files/Unity/Hub/Editor/6000.3.0f1/Editor/Unity.exe"
  python unity_test.py --project C:/Work/MyGame --dry-run

Environment: UNITY_CLI (default `unity`), UNITY_EXE (batch backend), UNITY_PROJECT_PATH.

Exit codes: 0 passed; 1 tests failed; 2 no verdict (bad args, project open elsewhere, compile
error, crash, missing result file); 3 too few tests ran (filter matched nothing); 14 timeout.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=os.environ.get("UNITY_PROJECT_PATH"),
                    help="Unity project folder (holds Assets/ and ProjectSettings/)")
    ap.add_argument("--mode", choices=["EditMode", "PlayMode"], default="EditMode")
    ap.add_argument("--filter", default="",
                    help="test name filter: full names or a regex, semicolon-separated")
    ap.add_argument("--assembly", default="",
                    help="batch backend: -assemblyNames value (semicolon-separated)")
    ap.add_argument("--backend", choices=["cli", "batch"], default="cli")
    ap.add_argument("--cli", default=os.environ.get("UNITY_CLI", "unity"))
    ap.add_argument("--unity-exe", default=os.environ.get("UNITY_EXE", ""),
                    help="Editor binary for the batch backend")
    ap.add_argument("--out-dir", default="",
                    help="report folder (default <project>/Logs/QA)")
    ap.add_argument("--timeout", type=int, default=1800, help="seconds (default 1800)")
    ap.add_argument("--min-tests", type=int, default=1,
                    help="fewer executed tests than this is a failure (default 1)")
    ap.add_argument("--nographics", action="store_true",
                    help="pass -nographics (EditMode only; PlayMode tests that render need a GPU)")
    ap.add_argument("--dry-run", action="store_true", help="print the command, run nothing")
    a = ap.parse_args()

    if not a.project:
        ap.error("--project (or env UNITY_PROJECT_PATH) is required")
    project = Path(a.project).resolve()
    out_dir = Path(a.out_dir).resolve() if a.out_dir else project / "Logs" / "QA"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    result = out_dir / f"tests-{a.mode}-{stamp}.xml"
    log = out_dir / f"tests-{a.mode}-{stamp}.log"

    if a.backend == "cli":
        cmd = [a.cli, "test", str(project), "--mode", a.mode, "--output", str(result),
               "--timeout", str(a.timeout)]
        if a.filter:
            cmd += ["--filter", a.filter]
        extra = ["-nographics"] if a.nographics else []
        if a.assembly:
            extra += ["-assemblyNames", a.assembly]
        if extra:
            cmd += ["--"] + extra
    else:
        if not a.unity_exe and not a.dry_run:
            ap.error("--unity-exe (or env UNITY_EXE) is required for --backend batch")
        cmd = [a.unity_exe or "<UNITY_EXE>", "-batchmode", "-projectPath", str(project),
               "-runTests", "-testPlatform", a.mode, "-testResults", str(result),
               "-logFile", str(log)]
        if a.nographics:
            cmd.append("-nographics")
        if a.filter:
            cmd += ["-testFilter", a.filter]
        if a.assembly:
            cmd += ["-assemblyNames", a.assembly]

    print("$ " + " ".join(f'"{c}"' if " " in c else c for c in cmd), flush=True)
    print(f"result file: {result}")
    if a.dry_run:
        print("DRY RUN: nothing executed")
        return 0

    if not (project / "ProjectSettings").is_dir():
        print(f"NO VERDICT: not a Unity project (no ProjectSettings/): {project}", file=sys.stderr)
        return 2
    if a.backend == "cli" and shutil.which(a.cli) is None:
        print(f"NO VERDICT: Unity CLI not found: {a.cli}", file=sys.stderr)
        return 2
    if (project / "Temp" / "UnityLockfile").exists():
        print("note: Temp/UnityLockfile exists; an Editor probably has this project open. "
              "A batch run will be refused. Use `unity command test run` on that Editor.",
              file=sys.stderr)
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        proc = subprocess.run(cmd, timeout=a.timeout + 60)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        print("TIMEOUT: the test run did not finish", file=sys.stderr)
        return 14
    print(f"runner exit code: {code}")
    if a.backend == "cli" and code == 14:
        return 14

    if not result.is_file():
        print(f"NO VERDICT: no result file was written ({result}). Read the log"
              f"{' ' + str(log) if a.backend == 'batch' else ''}: compile error, license, "
              "project already open, or crash.", file=sys.stderr)
        return 2
    parsed = subprocess.run([sys.executable, str(HERE / "parse_nunit.py"), str(result),
                             "--min-tests", str(a.min_tests)])
    return parsed.returncode


if __name__ == "__main__":
    sys.exit(main())
