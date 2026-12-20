#!/usr/bin/env python3
"""Lead-only Godot editor lifecycle: start, stop, status, refresh.

Godot has no compile step for GDScript, but it has an import cache (.godot/) and a
global class cache that only the editor (or `--import`) rebuilds. `refresh` is the
Godot equivalent of "close editor -> build -> reopen -> ready check":

  stop own editor  ->  godot --headless --import  ->  (C#: --build-solutions)  ->  [--reopen]  ->  ready

Safety rules (kit lessons L21, L39):
- Only the Lead runs this script. Subagents never start or close the editor.
- The script only ever stops the editor process it started itself (PID in the state
  file). It never kills by process name and never touches an editor the user opened.
- Ready check = the editor's GDScript language server port accepts a TCP connection
  (locale-independent, no window-title matching).

Usage:
  python godot_editor.py status  --project <dir>
  python godot_editor.py start   --godot <exe> --project <dir> [--lsp-port 6005] [--timeout 180]
  python godot_editor.py stop    --project <dir> [--timeout 120] [--force]
  python godot_editor.py refresh --godot <exe> --project <dir> [--reopen] [--strict]
Env fallbacks: GODOT_BIN, GODOT_PROJECT_DIR. State file: <repo>/.godot-agent/editor.json
(override with --state). Python 3.11+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

IS_WIN = os.name == "nt"
ERROR_RE = re.compile(r"^(ERROR|SCRIPT ERROR|USER ERROR):", re.M)


def port_open(port: int, host: str = "127.0.0.1") -> bool:
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if IS_WIN:
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True,
                             errors="replace").stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def load_state(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_state(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def common(a: argparse.Namespace) -> None:
    a.project = Path(a.project or os.environ.get("GODOT_PROJECT_DIR", "")).resolve()
    a.state = Path(a.state or Path.cwd() / ".godot-agent" / "editor.json").resolve()
    if hasattr(a, "godot"):
        a.godot = a.godot or os.environ.get("GODOT_BIN")


def need_godot(a: argparse.Namespace) -> str | None:
    if not a.godot or not Path(a.godot).exists():
        return f"Godot executable not found: {a.godot!r} (pass --godot or set GODOT_BIN)"
    if not (a.project / "project.godot").exists():
        return f"no project.godot in {a.project}"
    return None


def cmd_status(a: argparse.Namespace) -> int:
    st = load_state(a.state)
    pid = int(st.get("pid", 0))
    port = int(st.get("lsp_port", a.lsp_port))
    alive = pid_alive(pid)
    print(f"STATE={a.state.as_posix()} PID={pid or '-'} ALIVE={alive} LSP_PORT={port} LSP_OPEN={port_open(port)}")
    if not alive and port_open(port):
        print("NOTE: the LSP port is open but no editor started by this script is alive: "
              "the user (or another project) has an editor open. Do not start a second one; ask the user.")
    return 0


def cmd_start(a: argparse.Namespace) -> int:
    err = need_godot(a)
    if err:
        print(f"ERROR: {err}")
        return 2
    st = load_state(a.state)
    if pid_alive(int(st.get("pid", 0))):
        print(f"ALREADY_RUNNING PID={st['pid']}")
        return 0
    if port_open(a.lsp_port):
        print(f"ERROR: port {a.lsp_port} is already in use (an editor the user opened?). "
              "Ask the user to close it, or pass another --lsp-port.")
        return 1
    cmd = [a.godot, "--path", str(a.project), "--editor", "--lsp-port", str(a.lsp_port)]
    kwargs: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if IS_WIN:
        # Detached, own process group, BelowNormal priority so the AI tool and Tern stay responsive (lesson L20).
        kwargs["creationflags"] = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                                   | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(cmd, **kwargs)
    save_state(a.state, {"pid": proc.pid, "lsp_port": a.lsp_port, "project": a.project.as_posix(),
                         "started": time.strftime("%Y-%m-%dT%H:%M:%S")})
    print(f"STARTED PID={proc.pid}; waiting up to {a.timeout}s for LSP port {a.lsp_port}")
    deadline = time.time() + a.timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            print(f"ERROR: editor exited early with code {proc.returncode}")
            return 1
        if port_open(a.lsp_port):
            print(f"READY PID={proc.pid} LSP=127.0.0.1:{a.lsp_port}")
            return 0
        time.sleep(2)
    print("ERROR: editor did not open the LSP port in time. It may still be importing; "
          "run `status` again, or check Editor Settings > Network > Language Server.")
    return 1


def cmd_stop(a: argparse.Namespace) -> int:
    st = load_state(a.state)
    pid = int(st.get("pid", 0))
    if not pid_alive(pid):
        print("NOT_RUNNING (no editor started by this script)")
        return 0
    if IS_WIN:
        # Without /F, taskkill asks the window to close like the user clicking X.
        subprocess.run(["taskkill", "/PID", str(pid)], capture_output=True)
    else:
        os.kill(pid, signal.SIGTERM)
    deadline = time.time() + a.timeout
    while time.time() < deadline:
        if not pid_alive(pid):
            print(f"STOPPED PID={pid}")
            st["pid"] = 0
            save_state(a.state, st)
            return 0
        time.sleep(2)
    if a.force:
        if IS_WIN:
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
        else:
            os.kill(pid, signal.SIGKILL)
        print(f"FORCE_STOPPED PID={pid} (unsaved editor changes are lost)")
        st["pid"] = 0
        save_state(a.state, st)
        return 0
    print(f"ERROR: editor PID {pid} did not close in {a.timeout}s. An unsaved-changes dialog is the usual "
          "cause: ask the user to save or discard, then run stop again. --force loses unsaved work.")
    return 1


def run_logged(cmd: list[str], timeout: int) -> tuple[int, str]:
    print("RUN " + " ".join(cmd))
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return -1, f"timeout after {timeout}s"


def cmd_refresh(a: argparse.Namespace) -> int:
    err = need_godot(a)
    if err:
        print(f"ERROR: {err}")
        return 2
    import_timeout = a.timeout
    a.timeout = a.stop_timeout
    if cmd_stop(a) != 0:
        return 1
    a.timeout = import_timeout
    if port_open(a.lsp_port):
        print(f"ERROR: an editor not started by this script holds port {a.lsp_port}. "
              "Ask the user to save and close it before a refresh (two editors on one .godot/ cache race).")
        return 1
    code, out = run_logged([a.godot, "--headless", "--path", str(a.project), "--import"], a.timeout)
    total_errors = [l.strip() for l in out.splitlines() if ERROR_RE.match(l)]
    print(f"IMPORT_EXIT={code} IMPORT_ERRORS={len(total_errors)}")
    if code != 0:
        print(out[-3000:])
        return 1
    if any(a.project.glob("*.csproj")):
        code, out = run_logged([a.godot, "--headless", "--path", str(a.project), "--build-solutions", "--quit"],
                               a.timeout)
        print(f"CSHARP_BUILD_EXIT={code}")
        if code != 0:
            print(out[-3000:])
            return 1
    for e in total_errors[:40]:
        print(f"  {e}")
    if total_errors and a.strict:
        print("REFRESH_FAILED (--strict and import printed errors)")
        return 1
    print("REFRESH_OK")
    if a.reopen:
        a.timeout = 180
        return cmd_start(a)
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name: str, godot: bool, timeout: int) -> argparse.ArgumentParser:
        s = sub.add_parser(name)
        if godot:
            s.add_argument("--godot", help="Godot editor executable (absolute path); env GODOT_BIN")
        s.add_argument("--project", help="folder holding project.godot; env GODOT_PROJECT_DIR")
        s.add_argument("--state", help="state file (default ./.godot-agent/editor.json)")
        s.add_argument("--lsp-port", type=int, default=6005)
        s.add_argument("--timeout", type=int, default=timeout)
        return s

    add("status", False, 0)
    add("start", True, 180)
    s = add("stop", False, 120)
    s.add_argument("--force", action="store_true", help="kill our own PID after the timeout (loses unsaved work)")
    r = add("refresh", True, 1800)
    r.add_argument("--force", action="store_true", help="kill our own editor if it does not close (loses unsaved work)")
    r.add_argument("--stop-timeout", type=int, default=120, help="seconds to wait for our editor to close")
    r.add_argument("--reopen", action="store_true", help="start the editor again after the refresh")
    r.add_argument("--strict", action="store_true", help="fail when the import printed ERROR lines")
    a = p.parse_args()
    common(a)
    return {"status": cmd_status, "start": cmd_start, "stop": cmd_stop, "refresh": cmd_refresh}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
