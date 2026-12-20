#!/usr/bin/env python3
"""Install Unity's official agent skills at a pinned commit (Python 3.11+, stdlib only).

Source: https://github.com/Unity-Technologies/unity-agent-plugin (the `skills/` folder; Unity Companion
License, see engines/unity/official-skills.md). Downloads the GitHub zip of one commit, copies every
`skills/<name>/` folder into the destination (copies, no symlinks: Windows), and writes
`<dest>/.unity-official-skills.json` (repo, commit, skill names). Needs no git, Node or Unity.

  install_official_skills.py --harness omp|claude-code|codex|mixdog [--project DIR] [--ref COMMIT] [--zip FILE] [--force]
  install_official_skills.py --dest DIR [--plugin-name NAME] [--ref COMMIT] [--zip FILE] [--force]
  add --verify to either form to check an install instead.

--harness    pick the destination for that AI tool. omp, claude-code and codex read project skills, so the skills go
             into the project (--project, default `.`): omp `.omp/skills`, claude-code `.claude/skills`, codex
             `.agents/skills`. Only mixdog uses the user folder (`~/.GameDevHub/unity-official-skills/skills` with a
             `plugin.json`), because Mixdog loads extra skills as a plugin.
--dest       explicit destination folder (overrides the table above).
--plugin-name  also write `<dest>/../plugin.json` so the parent folder is a plugin (Mixdog `add_plugin`).
--ref        commit to install (default: PINNED_COMMIT below).
--zip        use this archive instead of downloading (offline use, tests).
--force      replace a skill folder that exists but is not listed in the marker (never done silently).
--verify     reads the marker; every listed skill must have a SKILL.md. Prints `official-skills OK (...)`.

A project destination also gets `<dest>/.gitignore` listing the installed skill folders and the marker, so the
licensed files stay out of the game repository (each clone runs the installer again).

Exit 0 on success, 1 on a failure (message on stderr).
"""
import argparse
import io
import json
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

REPO = "Unity-Technologies/unity-agent-plugin"
# 2026-11-06 "chore: publish 16 skills"; plugin version 0.1.9-beta. Change it on purpose, after reading the diff.
PINNED_COMMIT = "fb5e63e2f37ae4c9dbb2b6ba7de5e83d24bdf498"
MARKER = ".unity-official-skills.json"
GITIGNORE_HEAD = "# Written by install_official_skills.py: Unity official skills (Unity Companion License), not committed.\n"
PROJECT_DEST = {"omp": ".omp/skills", "claude-code": ".claude/skills", "codex": ".agents/skills"}
MIXDOG_PLUGIN = "unity-official-skills"
MIXDOG_DEST = "~/.GameDevHub/unity-official-skills/skills"


class InstallError(Exception):
    pass


def fetch_zip(ref: str) -> bytes:
    url = f"https://github.com/{REPO}/archive/{ref}.zip"
    try:
        with urllib.request.urlopen(url, timeout=120) as r:  # honours HTTPS_PROXY
            return r.read()
    except OSError as e:
        raise InstallError(f"download failed ({url}): {e}") from e


def skill_files(data: bytes) -> dict[str, dict[str, bytes]]:
    """-> {skill name: {relative path inside the skill: bytes}} for every `skills/<name>/` that has a SKILL.md."""
    out: dict[str, dict[str, bytes]] = {}
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise InstallError(f"not a zip archive: {e}") from e
    for info in zf.infolist():
        if info.is_dir():
            continue
        parts = PurePosixPath(info.filename).parts  # <top>/skills/<name>/<rel...>
        if len(parts) < 4 or parts[1] != "skills" or any(p in ("..", "") for p in parts):
            continue
        out.setdefault(parts[2], {})["/".join(parts[3:])] = zf.read(info)
    return {n: f for n, f in out.items() if "SKILL.md" in f}


