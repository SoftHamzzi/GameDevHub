"""Delete a scratch directory only when it is strictly inside the OS temp dir.

  from temp_delete import delete_tree
  delete_tree(path, ignore_errors=True)
  python tools/temp_delete.py --selftest

delete_tree resolves the real path (junctions and symlinks included) and raises RefusedDelete unless that path is
strictly inside the real OS temp dir and touches no never-list path: a drive root, the user home or one of its direct
children, the repo root, its .git or anything inside .git, or an ancestor of these. ignore_errors covers only the
delete itself (a file in use), never a refusal. shutil.rmtree does not descend into junctions on Windows, so a link
inside the tree is removed, not followed. delete_audit.py --check makes every recursive delete in the scripts go
through here.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".hub/values.json").is_file()),
            HERE.parent.parent)


class RefusedDelete(Exception):
    """The target is not strictly inside the OS temp dir, or is a never-list path."""


def _key(p):
    return os.path.normcase(os.path.realpath(p))


def protected_hit(real, home=None, repo=None):
    """The never-list path that deleting `real` (already resolved) would remove, or None."""
    real = os.path.normcase(real)
    home = _key(home or Path.home())
    repo = _key(repo or REPO)
    git = os.path.join(repo, ".git")
    if real == git or real.startswith(git + os.sep):
        return real
    if os.path.dirname(real) == real or os.path.dirname(real) == home:
        return real
    for p in (home, repo, git):
        if p == real or p.startswith(real.rstrip(os.sep) + os.sep):
            return real
    return None


def check_target(path, home=None, repo=None):
    """The real path delete_tree would delete; raises RefusedDelete when it must not."""
    real = os.path.realpath(os.path.abspath(path))
    hit = protected_hit(real, home, repo)
    if hit:
        raise RefusedDelete(f"refused to delete {path}: protected path {hit}")
    root = _key(tempfile.gettempdir())
    key = os.path.normcase(real)
    if not key.startswith(root.rstrip(os.sep) + os.sep):
        raise RefusedDelete(f"refused to delete {path}: {real} is not inside the OS temp dir {root}")
    return real


def delete_tree(path, ignore_errors=False, *, repo=None):
    """Recursively delete a checked scratch directory, never resolving a linked target for deletion."""
    absolute = os.path.abspath(path)
    real = check_target(absolute, repo=repo)
    # Select the resolved sandbox path only when no path component was a link.
    root = Path(tempfile.gettempdir())
    unlinked = os.path.join(os.path.realpath(root), os.path.relpath(absolute, root)) if Path(absolute).is_relative_to(root) else absolute
    if os.path.normcase(unlinked) != os.path.normcase(real):
        raise RefusedDelete(f"refused to delete {path}: path follows a link or junction")
    shutil.rmtree(real, ignore_errors=ignore_errors)


def selftest():
    passed = failed = 0

    def ok(cond, what):
        nonlocal passed, failed
        passed += bool(cond)
        failed += not cond
        if not cond:
            print(f"FAIL {what}")

    def refused(path, **kw):
        try:
            check_target(path, **kw)
        except RefusedDelete:
            return True
        return False

    base = Path(tempfile.mkdtemp(prefix="GameHubTempDeleteSelftest-"))
    try:
        tree = base / "tree" / "sub"
        tree.mkdir(parents=True)
        (tree / "f.txt").write_text("x", encoding="utf-8")
        delete_tree(base / "tree")
        ok(not (base / "tree").exists(), "a tree inside temp is deleted")
        ok(refused(tempfile.gettempdir()), "the temp root itself is refused")
        ok(refused(REPO), "the repo root is refused")
        ok(refused(REPO / ".git" / "objects"), "inside .git is refused")
        ok(refused(Path.home() / "Documents"), "a home child is refused")
        ok(refused(Path(REPO.anchor)), "the drive root is refused")
        ok(refused(base / ".." / ".." / "x"), "traversal out of temp is refused")
        if sys.platform == "win32":
            outside = base / "other"
            outside.mkdir()
            (outside / "keep.txt").write_text("keep", encoding="utf-8")
            parent = base / "with-link"
            parent.mkdir()
            link = parent / "link"
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(outside)], check=True, capture_output=True)
            try:
                delete_tree(link)
            except RefusedDelete:
                ok(True, "a link itself is refused")
            else:
                ok(False, "a link itself is refused")
            delete_tree(parent)
            ok((outside / "keep.txt").is_file(), "a junction inside the tree is removed, not followed")
        fake = base / "fake"
        (fake / "home" / "Docs").mkdir(parents=True)
        (fake / "repo" / ".git").mkdir(parents=True)
        kw = {"home": fake / "home", "repo": fake / "repo"}
        ok(refused(fake / "repo", **kw) and refused(fake / "repo" / ".git" / "x", **kw)
           and refused(fake / "home" / "Docs", **kw) and refused(fake, **kw),
           "the never-list beats the temp exception")
        ok(not refused(fake / "repo" / "sub", **kw) and not refused(fake / "home" / "Docs" / "x", **kw),
           "paths below the never-list inside temp are allowed")
    finally:
        delete_tree(base, ignore_errors=True)
    print(f"SELFTEST temp_delete: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 3 or sys.argv[1] != "delete":
        sys.exit("usage: python tools/temp_delete.py delete <scratch-path> | --selftest")
    try:
        delete_tree(sys.argv[2])
    except (RefusedDelete, OSError) as exc:
        sys.exit(str(exc))
