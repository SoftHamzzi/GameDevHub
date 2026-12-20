#!/usr/bin/env python3
"""Copy the user's chosen sound takes into a Unity project under the kit's naming rule.

Flow (kit audio pipeline): the Lead generates takes with agent-audio -> `tools/audio/process_audio.py`
trims/normalizes them -> the user listens and picks -> a worker runs THIS script -> the Lead's
next refresh (`unity_lead_rebuild.py`, which runs `unity recompile` = asset refresh + compile)
imports them, and `AudioImportPostprocessor.cs` applies the import settings by folder.

What it does:
  * copies each picked file to <project>/Assets/Audio/<category>/<Cue>/SFX_<Cue>_NN.<ext>
    (NN = 01, 02, ... in the order given), so variations of one cue sit in one folder;
  * never writes .meta files: Unity creates them on import and they must then be committed;
  * refuses to overwrite an existing clip unless --force (a replaced clip keeps its .meta GUID,
    so references survive; a deleted-then-new file would get a new GUID and break references).

Examples:
  python import_audio.py --project C:/Work/MyGame --cue CoinDrop --category SFX take2.wav take5.wav
  python import_audio.py --project C:/Work/MyGame --cue MainTheme --category Music theme_final.ogg
  python import_audio.py --project C:/Work/MyGame --cue CoinDrop take2.wav --dry-run

Exit codes: 0 copied; 1 a destination exists (use --force); 2 bad arguments or missing input.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

ALLOWED = {".wav", ".ogg", ".aif", ".aiff", ".flac", ".mp3"}
CUE_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="picked takes, in variation order")
    ap.add_argument("--project", default=os.environ.get("UNITY_PROJECT_PATH"),
                    help="Unity project folder (holds Assets/)")
    ap.add_argument("--cue", required=True, help="PascalCase cue name, e.g. CoinDrop")
    ap.add_argument("--category", default="SFX",
                    help="first folder under Assets/Audio (SFX, UI, Music, Ambience); default SFX")
    ap.add_argument("--prefix", default="SFX", help="file name prefix (default SFX)")
    ap.add_argument("--force", action="store_true", help="overwrite existing clips in place")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if not a.project:
        ap.error("--project (or env UNITY_PROJECT_PATH) is required")
    if not CUE_RE.match(a.cue):
        ap.error(f"--cue must be PascalCase ASCII (got {a.cue!r})")
    if not CUE_RE.match(a.category):
        ap.error(f"--category must be PascalCase/upper ASCII (got {a.category!r})")
    project = Path(a.project).resolve()
    if not (project / "Assets").is_dir():
        print(f"not a Unity project (no Assets/): {project}", file=sys.stderr)
        return 2

    sources = [Path(f).resolve() for f in a.files]
    for src in sources:
        if not src.is_file():
            print(f"missing input: {src}", file=sys.stderr)
            return 2
        if src.suffix.lower() not in ALLOWED:
            print(f"unsupported audio type {src.suffix}: {src}", file=sys.stderr)
            return 2

    dest_dir = project / "Assets" / "Audio" / a.category / a.cue
    plan = [(src, dest_dir / f"{a.prefix}_{a.cue}_{i:02d}{src.suffix.lower()}")
            for i, src in enumerate(sources, start=1)]
    clashes = [d for _, d in plan if d.exists()]
    if clashes and not a.force:
        for d in clashes:
            print(f"exists: {d}", file=sys.stderr)
        print("refusing to overwrite; pass --force to replace in place (keeps .meta/GUID)",
              file=sys.stderr)
        return 1

    for src, dest in plan:
        print(f"{src} -> {dest.relative_to(project).as_posix()}")
        if not a.dry_run:
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
    leftovers = sorted(p.name for p in dest_dir.glob(f"{a.prefix}_{a.cue}_*")
                       if p.suffix != ".meta" and p not in {d for _, d in plan}) \
        if dest_dir.is_dir() else []
    if leftovers:
        print("note: older variations still in the folder (remove them only if the user "
              f"dropped them): {', '.join(leftovers)}")
    print(("DRY RUN: " if a.dry_run else "") + f"{len(plan)} clip(s) for cue {a.cue}. "
          "Next: the Lead refreshes the Editor; commit the clips WITH their new .meta files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
