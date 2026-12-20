"""Start, drive and stop a private background Blender for the blender-modeler agent, or run Blender headless.

Setup (core/art/blender-setup.md):
  - env BLENDER_EXE         full path of the Blender executable. Required for every command
                            except `stop` when nothing runs.
  - env BLENDER_AGENT_PORT  first port tried for private Blender Lab MCP servers (default 9877). Each instance takes
                            the first free port from there. Never a port a user Blender uses.
  - `start`/`run`/`shot`/`stop` need the Blender Lab MCP client package `blmcp`, so run this file with the
    virtual environment's Python. `headless` and `view` work with any Python 3.11+.

Usage (`--name NAME` goes before the command):
  python blender_agent.py [--name NAME] start [file.blend]
                                    launch `blender -b ... --command blender_mcp --port N` (no window), save name/PID/port
  python blender_agent.py [--name NAME] run script.py
                                    send the script to that Blender; set `result = {...}` (a dict) to get a value back
  python blender_agent.py [--name NAME] shot out.png [front|back|left|right|top|3/4]
                                    render image of the scene (Workbench, 1280x960); uses the scene camera, else a
                                    temporary camera framing all meshes (default angle 3/4)
  python blender_agent.py [--name NAME] stop
                                    save (if the file has a path), quit, wait for the PID to exit
  python blender_agent.py view file.blend
                                    plain GUI open for the user's review (no server, not tracked); the ONLY command
                                    that shows a window
  python blender_agent.py headless ARGS...
                                    run `blender -b ARGS...` in the foreground, pass output and exit code

Rules this file enforces (reasons in core/art/blender-setup.md):
  - Instances: state lives in <tmp>/blender_agent_NAME.json (pid, port). `start` needs a name unless nothing runs.
    `run`/`shot`/`stop` may omit the name only when exactly one instance runs; with several they refuse. Use a
    unique name (your agent id) so you never touch another session's Blender.
  - Agent Blender (`start`, `headless`) runs at below-normal priority so the user's apps keep the CPU, and every
    child except `view` is created without a console or Blender window.
  - Only the named Blender is touched (private port, saved PID). Never by process name, so the user's own
    Blender is never closed.
"""
import glob
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time

WINDOWS = os.name == "nt"
PORT0 = int(os.environ.get("BLENDER_AGENT_PORT", "9877"))
TEMP = tempfile.gettempdir()
NAME = None  # --name; set in main

# Blender must not inherit our pipes (a caller that captures output would wait for Blender to exit) and must not
# get a window. `view` is the only GUI launch.
NO_PIPES = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
if WINDOWS:
    CREATE_NO_WINDOW = 0x08000000
    _NEW_GROUP = 0x00000200
    _DETACHED = 0x00000008
    _BELOW_NORMAL = 0x00004000  # BELOW_NORMAL_PRIORITY_CLASS; Blender's child processes inherit it
    BACKGROUND = dict(creationflags=CREATE_NO_WINDOW | _NEW_GROUP | _BELOW_NORMAL)
    LOW_PRIORITY = dict(creationflags=CREATE_NO_WINDOW | _BELOW_NORMAL)
    DETACH = dict(creationflags=_DETACHED | _NEW_GROUP)
else:
    CREATE_NO_WINDOW = 0
    BACKGROUND = dict(start_new_session=True, preexec_fn=lambda: os.nice(10))
    LOW_PRIORITY = dict(preexec_fn=lambda: os.nice(10))
    DETACH = dict(start_new_session=True)

