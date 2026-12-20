"""Audit: every recursive delete in the repo scripts goes through the one temp-only helper of its language.

  python tools/delete_audit.py --check      exit 0 clean, 1 a finding
  python tools/delete_audit.py --selftest

Scans Scripts/** (.py .ps1 .psm1 .sh .js .mjs .ts) and .omp/extensions/** (.ts .js .mjs, not *.test.ts) for
recursive deletes: rmtree, os.removedirs, send2trash, fs.rm/rmSync/rmdir/rmdirSync with recursive: true, rimraf,
emptyDir, and shell text (rm -r, Remove-Item -Recurse, rmdir|rd /s, Directory.Delete(..., true), find -delete,
robocopy /MIR|/PURGE). Comment lines are skipped. Recursive cleanup goes through the temp-only Python helper:
  Python: from temp_delete import delete_tree
  Shell or other languages: python tools/temp_delete.py delete <scratch-path>
"""
import argparse
import contextlib
import io
import re
import sys
import tempfile
from pathlib import Path

EXTENSIONS = {".py", ".ps1", ".psm1", ".sh", ".js", ".mjs", ".ts"}
SCAN = ("Scripts", "Tools", "tools", ".omp/extensions", ".claude/hooks", ".codex/hooks")
HERE = Path(__file__).resolve()
GUARDS = {".omp/extensions/destructive-guard.ts", ".claude/hooks/destructive_guard.py",
          ".codex/hooks/destructive_guard.py"}
# (repo-relative path, stripped line) -> reason. Only the Lead adds an entry.
EXCEPTIONS = {}

SHELL = [
    re.compile(r"\brm\s+(?:-[a-zA-Z]*\s+)*-[a-zA-Z]*[rR]"),
    re.compile(r"\brm\s+(?:\S+\s+)*--recursive\b"),
    re.compile(r"\b(?:Remove-Item|ri)\b[^\n]*\s-r(?:e(?:c(?:u(?:r(?:se?)?)?)?)?)?\b", re.I),
    re.compile(r"\b(?:rmdir|rd|del|erase)\s+(?:\S+\s+)*/s\b", re.I),
    re.compile(r"Directory\]?(?:::|\.)Delete\s*\([^)]*,\s*\$?true\b", re.I),
    re.compile(r"\bfind\b[^\n]*\s-delete\b"),
    re.compile(r"\brobocopy\b[^\n]*\s/(?:mir|purge)\b", re.I),
]
PY = [re.compile(r"\brmtree\s*\("), re.compile(r"\bremovedirs\s*\("), re.compile(r"\bsend2trash\b")]
JS_CALL = re.compile(r"\b(?:rmSync|rm|rmdir|rmdirSync)\s*\(")
JS = [re.compile(r"\brimraf(?:Sync)?\s*\("), re.compile(r"\bemptyDir(?:Sync)?\s*\(")]
COMMENT = {".py": ("#",), ".sh": ("#",), ".ps1": ("#",), ".psm1": ("#",)}
JS_COMMENT = ("//", "*", "/*")


def call_text(text, start):
    """The text from `start` (an opening parenthesis) to its matching close, at most 400 characters."""
    depth = 0
    for i in range(start, min(len(text), start + 400)):
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        if depth == 0:
            return text[start:i + 1]
    return text[start:start + 400]


def findings(path, text):
    """(line number, stripped line) of each recursive delete in one file."""
    ext = path.suffix.lower()
    js = ext in (".ts", ".js", ".mjs")
    marks = JS_COMMENT if js else COMMENT.get(ext, ("#",))
    offsets, at = [], 0
    for line in text.splitlines(keepends=True):
        offsets.append(at)
        at += len(line)
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith(marks):
            continue
        rules = SHELL + (PY if ext == ".py" else JS if js else [])
        hit = any(r.search(line) for r in rules)
        if js and not hit:
            for m in JS_CALL.finditer(line):
                body = call_text(text, offsets[n - 1] + m.end() - 1)
                if re.search(r"\brecursive\s*:\s*true\b", body):
                    hit = True
        if hit:
            hits.append((n, s))
    return hits


