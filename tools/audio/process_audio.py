"""Post-processes raw agent-audio takes into the single folder the user listens to.

Input:  <raw>/<Id>_<n>.wav  (2+ takes per sound, integer PCM 8/16/24/32-bit, any channel count; float and
        compressed WAV are rejected with an error; the output is always 16-bit)
Output: <out>/<Id>.wav       mono 16-bit, one picked take per sound
        <out>/<Id>_<n>.wav   every take, for variant sounds (--variants regex, or --all-variants)
        <candidates-dir>/<Id>_<n>.wav  every take, for --candidates sounds the user picks by ear

Rules (reasons in core/audio/audio-pipeline.md):
  - DC offset removed.
  - Loops (Id ends with "Loop"): equal-power crossfade of the last --xfade s into the head, so the clip repeats
    without a click. One-shots: trimmed at -35 dB re peak (5 ms before, 30 ms after) and a 30 ms fade-out.
  - Loudness (ITU BS.1770 via pyloudnorm): one-shots --lufs-oneshot on the loudest 0.5 s, loops --lufs-loop on the
    whole clip, plus --offset-db. Gain is capped so the pre-clip peak is at most --preclip-max; then a tanh soft clip
    above 0.8 keeps sharp clicks loud without hard clipping.
  - Pick: one-shots take the earliest attack (first sample above 10 % of the peak); loops take the steadiest level
    (lowest std of 0.5 s block levels in dB). --pick overrides by take number.

Usage:
  python process_audio.py --raw <dir> --out <dir> [--offset-db 0] [--lufs-oneshot -16] [--lufs-loop -22]
      [--xfade 0.5] [--preclip-max 1.5] [--pick Id=N ...] [--candidates Id ...] [--candidates-dir <dir>]
      [--variants REGEX] [--fixed Id=path.wav ...] [--match GLOB] [--all-variants]
Requires: Python 3.11+, numpy, pyloudnorm  (python -m pip install numpy pyloudnorm).
"""
import argparse
import re
import sys
import wave
from pathlib import Path

try:
    import numpy as np
    import pyloudnorm as pyln
except ImportError as e:
    sys.exit(f"ERROR: missing Python package ({e.name}). Install the two packages this script needs:\n"
             "  python -m pip install numpy pyloudnorm")


def decode_pcm(raw, width):
    """Integer PCM bytes -> float64 in [-1, 1). Widths: 1 (unsigned 8-bit), 2, 3, 4 (signed little endian)."""
    if width == 1:
        return (np.frombuffer(raw, dtype=np.uint8).astype(np.float64) - 128) / 128
    if width == 2:
        return np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768
    if width == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        return np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / (1 << 23)
    if width == 4:
        return np.frombuffer(raw, dtype="<i4").astype(np.float64) / (1 << 31)
    raise ValueError(width)


def read(path):
    try:
        w = wave.open(str(path))
    except (wave.Error, EOFError) as e:
        sys.exit(f"ERROR: {path} is not a readable integer-PCM WAV ({e}). Float or compressed WAV is not supported; "
                 "re-export it as 16-bit PCM WAV")
    with w:
        width, rate, ch = w.getsampwidth(), w.getframerate(), w.getnchannels()
        if width not in (1, 2, 3, 4):
            sys.exit(f"ERROR: {path} has unsupported sample width {width} bytes (only 8/16/24/32-bit integer PCM)")
        x = decode_pcm(w.readframes(w.getnframes()), width)
    return x.reshape(-1, ch).mean(axis=1), rate


def is_loop(name):
    return name.endswith("Loop")


def score(x, rate, loop):
    if loop:
        n = int(0.5 * rate)
        db = [20 * np.log10(np.sqrt(np.mean(x[i:i + n] ** 2)) + 1e-9) for i in range(0, len(x) - n, n)]
        return -np.std(db)
    return -np.argmax(np.abs(x) > 0.1 * np.abs(x).max())