# Scene render for `shot`. Runs inside Blender; OUT/VIEW are substituted. Restores every setting it touches.
SHOT = r'''
import bpy, math
from mathutils import Vector
out, view = %r, %r
sc = bpy.context.scene
saved = (sc.camera, sc.render.engine, sc.render.resolution_x, sc.render.resolution_y,
         sc.render.resolution_percentage, sc.render.filepath, sc.render.image_settings.file_format)
tmp = []
if sc.camera is None:
    pts = []
    for o in sc.objects:
        if o.type in {"MESH", "CURVE", "SURFACE", "META", "FONT"} and not o.hide_render:
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not pts:
        raise RuntimeError("shot: no scene camera and no visible mesh to frame")
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    mid, rad = (lo + hi) / 2, max((hi - lo).length / 2, 1e-4)
    dirs = {"front": (0, -1, 0), "back": (0, 1, 0), "left": (-1, 0, 0), "right": (1, 0, 0),
            "top": (0, 0, 1), "3/4": (0.6, -0.8, 0.5)}
    d = Vector(dirs[view]).normalized()
    cam = bpy.data.cameras.new("_shot_cam")
    cam.lens = 50
    cam.clip_start, cam.clip_end = rad * 0.01, rad * 20
    co = bpy.data.objects.new("_shot_cam", cam)
    sc.collection.objects.link(co)
    dist = rad / math.sin(min(cam.angle_x, cam.angle_y) / 2) * 1.05
    co.location = mid + d * dist
    co.rotation_euler = (mid - co.location).to_track_quat("-Z", "Y").to_euler()
    if view == "top":
        co.rotation_euler = (0, 0, 0)
        co.location = mid + Vector((0, 0, dist))
    sc.camera = co
    tmp = [co, cam]
sc.render.engine = "BLENDER_WORKBENCH"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 960, 100
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = out
sh = sc.display.shading
ssaved = (sh.light, sh.color_type)
sh.light, sh.color_type = "STUDIO", "MATERIAL"
try:
    bpy.ops.render.render(write_still=True)
finally:
    sh.light, sh.color_type = ssaved
    (sc.camera, sc.render.engine, sc.render.resolution_x, sc.render.resolution_y,
     sc.render.resolution_percentage, sc.render.filepath, sc.render.image_settings.file_format) = saved
    if tmp:
        bpy.data.objects.remove(tmp[0])
        bpy.data.cameras.remove(tmp[1])
result = {}
'''

VIEWS = ("front", "back", "left", "right", "top", "3/4")


def die(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def blender_exe():
    exe = os.environ.get("BLENDER_EXE", "")
    if not exe:
        die("env BLENDER_EXE is not set; set it to the Blender executable (core/art/blender-setup.md step 1)")
    if not os.path.isfile(exe):
        die("BLENDER_EXE does not exist: %s" % exe)
    return exe


def state_path(name):
    return os.path.join(TEMP, "blender_agent_%s.json" % name)


def pid_alive(pid):
    if WINDOWS:
        out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/FO", "CSV", "/NH"],
                             capture_output=True, text=True, creationflags=CREATE_NO_WINDOW).stdout
        return '"%d"' % pid in out
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def kill_pid(pid):
    """Force-stop exactly this PID (never by name)."""
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, creationflags=CREATE_NO_WINDOW)
    else:
        try:
            os.kill(pid, signal.SIGTERM)
            time.sleep(3)
            if pid_alive(pid):
                os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def instances():
    """Live instances {name: {pid, port}}; state files of dead PIDs are removed."""
    found = {}
    for path in glob.glob(state_path("*")):
        try:
            with open(path) as f:
                st = json.load(f)
            pid, port = int(st["pid"]), int(st["port"])
        except (OSError, ValueError, KeyError):
            continue
        name = os.path.basename(path)[len("blender_agent_"):-len(".json")]
        if pid_alive(pid):
            found[name] = {"pid": pid, "port": port}
        else:
            try:
                os.remove(path)
            except OSError:
                pass
    return found


def target(none_ok=False):
    """The one instance the caller means: NAME, or the only running one. Refuses when ambiguous.
    Returns (name, state) and points blmcp at its port; (None, None) when none_ok and nothing runs."""
    found = instances()
    if NAME:
        if NAME not in found:
            die("no agent Blender named %r running (running: %s)" % (NAME, ", ".join(found) or "none"))
        name = NAME
    elif len(found) == 1:
        name = next(iter(found))
    elif not found:
        if none_ok:
            return None, None
        die("no agent Blender running; run start first")
    else:
        die("several agent Blenders running (%s); pass --name NAME before the command" % ", ".join(found))
    os.environ["BLENDER_MCP_PORT"] = str(found[name]["port"])  # read by the blmcp client in send()
    return name, found[name]


def send(code):
    try:
        from blmcp.tools_helpers.connection import send_code
    except ImportError:
        die("package blmcp not found; run this command with the Blender MCP venv python (core/art/blender-setup.md)")
    return send_code(code, False)


def port_open(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("localhost", port)) == 0