def scan(root, folders=SCAN):
    """(relative path, extension, line, text) of every recursive delete outside the helpers."""
    # The helpers, and the two files that only name delete commands as text to classify them (this audit and the
    # bash/eval guard), delete nothing else.
    helpers = {HERE, HERE.with_name("temp_delete.py")}
    out = []
    visited = set()
    root = Path(root).resolve()
    for folder in folders:
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            rel = path.relative_to(root).as_posix()
            if (path.suffix.lower() not in EXTENSIONS or not path.is_file() or rel in GUARDS
                    or path.name.startswith("test_") or path.name.endswith(".test.ts")):
                continue
            real = path.resolve()
            if not real.is_relative_to(root) or real in visited or real in helpers or "vendor" in path.relative_to(root).parts:
                continue
            visited.add(real)
            text = path.read_text(encoding="utf-8", errors="replace")
            out += [(rel, path.suffix.lower(), n, s) for n, s in findings(path, text)]
    return out


def check(root, exceptions=None, folders=SCAN):
    exceptions = EXCEPTIONS if exceptions is None else exceptions
    failed, used = 0, set()
    for rel, ext, n, s in scan(root, folders):
        if (rel, s) in exceptions:
            used.add((rel, s))
            print(f"EXCEPTION {rel}:{n}: {s}  ({exceptions[(rel, s)]})")
            continue
        failed += 1
        helper = "from temp_delete import delete_tree" if ext == ".py" else "python tools/temp_delete.py delete <scratch-path>"
        print(f"FAIL {rel}:{n}: {s}\n  use the temp-only helper: {helper}")
    for rel, s in sorted(set(exceptions) - used):
        failed += 1
        print(f"FAIL stale exception {rel}: {s} (no such line any more; remove it from EXCEPTIONS)")
    print(f"DELETE AUDIT {'OK' if not failed else 'FAILED'}: {failed} finding(s), {len(used)} exception(s)")
    return 0 if not failed else 1


def selftest():
    passed = failed = 0

    def ok(cond, what):
        nonlocal passed, failed
        passed += bool(cond)
        failed += not cond
        if not cond:
            print(f"FAIL {what}")

    cases = {
        "a.py": ("import shutil\nshutil.rmtree(p)\n# shutil.rmtree(x)\nos.removedirs(q)\nsubprocess.run('rm -rf x', shell=True)\n"
                 "os.remove(f)\nPath(p).unlink()\n", [2, 4, 5]),
        "b.ps1": ("Remove-Item -Recurse -Force $x\nRemove-Item $f\n# Remove-Item -Recurse x\ncmd /c rmdir /s /q x\n"
                  "Get-ChildItem -Recurse\n[IO.Directory]::Delete($p, $true)\n", [1, 4, 6]),
        "c.ts": ("fs.rmSync(f, { force: true });\nfs.rmSync(d, {\n  recursive: true,\n});\n// fs.rmSync(x, {recursive: true})\n"
                 "fs.mkdirSync(d, { recursive: true });\nawait fs.promises.rm(d, { recursive: true });\n", [2, 7]),
        "d.sh": ("find . -name x -delete\nrm -f a\nrm -rf b\n", [1, 3]),
    }
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, (text, _lines) in cases.items():
            p = root / "Scripts" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        (root / ".omp" / "extensions").mkdir(parents=True)
        (root / ".omp" / "extensions" / "x.test.ts").write_text("fs.rmSync(d, { recursive: true })", encoding="utf-8")
        found = scan(root)
        for name, (_text, lines) in cases.items():
            got = [n for rel, _e, n, _s in found if rel.endswith(name)]
            ok(got == lines, f"{name}: lines {got} != {lines}")
        ok(not any(rel.endswith(".test.ts") for rel, *_ in found), "test files are not scanned")
        exc = {("Scripts/a.py", "shutil.rmtree(p)"): "x", ("Scripts/a.py", "gone()"): "y"}
        with contextlib.redirect_stdout(io.StringIO()):
            code = check(root, exc)
        ok(code == 1, "remaining findings and a stale exception fail the check")
    print(f"SELFTEST delete_audit: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="audit the repo scripts")
    mode.add_argument("--selftest", action="store_true", help="test the scanner on a temp tree")
    ap.add_argument("--project", type=Path, default=Path.cwd())
    ap.add_argument("--scan-dir", action="append", help="project-relative script directory (repeatable)")
    a = ap.parse_args()
    folders = a.scan_dir or SCAN
    if any(Path(p).is_absolute() or ".." in Path(p).parts for p in folders):
        ap.error("--scan-dir must be project-relative")
    return selftest() if a.selftest else check(a.project, folders=folders)


if __name__ == "__main__":
    sys.exit(main())
