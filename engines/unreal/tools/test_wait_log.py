#!/usr/bin/env python3
"""Self-test for wait_log.py on a throwaway log."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wait_log  # noqa: E402


class WaitLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name)
        (self.project / "Saved/Logs").mkdir(parents=True)
        (self.project / "Saved/QA").mkdir(parents=True)
        self.log = self.project / "Saved/Logs/Game.log"
        self.offset = self.project / "Saved/QA/log_offset.txt"

    def tearDown(self):
        self.tmp.cleanup()

    def run_wait(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = wait_log.main([*args, "--project", str(self.project)])
        return code, out.getvalue()

    def test_reads_only_after_offset_and_saves_new_offset(self):
        self.log.write_text("old DONE\n", encoding="utf-8")
        self.offset.write_text(str(self.log.stat().st_size))
        with open(self.log, "a", encoding="utf-8") as f:
            f.write("noise\nnew DONE here\n")
        code, out = self.run_wait("DONE", "5")
        self.assertEqual(code, 0, out)
        self.assertIn("new DONE here", out)
        self.assertNotIn("old DONE", out)
        self.assertEqual(int(self.offset.read_text()), self.log.stat().st_size)
        self.assertTrue(list((self.project / "Saved/QA").glob("seg_*.log")))

    def test_fail_regex_and_timeout(self):
        self.log.write_text("Fatal error here\n", encoding="utf-8")
        code, out = self.run_wait("NEVER", "Fatal error", "5")
        self.assertEqual(code, 1, out)
        self.offset.write_text(str(self.log.stat().st_size))
        code, out = self.run_wait("NEVER", "1")
        self.assertEqual(code, 2, out)

    def test_rotated_log_restarts_offset(self):
        self.offset.write_text("999999")
        self.log.write_text("fresh DONE\n", encoding="utf-8")
        code, out = self.run_wait("DONE", "5")
        self.assertEqual(code, 0, out)

    def test_missing_log(self):
        for p in (self.project / "Saved/Logs").glob("*"):
            p.unlink()
        self.assertEqual(self.run_wait("X", "1")[0], 3)


if __name__ == "__main__":
    unittest.main()
