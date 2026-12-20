#!/usr/bin/env python3
"""Self-test for status_check.py. Run: python -B -m unittest discover -s tools -p "test_*.py" """
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import status_check  # noqa: E402

LANES = status_check.DEFAULTS["lanes"]
HEADER = "# STATUS\n\nShort header. Cap 100 lines.\n"


def board(cards=None, header=HEADER):
    """A STATUS text with every lane; cards maps a lane index to a list of card text blocks."""
    cards = cards or {}
    out = [header.rstrip("\n")]
    for i, name in enumerate(LANES):
        out += ["", "## " + name]
        out += cards.get(i, [])
    return "\n".join(out) + "\n"


class StatusCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "DOCS/plan").mkdir(parents=True)
        (self.root / "DOCS/design").mkdir()
        (self.root / "DOCS/plan/F1_a.md").write_text("# F1\n\n상태: 미구현, 승인 대기\n", encoding="utf-8")
        (self.root / "DOCS/design/04_x.md").write_text("# x\n", encoding="utf-8")
        (self.root / "src").mkdir()
        (self.root / "src/a.cpp").write_text("x\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, text):
        checker = status_check.Checker(self.root, {})
        errors, _ = checker.check(text.splitlines())
        return [m for _, m in errors]

    def test_empty_board_passes(self):
        self.assertEqual(self.run_check(board()), [])

    def test_valid_cards_pass(self):
        text = board({
            0: ["- [ ] Ask (2026-11-10)", "  asks about `DOCS/plan/F1_a.md`"],
            2: ["- [ ] Build F1 (2026-11-10)", "  `src/a.cpp`, 기획 04"],
            5: ["- [x] Done (2026-11-10)"],
        })
        self.assertEqual(self.run_check(text), [])

    def test_cap(self):
        text = board({3: [f"- [ ] c{i} (2026-11-10)" for i in range(100)]})
        self.assertTrue(any(m.startswith("CAP") for m in self.run_check(text)))

    def test_notes_limit_and_card_format(self):
        text = board({3: ["- [ ] a (2026-11-10)", "  1", "  2", "  3", "- [ ] no date"]})
        msgs = self.run_check(text)
        self.assertTrue(any(m.startswith("NOTES") for m in msgs))
        self.assertTrue(any("YYYY-MM-DD" in m for m in msgs))

    def test_done_lane_checkbox(self):
        text = board({5: ["- [ ] Done (2026-11-10)"], 3: ["- [x] Later (2026-11-10)"]})
        msgs = self.run_check(text)
        self.assertEqual(len([m for m in msgs if "checkbox" in m]), 2)

    def test_ref_lane_needs_existing_path(self):
        self.assertTrue(any(m.startswith("REF") for m in self.run_check(board({0: ["- [ ] Q (2026-11-10)"]}))))
        msgs = self.run_check(board({2: ["- [ ] Q (2026-11-10)", "  `src/missing.cpp`"]}))
        self.assertTrue(any(m.startswith("PATH") for m in msgs))
        # a later lane needs no reference
        self.assertEqual(self.run_check(board({3: ["- [ ] Q (2026-11-10)"]})), [])

    def test_bare_path_under_harness_dot_folder(self):
        # bare paths count under any dot folder at the root (the harness folder), whatever the harness is
        (self.root / ".claude/agents").mkdir(parents=True)
        (self.root / ".claude/agents/qa.md").write_text("x", encoding="utf-8")
        self.assertEqual(self.run_check(board({0: ["- [ ] Q .claude/agents/qa.md (2026-11-10)"]})), [])
        msgs = self.run_check(board({0: ["- [ ] Q .claude/agents/none.md (2026-11-10)"]}))
        self.assertTrue(any(m.startswith("PATH") for m in msgs))

    def test_lane_order_and_missing(self):
        text = board().replace("## " + LANES[1], "## xx")
        msgs = self.run_check(text)
        self.assertTrue(any("missing lane" in m for m in msgs))
        self.assertTrue(any("unknown lane" in m for m in msgs))

    def test_header_paragraph_limit(self):
        self.assertTrue(any("header paragraph" in m for m in self.run_check(board(header="# STATUS\n\n" + "x" * 500 + "\n"))))
        self.assertTrue(any("one paragraph" in m for m in self.run_check(board(header="# STATUS\n\nA\n\nB\n"))))

    def test_plan_conflict(self):
        text = board({2: ["- [ ] Build (2026-11-10)", "  `DOCS/plan/F1_a.md` 빌드 통과"]})
        self.assertTrue(any(m.startswith("CONFLICT") for m in self.run_check(text)))

    def test_custom_lanes_and_cap(self):
        checker = status_check.Checker(self.root, {"lanes": ["A", "B"], "max_lines": 5, "ref_lanes": ["A"]})
        errors, _ = checker.check("# STATUS\n\nh\n\n## A\n- [ ] x (2026-11-10)\n\n## B\n".splitlines())
        msgs = [m for _, m in errors]
        self.assertTrue(any(m.startswith("CAP") for m in msgs))
        self.assertTrue(any(m.startswith("REF") for m in msgs))

    def test_cli_fence_and_exit_code(self):
        proposal = self.root / "dream.md"
        proposal.write_text("# Dream\n\n```markdown\n" + board() + "```\n", encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = status_check.main(["--check", "--fence", "--root", str(self.root), str(proposal)])
        self.assertEqual(code, 0, out.getvalue())
        bad = self.root / "bad.md"
        bad.write_text(board({2: ["- [ ] no date"]}), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(status_check.main(["--check", "--root", str(self.root), str(bad)]), 1)


if __name__ == "__main__":
    unittest.main()
