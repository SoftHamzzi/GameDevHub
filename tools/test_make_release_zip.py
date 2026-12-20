import io
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import make_release_zip as m


def put(root, rel, text="x"):
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


class ReleaseZipTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.root = base / "kit"
        self.out = base / "out"
        r = self.root
        put(r, "BOOTSTRAP.md", "see [guide](docs/install/README.md) and [web](https://example.com) and [gone](missing.md)\n")
        put(r, "README.md", "[a](core/a.md#sec)\n")
        put(r, "core/a.md")
        put(r, "docs/install/README.md", "[up](../../README.md) [dir](../../core/)\n")
        put(r, "tools/release-exclude", "# comment\nnotes-*.txt\n")
        put(r, "notes-1.txt")
        put(r, ".git/HEAD")
        put(r, "_work/plan.md")
        put(r, "personal/USER.md")
        put(r, "examples/sample-project/README.mdf.md")
        put(r, "examples/kit-values/v.json", "{}")
        put(r, "tools/__pycache__/a.pyc")
        put(r, ".env", "A=1")
        put(r, "x.local.json")
        put(r, "key.pem")
        put(r, "leak.md", "token " + "ghp_" + "a" * 36)
        put(r, "doc.md", "mentions ghp_ and hf_ prefixes only")

    def run_tool(self, *extra):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = m.main(["--root", str(self.root), "--out-dir", str(self.out), "--date", "20261110", *extra])
        return code, buf.getvalue()

    def names(self):
        with zipfile.ZipFile(self.out / "GameDevHub-20261110.zip") as z:
            return set(z.namelist())

    def test_default_build(self):
        code, out = self.run_tool()
        self.assertEqual(code, 0)
        names = self.names()
        self.assertTrue(all(n.startswith("GameDevHub/") for n in names))
        for keep in ["BOOTSTRAP.md", "README.md", "core/a.md", "docs/install/README.md", "examples/kit-values/v.json", "examples/sample-project/README.mdf.md", "doc.md"]:
            self.assertIn("GameDevHub/" + keep, names)
        for drop in [".git/HEAD", "_work/plan.md", "personal/USER.md", "tools/__pycache__/a.pyc",
                     ".env", "x.local.json", "key.pem", "leak.md", "notes-1.txt"]:
            self.assertNotIn("GameDevHub/" + drop, names)
        self.assertIn(f"files: {len(names)}", out)
        for listed in [".git/", "_work/", "personal/", "leak.md", "key.pem"]:
            self.assertIn(listed, out)
        self.assertIn("WARNING", out)

    def test_dry_run_writes_nothing(self):
        code, out = self.run_tool("--dry-run")
        self.assertEqual(code, 0)
        self.assertFalse(self.out.exists())
        self.assertIn("dry run", out)

    def test_broken_link_reported_and_strict(self):
        code, out = self.run_tool("--dry-run")
        self.assertIn("BOOTSTRAP.md:1: missing.md", out)
        self.assertNotIn("docs/install/README.md", out.split("broken links")[1])
        self.assertEqual(code, 0)
        code, _ = self.run_tool("--dry-run", "--strict-links")
        self.assertEqual(code, 1)

    def test_rejects_non_kit_folder(self):
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(io.StringIO()):
            code = m.main(["--root", self._tmp.name])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
