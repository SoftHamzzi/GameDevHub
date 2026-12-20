#!/usr/bin/env python3
"""Parse-check GDScript files with Godot's own parser (`--check-only --script`).

This is the GDScript stand-in for "does it compile". It runs one headless Godot
process per file, so pass the changed files when you can; with no files it checks
every *.gd under the project except addons/ and .godot/.

It never imports, never writes project files and never opens the editor, so any
agent may run it (the import cache .godot/ must already exist; the Lead creates it).

Exit codes: 0 all files parse, 1 at least one parse error, 2 setup problem.

Usage:
  python godot_check.py --godot <godot.exe> --project <dir> [files...] [--timeout 60]
Env fallbacks: GODOT_BIN, GODOT_PROJECT_DIR. Python 3.11+, standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

# Lines Godot prints for script problems. A non-zero exit also counts as failure.
ERROR_RE = re.compile(r"(SCRIPT ERROR|Parse Error|ERROR: Failed to load script|Compile Error)", re.I)
SKIP_DIRS = {".godot", "addons"}


def collect(project: Path, files: list[str]) -> list[Path]:
    if files:
        out = []
        for f in files:
            p = Path(f)
            p = p if p.is_absolute() else (Path.cwd() / p)
            if not p.exists():
                p = project / f.removeprefix("res://")
            out.append(p.resolve())
        return out
    return sorted(p for p in project.rglob("*.gd")
                  if not SKIP_DIRS.intersection(p.relative_to(project).parts))


def res_path(project: Path, file: Path) -> str:
    return "res://" + file.relative_to(project).as_posix()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="*", help="files (repo-relative, absolute or res://); default all *.gd")
    p.add_argument("--godot", default=os.environ.get("GODOT_BIN"), help="Godot executable (absolute path); env GODOT_BIN")
    p.add_argument("--project", default=os.environ.get("GODOT_PROJECT_DIR"), help="folder holding project.godot")
    p.add_argument("--timeout", type=int, default=60, help="seconds per file (default 60)")
    a = p.parse_args()
    if not a.godot or not Path(a.godot).exists():
        print(f"SETUP: Godot executable not found: {a.godot!r}")
        return 2
    project = Path(a.project or "").resolve()
    if not (project / "project.godot").exists():
        print(f"SETUP: no project.godot in {project}")
        return 2
    if not (project / ".godot").is_dir():
        print("SETUP: .godot/ import cache missing; the Lead must run godot_editor.py refresh first.")
        return 2
    files = collect(project, a.files)
    if not files:
        print("SETUP: no .gd files to check")
        return 2
    failed = 0
    for f in files:
        try:
            rp = res_path(project, f)
        except ValueError:
            print(f"SETUP: {f} is outside the project {project}")
            return 2
        cmd = [a.godot, "--headless", "--no-header", "--path", str(project), "--check-only", "--script", rp]
        try:
            r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=a.timeout)
        except subprocess.TimeoutExpired:
            print(f"FAIL {rp}: timeout after {a.timeout}s")
            failed += 1
            continue
        out = (r.stdout or "") + (r.stderr or "")
        bad = [ln.strip() for ln in out.splitlines() if ERROR_RE.search(ln)]
        if r.returncode != 0 or bad:
            failed += 1
            print(f"FAIL {rp} (exit {r.returncode})")
            for ln in (bad or out.strip().splitlines()[-5:]):
                print(f"  {ln}")
    print(f"CHECKED={len(files)} FAILED={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
