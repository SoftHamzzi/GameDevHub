#!/usr/bin/env python3
"""Engine-neutral frames-to-GIF step for QA screen captures (ffmpeg palettegen + paletteuse in one pass).

  python tools/frames_to_gif.py FRAMES_DIR OUT.gif [--rate R] [--fps F] [--width W] [--pattern frame_%04d.png]

FRAMES_DIR holds numbered PNG frames (default pattern `frame_%04d.png`, starting at 0).
  --rate    the real capture rate of the frames in frames per second (default 10). When a capture ran slower
            than requested, pass the measured rate so the GIF keeps the real speed.
  --fps     GIF frame rate, frames are resampled to it (default 10)
  --width   GIF width in pixels, the height keeps the aspect (default 640; 0 keeps the frame width)
ffmpeg is found on PATH, or from the FFMPEG environment variable. Exit code 0 on success, 1 when ffmpeg fails, 2 on bad input.
Used by engines/unreal/tools/capture_gif.py; the Unity and Godot capture docs call it on frames their own tools wrote.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def find_ffmpeg():
    return os.environ.get("FFMPEG") or shutil.which("ffmpeg")


def gif_command(ffmpeg, frames_dir, gif_path, input_rate, fps, width, pattern="frame_%04d.png"):
    """ffmpeg in one pass: palettegen on the scaled frames, then paletteuse with that palette."""
    scale = f"scale={width}:-1:flags=lanczos," if width else ""
    return [str(ffmpeg), "-y", "-loglevel", "error", "-framerate", f"{input_rate:.4f}", "-i", str(Path(frames_dir) / pattern),
            "-vf", f"fps={fps},{scale}split[a][b];[a]palettegen[p];[b][p]paletteuse", "-loop", "0", str(gif_path)]


def png_written(path):
    """True once the PNG ends with its IEND chunk, so an async write in progress is not taken as done."""
    try:
        with open(path, "rb") as f:
            f.seek(-12, os.SEEK_END)
            return f.read(12)[4:8] == b"IEND"
    except OSError:
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="Encode numbered PNG frames as a GIF with ffmpeg.")
    ap.add_argument("frames_dir")
    ap.add_argument("out")
    ap.add_argument("--rate", type=float, default=10.0, help="real capture rate of the frames (frames per second)")
    ap.add_argument("--fps", type=float, default=10.0, help="GIF frame rate")
    ap.add_argument("--width", type=int, default=640, help="GIF width in px; 0 keeps the frame width")
    ap.add_argument("--pattern", default="frame_%04d.png")
    args = ap.parse_args(argv)
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        print("error: ffmpeg not found (put it on PATH or set FFMPEG)", file=sys.stderr)
        return 2
    first = Path(args.frames_dir) / (args.pattern % 0)
    if not first.is_file():
        print(f"error: first frame not found: {first}", file=sys.stderr)
        return 2
    if args.rate <= 0 or args.fps <= 0:
        print("error: --rate and --fps must be > 0", file=sys.stderr)
        return 2
    cmd = gif_command(ffmpeg, args.frames_dir, args.out, args.rate, args.fps, args.width, args.pattern)
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode:
        print(f"error: ffmpeg failed ({done.returncode}): {done.stderr.strip()}", file=sys.stderr)
        return 1
    print(f"gif: {args.out} ({Path(args.out).stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
