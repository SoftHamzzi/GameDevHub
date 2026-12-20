#!/usr/bin/env python3
"""Copy processed WAVs into a Godot project and write the matching resources.

Input: the output folder of tools/audio/process_audio.py (mono 16-bit PCM WAV, one file
per sound id, e.g. `DoorOpen.wav`, `HumLoop.wav`, `Impact_1.wav`, `Impact_2.wav`).

What it does, per id:
- copies `<id>.wav` into --dest (a folder inside the Godot project); refuses to
  overwrite an existing file unless --replace or GODOT_AUDIO_REPLACE=1;
- ids ending with `--loop-suffix` (default `Loop`, the same rule process_audio.py uses for
  its loop crossfade; for a variant `<base>_<n>` the base is checked) get a RIFF `smpl`
  loop chunk (whole file, forward), so Godot's default WAV import option
  "Loop Mode: Detect From WAV" loops them with no .import editing;
- variant groups `<base>_<n>.wav` (n = 1, 2, ...) also get `<base>.tres`, an
  AudioStreamRandomizer (playback_mode 0 = random, no repeats) holding every variant;
- writes `audio_manifest.json` in --dest: id, res path, loop flag, variants, peak and RMS
  dBFS. Volumes are NOT decided here: they belong in a data Resource the user tunes.

Godot imports the new files the next time the Lead runs `godot_editor.py refresh` or the
open editor regains focus. Nothing here touches the editor.

Usage:
  python import_audio.py --src <processed wav dir> --project <dir> --dest res://audio/sfx
      [--match REGEX] [--loop-suffix Loop] [--replace] [--dry-run]
Python 3.11+, standard library only.
"""
from __future__ import annotations

import argparse
import array
import json
import math
import os
import re
import shutil
import struct
import sys
import wave
from pathlib import Path

VARIANT_RE = re.compile(r"^(?P<base>.+?)_(?P<n>\d+)$")


def wav_info(path: Path) -> dict:
    with wave.open(str(path), "rb") as w:
        ch, width, rate, frames = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        data = w.readframes(frames)
    if width != 2:
        raise ValueError(f"{path.name}: {width * 8}-bit, expected 16-bit PCM (run process_audio.py first)")
    samples = array.array("h", data)
    if sys.byteorder == "big":
        samples.byteswap()
    peak = max((abs(s) for s in samples), default=0)
    rms = math.sqrt(sum(s * s for s in samples) / len(samples)) if samples else 0.0

    def db(v: float) -> float | None:
        return round(20 * math.log10(v / 32768.0), 2) if v > 0 else None

    return {"channels": ch, "rate": rate, "frames": frames, "peak_dbfs": db(peak), "rms_dbfs": db(rms)}


def smpl_chunk(rate: int, frames: int) -> bytes:
    """RIFF 'smpl' chunk with one forward loop over the whole file (loop type 0)."""
    sample_period = int(round(1e9 / rate))
    header = struct.pack("<9I", 0, 0, sample_period, 60, 0, 0, 0, 1, 0)
    loop = struct.pack("<6I", 0, 0, 0, max(frames - 1, 0), 0, 0)
    body = header + loop
    return b"smpl" + struct.pack("<I", len(body)) + body


def add_loop(path: Path, rate: int, frames: int) -> None:
    raw = bytearray(path.read_bytes())
    if raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise ValueError(f"{path.name}: not a RIFF/WAVE file")
    if b"smpl" in raw[12:]:
        return
    raw += smpl_chunk(rate, frames)
    raw[4:8] = struct.pack("<I", len(raw) - 8)
    path.write_bytes(bytes(raw))