def cmd_start(args):
    found = instances()
    name = NAME
    if not name:
        if found:
            die("agent Blender already running (%s); pass --name NAME to start another" % ", ".join(found))
        name = "default"
    if name in found:
        die("agent Blender %r already running (pid %d); run stop first" % (name, found[name]["pid"]))
    port = PORT0
    while port in [f["port"] for f in found.values()] or port_open(port):
        port += 1
    os.environ["BLENDER_MCP_PORT"] = str(port)
    cmd = [blender_exe(), "-b"]
    if args:
        cmd.append(os.path.abspath(args[0]))
    cmd += ["--command", "blender_mcp", "--port", str(port)]
    proc = subprocess.Popen(cmd, **NO_PIPES, **BACKGROUND)
    with open(state_path(name), "w") as f:
        json.dump({"pid": proc.pid, "port": port}, f)
    deadline = time.time() + 30
    while time.time() < deadline:
        if proc.poll() is not None:
            die("Blender exited early (code %s)" % proc.returncode)
        if port_open(port):
            try:
                send("result = {}")
                print("started %s pid %d port %d" % (name, proc.pid, port))
                return
            except ConnectionError:
                pass
        time.sleep(0.5)
    die("Blender %s (pid %d) did not answer on port %d within 30 s; run stop --name %s" % (name, proc.pid, port, name))


def cmd_run(args):
    if not args:
        die("run needs script.py")
    target()
    with open(args[0], encoding="utf-8") as f:
        resp = send(f.read())
    for k in ("stdout", "stderr"):
        if resp.get(k):
            print(resp[k], end="" if str(resp[k]).endswith("\n") else "\n")
    if resp.get("status") != "ok":
        die(str(resp.get("message", resp)))
    if resp.get("result") is not None:
        print(json.dumps(resp["result"], ensure_ascii=False))


def cmd_shot(args):
    if not args:
        die("shot needs out.png [front|back|left|right|top|3/4]")
    view = args[1] if len(args) > 1 else "3/4"
    if view not in VIEWS:
        die("shot view must be one of " + ", ".join(VIEWS))
    target()
    out = os.path.abspath(args[0])
    if os.path.exists(out):
        os.remove(out)
    resp = send(SHOT % (out, view))
    if resp.get("status") != "ok":
        die(str(resp.get("message", resp)))
    if not os.path.exists(out):
        die("render not written")
    print(out)


def cmd_stop(args):
    name, st = target(none_ok=True)
    if not st:
        print("no agent Blender running")
        return
    pid = st["pid"]
    code = (
        "import bpy, os, threading\n"
        "if bpy.data.filepath:\n"
        "    bpy.ops.wm.save_mainfile()\n"
        "threading.Timer(0.5, lambda: os._exit(0)).start()\n"  # background Blender has no timers
        "result = {'file': bpy.data.filepath or 'unsaved (no file path)'}\n"
    )
    try:
        print("saved: " + str(send(code).get("result", {}).get("file")))
    except ConnectionError as e:
        print("socket quit failed: %s" % e)
    deadline = time.time() + 20
    while time.time() < deadline and pid_alive(pid):
        time.sleep(0.5)
    if pid_alive(pid):
        kill_pid(pid)
        print("FALLBACK: force-stopped pid %d (not saved)" % pid)
        time.sleep(1)
    if pid_alive(pid):
        print("ERROR: pid %d still alive" % pid)
        return
    print("stopped pid %d" % pid)
    try:
        os.remove(state_path(name))
    except OSError:
        pass


def cmd_view(args):
    if not args:
        die("view needs file.blend")
    subprocess.Popen([blender_exe(), os.path.abspath(args[0])], **NO_PIPES, **DETACH)
    print("opened for review (untracked)")


def cmd_headless(args):
    if not args:
        die("headless needs blender arguments, e.g. file.blend -P script.py -- x")
    proc = subprocess.Popen([blender_exe(), "-b", *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, **LOW_PRIORITY)
    for line in proc.stdout:  # forward explicitly: a no-window child does not reliably inherit our stdout
        sys.stdout.buffer.write(line)
        sys.stdout.buffer.flush()
    sys.exit(proc.wait())


if __name__ == "__main__":
    cmds = {"start": cmd_start, "run": cmd_run, "shot": cmd_shot, "stop": cmd_stop, "view": cmd_view,
            "headless": cmd_headless}
    argv = sys.argv[1:]
    if argv[:1] == ["--name"]:
        if len(argv) < 2 or not re.fullmatch(r"[A-Za-z0-9_.-]+", argv[1]):
            die("--name needs a name of letters, digits, _ . -")
        NAME, argv = argv[1], argv[2:]
    if not argv or argv[0] not in cmds:
        die("usage: blender_agent.py [--name NAME] start|run|shot|stop|view|headless [arg]")
    cmds[argv[0]](argv[1:])
