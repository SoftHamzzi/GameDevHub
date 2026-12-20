#!/usr/bin/env python3
"""Build a Unity player (Lead only) and report a verdict read from the build, not Unity's exit code.

Backends:
  cli    (default) `unity build <project> --target T --output-path O` or `--profile NAME`, plus
         an optional `--execute-method NS.Class.Method`. The CLI reads the build verdict from the
         log, so a failed player build is exit 6 even when Unity itself exits 0. With an Editor
         already open on the project the CLI builds through that Editor (viaRunningEditor).
  batch  The Editor binary directly, Windows 64-bit player only:
         `<UNITY_EXE> -batchmode -quit -projectPath P -buildWindows64Player O -logFile L`
         or, with --execute-method, `-executeMethod NS.Class.Method` instead of the build flag
         (the method must be static, live in an Editor folder, and fail by throwing or by
         `EditorApplication.Exit(1)`). The batch backend refuses an open project.

A player build is not the compile check: use unity_lead_rebuild.py (`unity recompile`) for that.
Build only when the plan asks for a player (performance runs, multi-machine playtests).

Examples:
  python unity_build.py --project C:/Work/MyGame --target StandaloneWindows64 --output C:/Builds/MyGame/MyGame.exe
  python unity_build.py --project C:/Work/MyGame --profile "Windows Release" --output C:/Builds/MyGame/MyGame.exe
  python unity_build.py --project C:/Work/MyGame --backend batch --unity-exe "<Unity.exe>" --output C:/Builds/x/MyGame.exe

Environment: UNITY_CLI, UNITY_EXE, UNITY_PROJECT_PATH.
Exit codes: 0 built; 1 build failed; 2 bad arguments / tool missing; 14 timeout.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=os.environ.get("UNITY_PROJECT_PATH"))
    ap.add_argument("--output", required=True,
                    help="player path, e.g. C:/Builds/MyGame/MyGame.exe (keep it outside Assets/)")
    ap.add_argument("--target", default="StandaloneWindows64",
                    help="cli backend build target (default StandaloneWindows64)")
    ap.add_argument("--profile", default="", help="cli backend: Build Profile name or .asset path")
    ap.add_argument("--execute-method", default="", help="static Editor method that builds")
    ap.add_argument("--backend", choices=["cli", "batch"], default="cli")
    ap.add_argument("--cli", default=os.environ.get("UNITY_CLI", "unity"))
    ap.add_argument("--unity-exe", default=os.environ.get("UNITY_EXE", ""))
    ap.add_argument("--timeout", type=int, default=3600, help="seconds (default 3600)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if not a.project:
        ap.error("--project (or env UNITY_PROJECT_PATH) is required")
    project = Path(a.project).resolve()
    output = Path(a.output).resolve()
    log = project / "Logs" / f"build-{time.strftime('%Y%m%d-%H%M%S')}.log"

    if a.backend == "cli":
        cmd = [a.cli, "build", str(project), "--output-path", str(output),
               "--log-file", str(log), "--timeout", str(a.timeout)]
        cmd += ["--profile", a.profile] if a.profile else ["--target", a.target]
        if a.execute_method:
            cmd += ["--execute-method", a.execute_method]
    else:
        exe = a.unity_exe or "<UNITY_EXE>"
        cmd = [exe, "-batchmode", "-quit", "-projectPath", str(project), "-logFile", str(log)]
        if a.execute_method:
            cmd += ["-executeMethod", a.execute_method, "-buildOutput", str(output)]
        else:
            cmd += ["-buildWindows64Player", str(output)]

    print("$ " + " ".join(f'"{c}"' if " " in c else c for c in cmd), flush=True)
    print(f"log: {log}")
    if a.dry_run:
        print("DRY RUN: nothing executed")
        return 0
    if not (project / "ProjectSettings").is_dir():
        print(f"not a Unity project: {project}", file=sys.stderr)
        return 2
    if a.backend == "cli" and shutil.which(a.cli) is None:
        print(f"Unity CLI not found: {a.cli}", file=sys.stderr)
        return 2
    if a.backend == "batch" and not a.unity_exe:
        print("--unity-exe (or env UNITY_EXE) is required for --backend batch", file=sys.stderr)
        return 2

    try:
        code = subprocess.run(cmd, timeout=a.timeout + 120).returncode
    except subprocess.TimeoutExpired:
        print("BUILD TIMEOUT", file=sys.stderr)
        return 14

    if a.backend == "batch" and code == 0 and log.is_file():
        tail = log.read_text(encoding="utf-8", errors="replace")[-20000:]
        if "Build Finished, Result: Failure" in tail or "error CS" in tail:
            code = 1
    if code == 0:
        print(f"BUILD OK: {output}")
        return 0
    print(f"BUILD FAILED (exit {code}); read {log}: search 'error CS', 'Build Finished, Result', "
          "'Exception'.")
    return 14 if code == 14 else 1


if __name__ == "__main__":
    sys.exit(main())