def randomizer_tres(res_paths: list[str]) -> str:
    lines = ['[gd_resource type="AudioStreamRandomizer" format=3]', ""]
    for i, rp in enumerate(res_paths, 1):
        lines.append(f'[ext_resource type="AudioStream" path="{rp}" id="{i}"]')
    lines += ["", "[resource]", "playback_mode = 0", f"streams_count = {len(res_paths)}"]
    for i in range(len(res_paths)):
        lines.append(f'stream_{i}/stream = ExtResource("{i + 1}")')
    return "\n".join(lines) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--src", required=True, type=Path, help="processed WAV folder")
    p.add_argument("--project", default=os.environ.get("GODOT_PROJECT_DIR"), help="folder holding project.godot")
    p.add_argument("--dest", required=True, help="res:// folder for the sounds, e.g. res://audio/sfx")
    p.add_argument("--replace", action="store_true", default=os.environ.get("GODOT_AUDIO_REPLACE") == "1",
                   help="overwrite existing files (env GODOT_AUDIO_REPLACE=1)")
    p.add_argument("--dry-run", action="store_true", help="print the plan, write nothing")
    p.add_argument("--match", default=".*", help="regex that must fullmatch the WAV base name (default: all)")
    p.add_argument("--loop-suffix", default="Loop", help="id suffix that marks a loop (default Loop)")
    a = p.parse_args()

    project = Path(a.project or "").resolve()
    if not (project / "project.godot").exists():
        print(f"ERROR: no project.godot in {project}")
        return 2
    if not a.dest.startswith("res://"):
        print("ERROR: --dest must start with res://")
        return 2
    dest = project / a.dest.removeprefix("res://")
    pattern = re.compile(a.match)
    wavs = sorted(w for w in a.src.glob("*.wav") if pattern.fullmatch(w.stem))
    if not wavs:
        print(f"ERROR: no .wav files in {a.src} match {a.match!r}")
        return 2

    manifest: dict[str, dict] = {}
    groups: dict[str, list[str]] = {}
    infos: dict[str, dict] = {}
    for w in wavs:
        try:
            infos[w.stem] = wav_info(w)
        except (ValueError, wave.Error) as e:
            print(f"ERROR: {e}")
            return 1
        m = VARIANT_RE.match(w.stem)
        if m:
            groups.setdefault(m["base"], []).append(f"{a.dest.rstrip('/')}/{w.name}")
    # Check every input and target before writing anything, so a refusal leaves the project untouched.
    conflicts = [w.name for w in wavs if (dest / w.name).exists()]
    conflicts += [f"{base}.tres" for base in groups if (dest / f"{base}.tres").exists()]
    if conflicts and not a.replace:
        print("ERROR: refusing to overwrite (pass --replace or GODOT_AUDIO_REPLACE=1): " + ", ".join(conflicts))
        return 1
    if not a.dry_run:
        dest.mkdir(parents=True, exist_ok=True)
    for w in wavs:
        sid = w.stem
        info = infos[sid]
        m = VARIANT_RE.match(sid)
        loop = (m["base"] if m else sid).endswith(a.loop_suffix)
        res = f"{a.dest.rstrip('/')}/{w.name}"
        manifest[sid] = {"path": res, "loop": loop, "variant_of": m["base"] if m else None, **info}
        print(f"{'PLAN' if a.dry_run else 'COPY'} {w.name} -> {res}" + (" [loop]" if loop else ""))
        if not a.dry_run:
            target = dest / w.name
            shutil.copy2(w, target)
            if loop:
                add_loop(target, info["rate"], info["frames"])
    for base, paths in sorted(groups.items()):
        paths.sort(key=lambda r: int(VARIANT_RE.match(Path(r).stem)["n"]))
        tres = dest / f"{base}.tres"
        print(f"{'PLAN' if a.dry_run else 'WRITE'} {a.dest.rstrip('/')}/{base}.tres (AudioStreamRandomizer, {len(paths)} variants)")
        if not a.dry_run:
            tres.write_text(randomizer_tres(paths), encoding="utf-8", newline="\n")
    if not a.dry_run:
        # Merge with earlier runs into the same folder, so importing a subset keeps the other entries.
        mpath = dest / "audio_manifest.json"
        merged = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
        merged.update(manifest)
        mpath.write_text(json.dumps(merged, indent=2, sort_keys=True), encoding="utf-8")
        print(f"MANIFEST {a.dest.rstrip('/')}/audio_manifest.json")
    print(f"DONE sounds={len(wavs)} randomizers={len(groups)} (Lead: run godot_editor.py refresh to import)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
