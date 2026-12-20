import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import install_official_skills as m


def make_zip(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, text in files.items():
            zf.writestr(name, text)
    return buf.getvalue()


ZIP = make_zip({
    "plugin-abc/skills/unity-cli/SKILL.md": "---\nname: unity-cli\n---\n",
    "plugin-abc/skills/unity-cli/references/a.md": "ref",
    "plugin-abc/skills/ui/SKILL.md": "---\nname: ui\n---\n",
    "plugin-abc/skills/notaskill/readme.md": "no SKILL.md",
    "plugin-abc/README.md": "top",
    "plugin-abc/skills/../evil/SKILL.md": "traversal",
})


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dest = Path(self.tmp.name) / "plugin" / "skills"

    def tearDown(self):
        self.tmp.cleanup()

    def test_install_copies_skills_and_marker(self):
        out = m.install(self.dest, "c" * 40, ZIP, None, False)
        self.assertTrue(out.startswith("official-skills OK (2 skills"))
        self.assertTrue((self.dest / "unity-cli/references/a.md").is_file())
        self.assertFalse((self.dest / "notaskill").exists())
        self.assertFalse((self.dest.parent / "evil").exists())
        self.assertEqual(json.loads((self.dest / m.MARKER).read_text())["skills"], ["ui", "unity-cli"])

    def test_reinstall_is_idempotent_and_drops_removed_skills(self):
        m.install(self.dest, "a" * 40, ZIP, None, False)
        smaller = make_zip({"p/skills/ui/SKILL.md": "x"})
        m.install(self.dest, "b" * 40, smaller, None, False)
        self.assertFalse((self.dest / "unity-cli").exists())
        self.assertEqual(json.loads((self.dest / m.MARKER).read_text())["commit"], "b" * 40)

    def test_foreign_folder_needs_force(self):
        (self.dest / "ui").mkdir(parents=True)
        (self.dest / "ui/SKILL.md").write_text("mine")
        with self.assertRaises(m.InstallError):
            m.install(self.dest, "a" * 40, ZIP, None, False)
        self.assertEqual((self.dest / "ui/SKILL.md").read_text(), "mine")
        m.install(self.dest, "a" * 40, ZIP, None, True)
        self.assertIn("name: ui", (self.dest / "ui/SKILL.md").read_text())

    def test_plugin_manifest_and_verify(self):
        m.install(self.dest, "a" * 40, ZIP, "unity-official-skills", False)
        plugin = json.loads((self.dest.parent / "plugin.json").read_text())
        self.assertEqual(plugin["skills"], "./skills/")
        (self.dest / "ui/SKILL.md").unlink()
        with self.assertRaises(m.InstallError):
            m.verify(self.dest)

    def test_bad_archive(self):
        with self.assertRaises(m.InstallError):
            m.install(self.dest, "a" * 40, b"not a zip", None, False)


class DestinationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_project_harnesses_install_into_the_project(self):
        for harness, rel in (("omp", ".omp/skills"), ("claude-code", ".claude/skills"), ("codex", ".agents/skills")):
            dest, plugin, in_project = m.resolve_dest(harness, str(self.project), None)
            self.assertEqual(dest, self.project / rel)
            self.assertIsNone(plugin)
            self.assertTrue(in_project)

    def test_only_mixdog_uses_the_user_folder_as_a_plugin(self):
        dest, plugin, in_project = m.resolve_dest("mixdog", str(self.project), None)
        self.assertEqual(dest, Path.home() / ".GameDevHub/unity-official-skills/skills")
        self.assertEqual(plugin, "unity-official-skills")
        self.assertFalse(in_project)

    def test_missing_project_folder_is_an_error(self):
        with self.assertRaises(m.InstallError):
            m.resolve_dest("omp", str(self.project / "nope"), None)

    def test_project_install_ignores_only_its_own_folders(self):
        dest = self.project / ".omp/skills"
        (dest / "game-workflow").mkdir(parents=True)  # a kit skill that must stay tracked
        m.install(dest, "a" * 40, ZIP, None, False, in_project=True)
        lines = (dest / ".gitignore").read_text().splitlines()
        self.assertEqual(lines[1:], [f"/{m.MARKER}", "/ui/", "/unity-cli/"])
        self.assertTrue(m.verify(dest, in_project=True).startswith("official-skills OK"))
        (dest / ".gitignore").write_text("edited")
        with self.assertRaises(m.InstallError):
            m.verify(dest, in_project=True)

    def test_foreign_gitignore_is_not_overwritten(self):
        dest = self.project / ".claude/skills"
        dest.mkdir(parents=True)
        (dest / ".gitignore").write_text("mine\n")
        with self.assertRaises(m.InstallError):
            m.install(dest, "a" * 40, ZIP, None, False, in_project=True)
        self.assertEqual((dest / ".gitignore").read_text(), "mine\n")
        self.assertFalse((dest / "ui").exists())


if __name__ == "__main__":
    unittest.main()
