"""Builds the stranger zip of the kit from the working tree.

Output: GameDevHub-<YYYYMMDD>.zip with one top folder GameDevHub/. The git repository is the owner's copy;
strangers get this zip (harness/README.md section 10).

Excluded (printed at the end):
  - directories: .git, _work, personal, caches, virtual envs
  - files: *.pyc, .env*, *.local.*, agent.db*, OS junk, the output zip itself, anything matching a line of
    tools/release-exclude (one glob per line, # comments), and anything that looks secret:
      by name   (*.pem, *.key, *.p12, id_rsa*, credentials*.json, ...)
      by content (provider token shapes and private-key headers, in text files up to 1 MB)
After the walk it checks that every relative markdown link in README.md, BOOTSTRAP.md, CHANGELOG.md and
docs/install/*.md resolves inside the zip and prints the broken ones (--strict-links makes them an error).

Usage:
  python make_release_zip.py [--root <kit dir>] [--out-dir <dir>] [--date YYYYMMDD]
      [--dry-run] [--strict-links]
Requires: Python 3.11+, stdlib only.
"""
import argparse
import datetime
import fnmatch
import re
import sys
import zipfile
from pathlib import Path

TOP = "GameDevHub"

EXCLUDE_DIRS = {
    ".git": "git history (owner's copy only)",
    "_work": "writer working notes",
    "personal": "personal settings",
    "__pycache__": "cache",
    ".pytest_cache": "cache",
    ".mypy_cache": "cache",
    ".ruff_cache": "cache",
    ".venv": "virtual environment",
    "venv": "virtual environment",
    "node_modules": "dependencies",
}
EXCLUDE_FILE_GLOBS = [
    ("*.pyc", "cache"),
    (".env", "secrets file"),
    (".env.*", "secrets file"),
    ("*.local.*", "machine-local file"),
    ("agent.db*", "local database"),
    (".DS_Store", "OS junk"),
    ("Thumbs.db", "OS junk"),
    ("desktop.ini", "OS junk"),
    ("GameDevHub-*.zip", "earlier release zip"),
]
SECRET_NAME_GLOBS = ["*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*", "id_ed25519*", "credentials*.json",
                     "secrets*.json", "secrets*.yml", "secrets*.yaml", "*.token", "*.kdbx"]
SECRET_CONTENT = [
    (re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"), "private key block"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"), "GitHub token"),
    (re.compile(r"\bhf_[A-Za-z0-9]{30,}"), "Hugging Face token"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"), "API key (sk-)"),
    (re.compile(r"\bsk_[a-f0-9]{32,}"), "ElevenLabs-style key"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"), "Slack token"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "Google API key"),
]
MAX_SCAN_BYTES = 1_000_000
LINK_DOCS = ["README.md", "BOOTSTRAP.md", "CHANGELOG.md"]
LINK_RE = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def load_extra_globs(root):
    f = root / "tools" / "release-exclude"
    if not f.is_file():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append((line, "release-exclude list"))
    return out


def secret_reason(path):
    name = path.name
    for g in SECRET_NAME_GLOBS:
        if fnmatch.fnmatch(name, g):
            return f"looks secret by name ({g})"
    try:
        if path.stat().st_size > MAX_SCAN_BYTES:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\0" in data[:4096]:
        return None
    text = data.decode("utf-8", errors="replace")
    for rx, label in SECRET_CONTENT:
        if rx.search(text):
            return f"looks secret by content ({label})"
    return None


def collect(root, out_zip=None):
    """Returns (included: list[Path rel], excluded: list[(rel str, reason)])."""
    extra = load_extra_globs(root)
    file_globs = EXCLUDE_FILE_GLOBS + extra
    included, excluded = [], []
    out_zip = out_zip.resolve() if out_zip else None

    def walk(d):
        for p in sorted(d.iterdir(), key=lambda x: x.name):
            rel = p.relative_to(root).as_posix()
            if p.is_symlink():
                excluded.append((rel, "symlink"))
                continue
            if p.is_dir():
                if p.name in EXCLUDE_DIRS:
                    excluded.append((rel + "/", EXCLUDE_DIRS[p.name]))
                else:
                    walk(p)
                continue
            if out_zip is not None and p.resolve() == out_zip:
                continue
            reason = next((why for g, why in file_globs if fnmatch.fnmatch(p.name, g) or fnmatch.fnmatch(rel, g)), None)
            if reason is None:
                reason = secret_reason(p)
            if reason:
                excluded.append((rel, reason))
            else:
                included.append(Path(rel))

    walk(root)
    return included, excluded


def check_links(root, included):
    """Relative markdown links in the entry docs must point at a file or folder that is in the zip."""
    names = {p.as_posix() for p in included}
    dirs = {parent.as_posix() for p in included for parent in p.parents if parent.as_posix() != "."}
    docs = [p for p in included if p.as_posix() in LINK_DOCS or (p.parent.as_posix() == "docs/install" and p.suffix == ".md")]
    broken = []
    for doc in docs:
        text = (root / doc).read_text(encoding="utf-8", errors="replace")
        in_fence = False
        for ln, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
            if in_fence:
                continue
            for m in LINK_RE.finditer(line):
                target = m.group(1).split("#", 1)[0].split("?", 1)[0]
                if not target or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("{{"):
                    continue
                parts = []
                for seg in (doc.parent / target).as_posix().split("/"):
                    if seg == "..":
                        if parts:
                            parts.pop()
                    elif seg not in ("", "."):
                        parts.append(seg)
                resolved = "/".join(parts)
                if resolved and resolved not in names and resolved not in dirs:
                    broken.append(f"{doc.as_posix()}:{ln}: {m.group(1)}")
    return broken


def write_zip(root, included, out_zip):
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in included:
            z.write(root / rel, f"{TOP}/{rel.as_posix()}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="kit folder")
    p.add_argument("--out-dir", type=Path, help="where the zip goes (default: the folder above --root)")
    p.add_argument("--date", default=datetime.date.today().strftime("%Y%m%d"), help="YYYYMMDD in the file name")
    p.add_argument("--dry-run", action="store_true", help="list only; write no zip")
    p.add_argument("--strict-links", action="store_true", help="broken entry-doc links are an error (exit 1)")
    a = p.parse_args(argv)

    root = a.root.resolve()
    if not (root / "BOOTSTRAP.md").is_file():
        print(f"ERROR: {root} has no BOOTSTRAP.md; not the kit folder", file=sys.stderr)
        return 1
    if not re.fullmatch(r"\d{8}", a.date):
        print(f"ERROR: --date must be YYYYMMDD, got {a.date!r}", file=sys.stderr)
        return 1
    out_zip = (a.out_dir or root.parent).resolve() / f"GameDevHub-{a.date}.zip"

    included, excluded = collect(root, out_zip)
    broken = check_links(root, included)

    print(f"files: {len(included)}")
    print(f"excluded ({len(excluded)}):")
    for rel, why in excluded:
        print(f"  {rel}  [{why}]")
    secrets = [e for e in excluded if e[1].startswith("looks secret")]
    if secrets:
        print(f"WARNING: {len(secrets)} file(s) left out because they look secret; check them before sharing")
    if broken:
        print(f"broken links in the entry docs ({len(broken)}):")
        for b in broken:
            print(f"  {b}")
    if a.dry_run:
        print("dry run: no zip written")
    else:
        write_zip(root, included, out_zip)
        print(f"wrote {out_zip} ({out_zip.stat().st_size} bytes)")
    return 1 if (broken and a.strict_links) else 0


if __name__ == "__main__":
    sys.exit(main())
