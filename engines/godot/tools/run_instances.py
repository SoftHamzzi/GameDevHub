#!/usr/bin/env python3
"""Launch N Godot game instances (1 server + N-1 clients) for multiplayer QA.

Command-line twin of the editor's Debug > Customize Run Instances dialog, so a QA
agent can run a 4-player scenario without touching the editor. Every instance gets
its own log file and window position; game-side arguments go after `--` and the game
reads them with OS.get_cmdline_user_args():

  --instance=<i> --role=server|client --count=<N> [--scenario=<name>] [--record-dir=<dir>]

The script stops only processes it started. Exit codes:
  0  every instance exited 0 (or was still running at --duration with --expect-running)
     and no log has SCRIPT ERROR / ERROR lines
  1  an instance crashed or exited non-zero, or a log has error lines
  2  setup problem (Godot or project missing)

Usage:
  python run_instances.py --godot <exe> --project <dir> [--count 4] [--duration 120]
      [--scene res://main.tscn] [--scenario NAME] [--headless-server] [--expect-running]
      [--log-dir DIR] [--size 640x360] [-- extra user args for every instance]
Env fallbacks: GODOT_BIN, GODOT_PROJECT_DIR. Python 3.11+, standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ERROR_RE = re.compile(r"^(SCRIPT ERROR|ERROR|USER ERROR):", re.M)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--godot", default=os.environ.get("GODOT_BIN"), help="Godot executable (absolute path); env GODOT_BIN")
    p.add_argument("--project", default=os.environ.get("GODOT_PROJECT_DIR"), help="folder holding project.godot")
    p.add_argument("--count", type=int, default=4, help="instances incl. the server (default 4)")
    p.add_argument("--duration", type=int, default=120, help="seconds before remaining instances are stopped")
    p.add_argument("--scene", help="scene to start instead of the main scene (res://...)")
    p.add_argument("--scenario", help="passed as --scenario=<name> to every instance")
    p.add_argument("--headless-server", action="store_true", help="run instance 0 with --headless")
    p.add_argument("--expect-running", action="store_true",
                   help="instances that are still alive at --duration count as success")
    p.add_argument("--log-dir", help="default ./.qa/godot-instances/<stamp>")
    p.add_argument("--size", default="640x360", help="window size WxH for tiling")
    p.add_argument("extra", nargs="*", help="after --: user args for every instance")
    a = p.parse_args()

    if not a.godot or not Path(a.godot).exists():
        print(f"SETUP: Godot executable not found: {a.godot!r}")
        return 2
    project = Path(a.project or "").resolve()
    if not (project / "project.godot").exists():
        print(f"SETUP: no project.godot in {project}")
        return 2
    w, h = (int(v) for v in a.size.lower().split("x"))
    log_dir = Path(a.log_dir or Path.cwd() / ".qa" / "godot-instances" / time.strftime("%Y%m%d-%H%M%S")).resolve()
    log_dir.mkdir(parents=True, exist_ok=True)

    procs: list[tuple[int, subprocess.Popen, Path]] = []
    for i in range(a.count):
        role = "server" if i == 0 else "client"
        log = log_dir / f"instance{i}_{role}.log"
        cmd = [a.godot, "--path", str(project), "--log-file", str(log)]
        if i == 0 and a.headless_server:
            cmd.append("--headless")
        else:
            cmd += ["--windowed", "--resolution", f"{w}x{h}", "--position", f"{(i % 2) * w},{(i // 2) * h}"]
        if a.scene:
            cmd.append(a.scene)
        user = [f"--instance={i}", f"--role={role}", f"--count={a.count}", f"--record-dir={log_dir.as_posix()}"]
        if a.scenario:
            user.append(f"--scenario={a.scenario}")
        cmd += ["--"] + user + a.extra
        out = (log_dir / f"instance{i}_{role}.stdout.log").open("w", encoding="utf-8", errors="replace")
        procs.append((i, subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT), log))
        print(f"STARTED instance={i} role={role} pid={procs[-1][1].pid} log={log.as_posix()}")
        if i == 0:
            time.sleep(2)  # let the server open its port before clients connect

    deadline = time.time() + a.duration
    while time.time() < deadline and any(pr.poll() is None for _, pr, _ in procs):
        time.sleep(1)

    failed = False
    for i, pr, log in procs:
        still = pr.poll() is None
        if still:
            pr.terminate()
            try:
                pr.wait(10)
            except subprocess.TimeoutExpired:
                pr.kill()
        code = "running" if still else pr.returncode
        texts = []
        for f in (log, log.with_name(log.stem + ".stdout.log")):
            if f.exists():
                texts.append(f.read_text(encoding="utf-8", errors="replace"))
        errors = [m.group(0) for t in texts for m in ERROR_RE.finditer(t)]
        ok = (still and a.expect_running) or (not still and pr.returncode == 0)
        ok = ok and not errors
        failed |= not ok
        print(f"INSTANCE {i} exit={code} error_lines={len(errors)} {'OK' if ok else 'FAIL'} log={log.as_posix()}")
    print(f"LOG_DIR={log_dir.as_posix()}")
    print("RESULT=" + ("FAIL" if failed else "PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
