#!/usr/bin/env python3
"""Playtest bug index: lists `BUG: BUG-YYYYMMDD-N | symptom | cause | date` test tags in source
comments and cross-checks them against plan checklist rows whose first cell starts with a bug id.

  python tools/bug_index.py --src Source/MyGame --ext .cpp,.h                 # list tags and rows
  python tools/bug_index.py --src Source/MyGame --ext .cpp,.h --check         # exit 1 on problems
  python tools/bug_index.py --src scripts --src tests --ext .gd --comment "#" --check

Options (paths are relative to --root, default: the current directory):
  --src DIR       source folder to scan for tags, recursively; repeat for several folders (required)
  --ext LIST      comma-separated file extensions to scan, e.g. `.cpp,.h`, `.cs`, `.gd` (required)
  --comment STR   line-comment prefix in front of `BUG:`; `//` (C++, C#) or `#` (GDScript, Python)
  --plans DIR     folder with plan files; every `*.md` directly in it is read (default DOCS/plan)
  --pass WORD     result-cell word that means passed (default 통과)

Checklist rows are markdown table rows `| 항목 | 확인 종류 | 결과 | 증거 |`; the result is the third
cell. Mismatches: a row whose result starts with the pass word but no tag carries its id; a tag
whose id has no row. Duplicates: one id on 2+ rows; one id on 2+ tags whose symptom (first `|`
field) differs. A tag whose text starts with `(` (e.g. `(same bug, other path)`) is a
continuation of the same bug and is not compared.
Exit code: 0 ok, 1 mismatch or duplicate (only with --check), 2 bad arguments or missing folder.
"""
import argparse
import re
import sys
from pathlib import Path

ID = r"BUG-\d{8}-\d+"
ROW_ID_RE = re.compile(r"^[\s*_`]*(" + ID + r")")


def tag_regex(comment):
    return re.compile(re.escape(comment) + r"\s*BUG:\s*(" + ID + r")\s*(.*)")


def read(path):
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def rel(path, root):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def find_tags(root, src_dirs, exts, comment):
    tag_re = tag_regex(comment)
    files = sorted({p for d in src_dirs for p in d.rglob("*") if p.is_file() and p.suffix.lower() in exts})
    tags = []
    for path in files:
        for no, line in enumerate(read(path), 1):
            m = tag_re.search(line)
            if m:
                tags.append((m.group(1), rel(path, root), no, m.group(2).lstrip("| ").strip()))
    return tags


def find_rows(root, plan_dir):
    rows = []
    for path in sorted(plan_dir.glob("*.md")):
        for no, line in enumerate(read(path), 1):
            if not line.lstrip().startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            m = ROW_ID_RE.match(cells[0]) if cells else None
            if m:
                result = cells[2] if len(cells) > 2 else ""
                rows.append((m.group(1), rel(path, root), no, result))
    return rows


def symptom(rest):
    return " ".join(rest.split("|")[0].split()).lower()


def find_duplicates(tags, rows):
    """Plan rows sharing an id, and tags sharing an id with different symptom fields.
    Continuation tags (`(same bug, ...)`) are skipped; identical symptoms are one bug tagged in
    several tests."""
    errors = []
    by_row = {}
    for bug, f, no, _ in rows:
        by_row.setdefault(bug, []).append(f"{f}:{no}")
    for bug, locs in by_row.items():
        if len(locs) > 1:
            errors.append(f"duplicate id {bug} on {len(locs)} plan rows: " + ", ".join(locs))
    by_tag = {}
    for bug, f, no, rest in tags:
        if not rest.startswith("("):
            by_tag.setdefault(bug, []).append((f"{f}:{no}", symptom(rest)))
    for bug, items in by_tag.items():
        if len({s for _, s in items}) > 1:
            errors.append(f"duplicate id {bug} on tags with differing symptoms: " + ", ".join(l for l, _ in items))
    return errors


def find_mismatches(tags, rows, pass_word):
    tagged = {t[0] for t in tags}
    planned = {r[0] for r in rows}
    errors = []
    for bug, f, no, result in rows:
        if result.startswith(pass_word) and bug not in tagged:
            errors.append(f"{f}:{no}: {bug} is {pass_word} but no test carries a BUG tag with this id")
    for bug, f, no, _ in tags:
        if bug not in planned:
            errors.append(f"{f}:{no}: tag {bug} has no plan row")
    return errors


def parse_args(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="project root; other paths are relative to it")
    ap.add_argument("--src", action="append", required=True, metavar="DIR")
    ap.add_argument("--ext", required=True, metavar="LIST")
    ap.add_argument("--comment", default="//")
    ap.add_argument("--plans", default="DOCS/plan", metavar="DIR")
    ap.add_argument("--pass", dest="pass_word", default="통과", metavar="WORD")
    ap.add_argument("--check", action="store_true")
    return ap.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    root = Path(args.root).resolve()
    src_dirs = [(root / s).resolve() for s in args.src]
    plan_dir = (root / args.plans).resolve()
    exts = {e.strip().lower() if e.strip().startswith(".") else "." + e.strip().lower()
            for e in args.ext.split(",") if e.strip()}
    missing = [d for d in src_dirs + [plan_dir] if not d.is_dir()]
    if missing or not exts:
        for d in missing:
            print(f"error: folder not found: {d}", file=sys.stderr)
        if not exts:
            print("error: --ext names no extension", file=sys.stderr)
        return 2

    tags, rows = find_tags(root, src_dirs, exts, args.comment), find_rows(root, plan_dir)
    print(f"Test tags ({len(tags)}):")
    for bug, f, no, rest in tags:
        print(f"  {bug}  {f}:{no}  {rest}")
    print(f"Plan rows ({len(rows)}):")
    for bug, f, no, result in rows:
        print(f"  {bug}  {f}:{no}  [{result}]")
    if not args.check:
        return 0
    errors = find_mismatches(tags, rows, args.pass_word)
    for e in errors:
        print("MISMATCH " + e)
    dups = find_duplicates(tags, rows)
    for e in dups:
        print("DUPLICATE " + e)
    print(f"check: {len(errors)} mismatch(es), {len(dups)} duplicate(s)")
    return 1 if errors or dups else 0


if __name__ == "__main__":
    sys.exit(main())
