"""QA screen capture: what the player sees in a running PIE session (or the level editor viewport without PIE) as PNG frames and a GIF.

Run inside the editor's Python. The command returns at once; capture and GIF encoding run on editor ticks, and the result
(paths, actual capture interval) is written to the Output Log with the prefix "CaptureGif:".
    py "<TOOLS_DIR>/capture_gif.py" name=<Name> seconds=3 fps=10 width=640
    py "<TOOLS_DIR>/capture_gif.py" name=<Name> frames=1        one still PNG, no GIF
Install: copied to the project's tools folder next to frames_to_gif.py (the shared ffmpeg step; ffmpeg must be on PATH or in $FFMPEG).
Arguments (key=value):
    name              output folder <Project>/Saved/QA/Captures/<name>/ (letters, digits, _ and -); the frames and the GIF
                      of an earlier run with the same name are replaced
    frames | seconds  frame count, or duration with frames = round(seconds * fps); give exactly one
    fps               capture rate and GIF frame rate (default 10)
    width             GIF width in pixels, the height keeps the aspect (default 640; 0 keeps the frame width)
    ui                PIE only: 1 (default) captures the PIE window through Slate, UMG included; 0 the viewport only
Output: <name>/frame_0000.png ... and <name>/<name>.gif.

Through unreal-mcp: no MCP tool runs editor Python with `unreal` (ProgrammaticToolset.execute_tool_script is a sandbox
limited to json/math/datetime/copy/re/time), so type the same `py ...` line into the Output Log "Cmd" box:
toolset SlateInspectorToolset.SlateInspectorToolset, `Snapshot` to find the ref of the Cmd textbox, then
`Type` with Ref = that ref, Text = the `py ...` line, Submit = true. Read the "CaptureGif:" lines with EditorToolset.LogsToolset.

Capture call:
- PIE: console command `Shot [-showui] -nosuffix filename=<frame>`, routed through a PIE client world's local
  PlayerController (KismetSystemLibrary::ExecuteConsoleCommand -> ULocalPlayer::Exec -> UGameViewportClient::
  HandleScreenshotCommand). It sets the engine-global FScreenshotRequest; the game viewport that draws next takes it in
  UGameViewportClient::ProcessScreenShots and writes the PNG on the game thread in that frame.
  With -showui it is FSlateApplication::TakeScreenshot of the PIE client's SWindow: game view, UMG and the Slate window title
  bar. Without it, a readback of the viewport render target: game view and Canvas HUD / debug text, no UMG.
- No PIE: console command `HighResShot 1 filename=<frame>` on the editor world (UUnrealEdEngine::Exec): the level viewport
  re-renders the frame at its own size (r.HighResScreenshotDelay frames, default 4) and the PNG is written by the async
  ImageWriteQueue. Editor overlays (gizmos, icons) are included as shown; Slate UI is not. Each shot shows a notification.
(Checked against the UE 5.8 sources when this script was written; recheck after an engine upgrade.)
Limits:
- Which PIE client: FScreenshotRequest is one global request. The editor draws the editor viewports first (not realtime
  during PIE), then the PIE viewports in world-context order (UEditorEngine::Tick), so the first PIE client with a viewport
  takes every shot. Another client cannot be chosen through this engine path from Python; use a project console command that
  captures a chosen player's window (engines/unreal/capture.md 3).
- PIE in the level viewport (PlayMode_InViewPort) with ui=1: the PIE window is the main editor window, so the whole editor
  window is captured. Use ui=0 there, or PIE in new windows.
- Each frame stalls the game thread for the readback and the PNG encode. A frame is requested only after the previous PNG is
  on disk, so the actual interval can be longer than 1/fps; it is printed. The editor in the background runs at about 3 fps
  unless bThrottleCPUWhenNotForeground is off (the QA agent turns it off before PIE); nothing is drawn while the editor is minimized.
- The GIF plays the frames at the measured capture rate, resampled to fps, so motion keeps its real speed.
"""
import re
import subprocess
import sys
import time
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames_to_gif  # noqa: E402  (shared ffmpeg step, installed next to this file)

# A frame that is not on disk after this many seconds aborts the run (nothing draws, e.g. the editor is minimized).
FRAME_TIMEOUT = 10.0


def log(message):
    unreal.log(f"CaptureGif: {message}")


def pie_client_world():
    for world in unreal.ObjectIterator(unreal.World):
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        if pc and pc.is_local_controller():
            return world
    return None