def resolve_dest(harness: str | None, project: str, dest: str | None) -> tuple[Path, str | None, bool]:
    """-> (destination, plugin name or None, is a project folder)."""
    if dest:
        return Path(dest).expanduser(), None, False
    if harness == "mixdog":
        return Path(MIXDOG_DEST).expanduser(), MIXDOG_PLUGIN, False
    root = Path(project)
    if not root.is_dir():
        raise InstallError(f"project folder not found: {root}")
    return root / PROJECT_DEST[harness], None, True


def gitignore_text(skills: list[str]) -> str:
    return GITIGNORE_HEAD + f"/{MARKER}\n" + "".join(f"/{n}/\n" for n in skills)


def verify(dest: Path, in_project: bool = False) -> str:
    marker = dest / MARKER
    if not marker.is_file():
        raise InstallError(f"{marker} is missing: the skills are not installed here")
    meta = json.loads(marker.read_text(encoding="utf-8"))
    missing = [n for n in meta["skills"] if not (dest / n / "SKILL.md").is_file()]
    if missing:
        raise InstallError("listed but no SKILL.md: " + ", ".join(missing))
    if in_project:
        ignore = dest / ".gitignore"
        if not ignore.is_file() or ignore.read_text(encoding="utf-8") != gitignore_text(meta["skills"]):
            raise InstallError(f"{ignore} does not list the installed skills: run the installer again")
    return f"official-skills OK ({len(meta['skills'])} skills, commit {meta['commit'][:10]}, {dest.as_posix()})"


def install(dest: Path, ref: str, data: bytes, plugin_name: str | None, force: bool, in_project: bool = False) -> str:
    skills = skill_files(data)
    if not skills:
        raise InstallError("the archive has no skills/<name>/SKILL.md")
    marker = dest / MARKER
    owned = set(json.loads(marker.read_text(encoding="utf-8"))["skills"]) if marker.is_file() else set()
    clash = [n for n in skills if (dest / n).exists() and n not in owned]
    if clash and not force:
        raise InstallError("exists and is not from this installer (use --force to replace): " + ", ".join(sorted(clash)))
    ignore = dest / ".gitignore"
    if in_project and ignore.is_file() and not ignore.read_text(encoding="utf-8").startswith(GITIGNORE_HEAD):
        raise InstallError(f"{ignore} exists and is not from this installer: add its lines by hand, then run again")
    dest.mkdir(parents=True, exist_ok=True)
    for name, files in skills.items():
        target = dest / name
        if target.exists():
            shutil.rmtree(target)  # a previous copy of this very skill (or a --force target)
        for rel, blob in files.items():
            p = target / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(blob)
    for name in sorted(owned - set(skills)):  # skills Unity removed since the last install
        if (dest / name).is_dir():
            shutil.rmtree(dest / name)
    marker.write_text(json.dumps({"repo": REPO, "commit": ref, "skills": sorted(skills)}, indent=2) + "\n", encoding="utf-8")
    if in_project:
        ignore.write_text(gitignore_text(sorted(skills)), encoding="utf-8")
    if plugin_name:
        (dest.parent / "plugin.json").write_text(json.dumps({
            "name": plugin_name, "version": "1.0.0", "skills": f"./{dest.name}/",
            "description": f"Unity official skills ({REPO} @ {ref[:10]})"}, indent=2) + "\n", encoding="utf-8")
    return verify(dest, in_project)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    where = ap.add_mutually_exclusive_group(required=True)
    where.add_argument("--harness", choices=[*PROJECT_DEST, "mixdog"])
    where.add_argument("--dest")
    ap.add_argument("--project", default=".")
    ap.add_argument("--ref", default=PINNED_COMMIT)
    ap.add_argument("--plugin-name")
    ap.add_argument("--zip")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    try:
        dest, plugin, in_project = resolve_dest(a.harness, a.project, a.dest)
        if a.verify:
            print(verify(dest, in_project))
            return 0
        data = Path(a.zip).read_bytes() if a.zip else fetch_zip(a.ref)
        print(install(dest, a.ref, data, a.plugin_name or plugin, a.force, in_project))
        return 0
    except (InstallError, OSError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