def process(name, x, rate, out, a):
    x = x - x.mean()
    if np.abs(x).max() == 0:
        print(f"{out.name}: SKIPPED, silent take")
        return
    loop = is_loop(name)
    if loop:
        n = int(a.xfade * rate)
        if len(x) < 2 * n:
            print(f"{out.name}: SKIPPED, loop shorter than twice the crossfade ({len(x) / rate:.2f}s)")
            return
        t = np.linspace(0, np.pi / 2, n)
        head = x[:n] * np.sin(t) + x[-n:] * np.cos(t)
        x = np.concatenate([head, x[n:-n]])
    else:
        loud = np.flatnonzero(np.abs(x) > 10 ** (-35 / 20) * np.abs(x).max())
        start, end = max(loud[0] - int(0.005 * rate), 0), min(loud[-1] + int(0.03 * rate), len(x))
        x = x[start:end].copy()
        fade = min(int(0.03 * rate), len(x))
        x[-fade:] *= np.linspace(1, 0, fade)
    meter = pyln.Meter(rate)
    win = int(0.5 * rate)
    if loop or len(x) <= win:
        seg = x
    else:
        e = np.convolve(x ** 2, np.ones(win), "valid")
        seg = x[np.argmax(e):][:win]
    seg = np.concatenate([seg, np.zeros(max(0, win - len(seg)))])
    target = a.lufs_loop if loop else a.lufs_oneshot
    gain_db = target + a.offset_db - meter.integrated_loudness(seg)
    gain_db = min(gain_db, 20 * np.log10(a.preclip_max / np.abs(x).max()))
    x = x * 10 ** (gain_db / 20)
    ax = np.abs(x)
    x = np.where(ax > 0.8, np.sign(x) * (0.8 + 0.2 * np.tanh((ax - 0.8) / 0.2)), x)
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((x * 32767).astype("<i2").tobytes())
    print(f"{out.name}: {len(x) / rate:.2f}s gain {gain_db:+.1f} dB peak {np.abs(x).max():.2f}")


def pairs(items, conv, flag):
    d = {}
    for s in items:
        if "=" not in s:
            sys.exit(f"ERROR: {flag} expects Id=value, got {s!r}")
        k, v = s.split("=", 1)
        d[k] = conv(v)
    return d


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--raw", required=True, type=Path, help="folder with <Id>_<n>.wav takes")
    p.add_argument("--out", required=True, type=Path, help="the single folder the user listens to")
    p.add_argument("--offset-db", type=float, default=0.0)
    p.add_argument("--lufs-oneshot", type=float, default=-16.0)
    p.add_argument("--lufs-loop", type=float, default=-22.0)
    p.add_argument("--xfade", type=float, default=0.5, help="loop crossfade seconds")
    p.add_argument("--preclip-max", type=float, default=1.5)
    p.add_argument("--pick", action="append", default=[], metavar="Id=N", help="use take N for Id")
    p.add_argument("--candidates", action="append", default=[], metavar="Id", help="write every take of Id for the user to pick")
    p.add_argument("--candidates-dir", type=Path, help="default: <out>/candidates")
    p.add_argument("--variants", default=r"^Impact|_Impact$", help="regex on Id: keep every take as <Id>_<n>.wav")
    p.add_argument("--fixed", action="append", default=[], metavar="Id=path.wav", help="user-picked file, only re-normalized")
    p.add_argument("--match", default="*_*.wav", help="glob of takes inside --raw")
    p.add_argument("--all-variants", action="store_true", help="every take of every matched Id is a variant")
    a = p.parse_args()

    if not a.raw.is_dir():
        sys.exit(f"ERROR: raw folder not found: {a.raw}")
    pick = pairs(a.pick, int, "--pick")
    fixed = pairs(a.fixed, Path, "--fixed")
    cand_dir = a.candidates_dir or a.out / "candidates"
    var_re = re.compile(a.variants)
    takes_all = sorted(a.raw.glob(a.match))
    names = sorted({t.stem.rsplit("_", 1)[0] for t in takes_all if "_" in t.stem} | set(fixed))
    if not names:
        sys.exit(f"ERROR: no takes matching {a.match} in {a.raw}")
    a.out.mkdir(parents=True, exist_ok=True)
    for name in names:
        takes = [t for t in takes_all if t.stem.rsplit("_", 1)[0] == name]
        if name in fixed:
            x, rate = read(fixed[name])
        elif name in a.candidates:
            for t in takes:
                process(name, *read(t), cand_dir / t.name, a)
            continue
        elif a.all_variants or var_re.search(name):
            for t in takes:
                process(name, *read(t), a.out / t.name, a)
            continue
        else:
            data = {int(t.stem.rsplit("_", 1)[1]): read(t) for t in takes if t.stem.rsplit("_", 1)[1].isdigit()}
            if not data:
                print(f"{name}: SKIPPED, no numbered takes")
                continue
            if name in pick and pick[name] not in data:
                sys.exit(f"ERROR: --pick {name}={pick[name]} but takes are {sorted(data)}")
            best = pick.get(name) or max(data, key=lambda k: score(*data[k], is_loop(name)))
            print(f"{name}: take {best} of {sorted(data)}", end="; ")
            x, rate = data[best]
        process(name, x, rate, a.out / f"{name}.wav", a)


if __name__ == "__main__":
    main()
