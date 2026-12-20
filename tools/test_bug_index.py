"""Tests for bug_index.py. Run: python -m unittest tools/test_bug_index.py (or from tools/)."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bug_index import find_duplicates, main  # noqa: E402

ID = "BUG-20261104-02"
HEADER = "| 항목 | 확인 종류 | 결과 | 증거 |\n|---|---|---|---|\n"


class FindDuplicatesTest(unittest.TestCase):
    def test_duplicate_plan_rows(self):
        rows = [(ID, "DOCS/plan/M1.md", 3, ""), (ID, "DOCS/plan/M2.md", 9, "")]
        self.assertEqual(len(find_duplicates([], rows)), 1)

    def test_tags_with_different_symptoms(self):
        tags = [(ID, "a.cpp", 1, "door stuck | c | d"), (ID, "b.cpp", 2, "cart lost | c | d")]
        self.assertEqual(len(find_duplicates(tags, [])), 1)

    def test_same_symptom_and_continuation_pass(self):
        tags = [(ID, "a.cpp", 1, "door stuck | c | d"), (ID, "b.cpp", 2, "Door  stuck | c2 | d"),
                (ID, "c.cpp", 3, "(same bug, other path)")]
        self.assertEqual(find_duplicates(tags, [(ID, "DOCS/plan/M1.md", 3, "")]), [])


class ProjectRunTest(unittest.TestCase):
    """Runs main() on a throwaway project tree and checks the exit code and report lines."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "DOCS" / "plan").mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_tool(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = main(["--root", str(self.root), *args])
        return code, out.getvalue()

    def cpp_args(self):
        return ["--src", "Source", "--ext", ".cpp,.h", "--check"]

    def test_passed_row_with_matching_cpp_tag_in_non_milestone_plan(self):
        # Plan ids are not only M*: a C1/T1 plan must be read too.
        self.write("DOCS/plan/C1_character.md", HEADER + f"| **{ID}** door stuck | 자동 | 통과 | `Game.Door.Opens` |\n")
        self.write("Source/Door/DoorTests.cpp", f"// BUG: {ID} | door stuck | hinge order | 2026-11-04\n")
        code, out = self.run_tool(*self.cpp_args())
        self.assertEqual(code, 0, out)
        self.assertIn("check: 0 mismatch(es), 0 duplicate(s)", out)

    def test_passed_row_without_tag_fails(self):
        self.write("DOCS/plan/M1_core.md", HEADER + f"| {ID} door stuck | 자동 | 통과 (2026-11-04) | test X |\n")
        self.write("Source/Door/DoorTests.cpp", "// no tag here\n")
        code, out = self.run_tool(*self.cpp_args())
        self.assertEqual(code, 1)
        self.assertIn(f"{ID} is 통과 but no test carries a BUG tag", out)

    def test_unconfirmed_row_without_tag_is_not_a_mismatch(self):
        self.write("DOCS/plan/M1_core.md", HEADER + f"| {ID} door stuck | 자동 | 미확인 | not reproduced |\n")
        self.write("Source/a.cpp", "\n")
        code, out = self.run_tool(*self.cpp_args())
        self.assertEqual(code, 0, out)

    def test_tag_without_plan_row_fails(self):
        self.write("DOCS/plan/M1_core.md", HEADER)
        self.write("Source/a.h", f"// BUG: {ID} | door stuck | c | d\n")
        code, out = self.run_tool(*self.cpp_args())
        self.assertEqual(code, 1)
        self.assertIn(f"tag {ID} has no plan row", out)

    def test_gdscript_hash_comment_and_extension_filter(self):
        self.write("DOCS/plan/F1_feature.md", HEADER + f"| {ID} door stuck | 자동 | 통과 | test_door.gd |\n")
        self.write("tests/test_door.gd", f"func test_door():\n\t# BUG: {ID} | door stuck | c | d\n\tpass\n")
        # Same id in a file type that is not scanned: must be ignored, else it would count as a tag.
        self.write("tests/notes.txt", f"# BUG: BUG-20990101-1 | other | c | d\n")
        code, out = self.run_tool("--src", "tests", "--ext", ".gd", "--comment", "#", "--check")
        self.assertEqual(code, 0, out)
        self.assertIn("Test tags (1):", out)

    def test_wrong_comment_prefix_finds_no_tag(self):
        # A GDScript tag scanned with the C++ prefix must not be found (so the row fails loudly).
        self.write("DOCS/plan/F1_feature.md", HEADER + f"| {ID} door stuck | 자동 | 통과 | test_door.gd |\n")
        self.write("tests/test_door.gd", f"# BUG: {ID} | door stuck | c | d\n")
        code, out = self.run_tool("--src", "tests", "--ext", "gd", "--check")
        self.assertEqual(code, 1)
        self.assertIn("Test tags (0):", out)

    def test_custom_pass_word(self):
        self.write("DOCS/plan/M1_core.md", "| Item | Check | Result | Evidence |\n|---|---|---|---|\n"
                   f"| {ID} door stuck | auto | Pass | none |\n")
        self.write("Source/a.cs", "// nothing\n")
        code, out = self.run_tool("--src", "Source", "--ext", ".cs", "--pass", "Pass", "--check")
        self.assertEqual(code, 1)
        self.assertIn(f"{ID} is Pass but no test", out)

    def test_missing_folder_is_an_error_not_a_clean_pass(self):
        # A typo in --src or --plans would otherwise report 0 tags, 0 rows and exit 0.
        self.write("Source/a.cpp", "\n")
        code, out = self.run_tool("--src", "Sourse", "--ext", ".cpp", "--check")
        self.assertEqual(code, 2)
        self.assertIn("folder not found", out)
        code, out = self.run_tool("--src", "Source", "--ext", ".cpp", "--plans", "DOCS/plans", "--check")
        self.assertEqual(code, 2)

    def test_list_mode_never_fails(self):
        self.write("DOCS/plan/M1_core.md", HEADER + f"| {ID} door stuck | 자동 | 통과 | x |\n")
        self.write("Source/a.cpp", "\n")
        code, out = self.run_tool("--src", "Source", "--ext", ".cpp")
        self.assertEqual(code, 0)
        self.assertIn("Plan rows (1):", out)


if __name__ == "__main__":
    unittest.main()
