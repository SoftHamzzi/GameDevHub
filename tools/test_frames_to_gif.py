#!/usr/bin/env python3
"""Self-test for frames_to_gif.py. Needs no ffmpeg: it checks the command and the PNG completeness probe."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frames_to_gif as g  # noqa: E402

IEND = b"\x00\x00\x00\x00IEND\xaeB`\x82"


class FramesToGifTest(unittest.TestCase):
    def test_command_uses_one_pass_palette(self):
        cmd = g.gif_command("ffmpeg", "out", "x.gif", 4.5, 10, 640)
        vf = cmd[cmd.index("-vf") + 1]
        self.assertIn("palettegen", vf)
        self.assertIn("paletteuse", vf)
        self.assertIn("scale=640:-1", vf)
        self.assertEqual(cmd[cmd.index("-framerate") + 1], "4.5000")
        self.assertTrue(cmd[cmd.index("-i") + 1].endswith("frame_%04d.png"))

    def test_width_zero_keeps_size(self):
        cmd = g.gif_command("ffmpeg", "out", "x.gif", 10, 10, 0)
        self.assertNotIn("scale=", cmd[cmd.index("-vf") + 1])

    def test_png_written_needs_iend(self):
        with tempfile.TemporaryDirectory() as d:
            done = Path(d) / "a.png"
            done.write_bytes(b"\x89PNG" + b"x" * 20 + IEND)
            part = Path(d) / "b.png"
            part.write_bytes(b"\x89PNG" + b"x" * 40)
            self.assertTrue(g.png_written(done))
            self.assertFalse(g.png_written(part))
            self.assertFalse(g.png_written(Path(d) / "none.png"))

    def test_missing_first_frame_is_input_error(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(g.main([d, str(Path(d) / "o.gif")]), 2)


if __name__ == "__main__":
    unittest.main()
