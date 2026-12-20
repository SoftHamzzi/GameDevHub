"""Tests for harness/codex/hooks/pattern_rules.py. Run: python harness/codex/test_pattern_rules.py"""
import importlib.util
import os
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("pattern_rules", Path(__file__).parent / "hooks" / "pattern_rules.py")
pr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pr)

ROOT = os.path.abspath("proj")
RULE = {"name": "no-em-dash", "regex": "\u2014", "files": ["Assets/**/*.cs", "Text/*.txt"], "message": "no em dash"}


def patch(path: str, *lines: str, kind: str = "Add") -> str:
    return f"*** Begin Patch\n*** {kind} File: {path}\n" + "".join(f"+{x}\n" for x in lines) + "*** End Patch"


class GlobTests(unittest.TestCase):
    def test_double_star_spans_folders_and_may_be_empty(self):
        g = pr.glob_to_regex("Assets/**/*.cs")
        self.assertTrue(g.match("Assets/A.cs"))
        self.assertTrue(g.match("Assets/Scripts/Deep/A.cs"))
        self.assertFalse(g.match("Other/A.cs"))
        self.assertFalse(g.match("Assets/A.cs.meta"))

    def test_single_star_stays_in_one_folder(self):
        g = pr.glob_to_regex("Text/*.txt")
        self.assertTrue(g.match("Text/a.txt"))
        self.assertFalse(g.match("Text/sub/a.txt"))


class ViolationTests(unittest.TestCase):
    def hit(self, text, cwd=ROOT):
        return pr.find_violation(text, cwd, ROOT, [RULE])

    def test_added_em_dash_in_matching_file_is_blocked(self):
        self.assertEqual(self.hit(patch("Assets/A.cs", 'x = "a \u2014 b";')), RULE)

    def test_same_text_in_other_file_or_without_dash_passes(self):
        self.assertIsNone(self.hit(patch("Docs/a.md", "a \u2014 b")))
        self.assertIsNone(self.hit(patch("Assets/A.cs", 'x = "a, b";')))

    def test_removed_lines_are_not_checked(self):
        text = "*** Begin Patch\n*** Update File: Assets/A.cs\n@@\n-old \u2014 text\n+new text\n*** End Patch"
        self.assertIsNone(self.hit(text))

    def test_paths_are_resolved_from_session_cwd_to_project_root(self):
        sub = os.path.join(ROOT, "tools")
        self.assertEqual(self.hit(patch("../Assets/A.cs", "\u2014"), cwd=sub), RULE)
        self.assertIsNone(self.hit(patch("Assets/A.cs", "\u2014"), cwd=sub))  # tools/Assets/A.cs


if __name__ == "__main__":
    unittest.main()
