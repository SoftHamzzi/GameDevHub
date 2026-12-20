from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run_ue_generator as runner


class GeneratorTests(unittest.TestCase):
    def test_stub_validates_aliases_members_and_inheritance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stub = root / 'unreal.py'
            stub.write_text('class Base:\n    def save(self): pass\nclass Child(Base): pass\ndef log(message): pass\n', encoding='utf-8')
            generator = root / 'generate.py'
            generator.write_text('import unreal as ue\nfrom unreal import Child\nue.log("GENERATOR_OK")\nChild.save\nue.Child.missing\n', encoding='utf-8')
            self.assertEqual(runner.preflight(stub, [generator]), [(generator, 5, 'unreal.Child.missing')])

    def test_generator_uses_isolated_project_and_checks_fresh_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / 'repo'
            root.mkdir()
            project = root / 'Demo.uproject'
            script = root / 'Generate.py'
            content = root / 'Content'
            content.mkdir()
            original = content / 'keep.uasset'
            original.write_bytes(b'original')
            project.write_text('{}', encoding='utf-8')
            script.write_text('', encoding='utf-8')
            stages = []

            def fake_launch(args, cwd, env, stdout, timeout):
                self.assertNotEqual(cwd, root)
                self.assertEqual(cwd, Path(args[1]).parent)
                self.assertTrue(Path(args[2].partition('=')[2]).is_relative_to(cwd))
                self.assertIn('-AgentMode', args)
                self.assertTrue(Path(env['TEMP']).is_relative_to(cwd.parent))
                self.assertEqual(timeout, 5)
                stages.append(cwd)
                (cwd / 'Content/keep.uasset').write_bytes(b'modified inside copy')
                Path(next(s for s in args if s.startswith('-abslog=')).partition('=')[2]).write_text(
                    '[1][2]LogPython: GENERATOR_OK\n', encoding='utf-8')
                return 0

            with patch.object(runner, 'launch', side_effect=fake_launch):
                self.assertEqual(runner.run(project, root, script, [], root, 'GENERATOR_OK', 5, base, False), 0)
            self.assertEqual(original.read_bytes(), b'original')
            self.assertFalse(stages[0].exists())

    def test_suppressed_dialog_and_missing_marker_are_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'editor.log'
            stdout = Path(tmp) / 'stdout.log'
            log.write_text('LogPython: FIRST_OK not exact\n', encoding='utf-8')
            self.assertIn('missing', runner.verdict(log, stdout, 'FIRST_OK', 0))
            log.write_text('LogPython: FIRST_OK\n', encoding='utf-8')
            stdout.write_text('DIALOG_SUPPRESSED\n', encoding='utf-8')
            self.assertEqual(runner.verdict(log, stdout, 'FIRST_OK', 0), 'DIALOG_SUPPRESSED')
            self.assertEqual(runner.verdict(log, stdout, 'FIRST_OK', None), 'TIMEOUT')


if __name__ == '__main__':
    unittest.main()