class Capture:
    def __init__(self, name, frames, fps, width, ui):
        self.name = name
        self.frames = frames
        self.fps = fps
        self.interval = 1.0 / fps
        self.width = width
        self.ffmpeg_path = frames_to_gif.find_ffmpeg()
        if frames > 1 and not self.ffmpeg_path:
            raise RuntimeError("ffmpeg not found (put it on PATH or set FFMPEG); use frames=1 for a still")
        saved = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()))
        self.out_dir = saved / "QA" / "Captures" / name
        if any(c.isspace() for c in self.out_dir.as_posix()):
            raise ValueError(f"the console filename= argument cannot hold whitespace: {self.out_dir}")
        self.out_dir.mkdir(parents=True, exist_ok=True)
        for old in self.out_dir.glob("frame_*.png"):
            old.unlink()
        self.gif = self.out_dir / f"{name}.gif"
        self.gif.unlink(missing_ok=True)

        self.world = pie_client_world()
        if self.world:
            self.shot = "Shot -showui -nosuffix" if ui else "Shot -nosuffix"
            self.source = f"PIE, first client viewport ({'window with UMG' if ui else 'viewport only, no UMG'})"
        else:
            self.world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            self.shot = "HighResShot 1"
            self.source = "level editor viewport"
        self.times = []
        self.pending = None
        self.ffmpeg = None
        self.handle = unreal.register_slate_post_tick_callback(self.tick)
        log(f"started: {frames} frame(s) at {fps} fps from the {self.source} into {self.out_dir}")

    def tick(self, _delta):
        try:
            self.step()
        except Exception:
            self.stop()
            raise

    def stop(self):
        unreal.unregister_slate_post_tick_callback(self.handle)

    def step(self):
        now = time.perf_counter()
        if self.ffmpeg:
            if self.ffmpeg.poll() is not None:
                self.finish_gif()
            return
        if self.pending:
            if not frames_to_gif.png_written(self.pending):
                if now - self.times[-1] > FRAME_TIMEOUT:
                    self.stop()
                    unreal.log_warning(f"CaptureGif: aborted, {self.pending.name} not written after {FRAME_TIMEOUT:.0f} s")
                return
            self.pending = None
        i = len(self.times)
        if i == self.frames:
            self.encode()
            return
        if i and now < self.times[0] + i * self.interval:
            return
        self.pending = self.out_dir / f"frame_{i:04d}.png"
        self.times.append(now)
        filename = self.pending.with_suffix("").as_posix()
        unreal.SystemLibrary.execute_console_command(self.world, f"{self.shot} filename={filename}")

    def encode(self):
        if self.frames == 1:
            self.stop()
            log(f"done, still: {self.out_dir / 'frame_0000.png'}")
            return
        spans = [b - a for a, b in zip(self.times, self.times[1:])]
        self.average = sum(spans) / len(spans)
        self.spans = spans
        cmd = frames_to_gif.gif_command(self.ffmpeg_path, self.out_dir, self.gif, 1.0 / self.average, self.fps, self.width)
        self.ffmpeg = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def finish_gif(self):
        self.stop()
        error = self.ffmpeg.stderr.read().decode(errors="replace").strip()
        interval = (f"interval requested {self.interval * 1000:.0f} ms, actual average {self.average * 1000:.0f} ms"
                    f" (min {min(self.spans) * 1000:.0f}, max {max(self.spans) * 1000:.0f})")
        if self.average > 1.5 * self.interval:
            interval += ", SLOWER than requested (editor throttled in the background, or a heavy frame)"
        log(f"frames: {self.frames} in {self.out_dir} (frame_0000.png ...)")
        log(interval)
        if self.ffmpeg.returncode:
            unreal.log_warning(f"CaptureGif: ffmpeg failed ({self.ffmpeg.returncode}): {error}")
            return
        log(f"done, gif: {self.gif} ({self.gif.stat().st_size} bytes)")


def parse(args):
    values = dict(arg.split("=", 1) for arg in args)
    unknown = set(values) - {"name", "frames", "seconds", "fps", "width", "ui"}
    if unknown:
        raise ValueError(f"unknown arguments: {sorted(unknown)}")
    name = values.get("name", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError("name=<letters, digits, _ or -> is required")
    if ("frames" in values) == ("seconds" in values):
        raise ValueError("give exactly one of frames=<count> or seconds=<duration>")
    fps = float(values.get("fps", 10))
    frames = int(values["frames"]) if "frames" in values else round(float(values["seconds"]) * fps)
    if fps <= 0 or frames < 1:
        raise ValueError("fps must be > 0 and the frame count >= 1")
    return name, frames, fps, int(values.get("width", 640)), values.get("ui", "1") != "0"


if __name__ == "__main__":
    Capture(*parse(sys.argv[1:]))
