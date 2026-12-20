from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

import delete_audit
import doc_rows
import temp_delete


class HygieneTests(unittest.TestCase):
    def test_split_keeps_checklist_identity_and_remaps_references(self):
        long_cell = 'Evidence sentence. ' * 55
        body = f'# Plan\n\n| ID | Result | Evidence |\n| --- | --- | --- |\n| FEATURE-01 | PASS | {long_cell}|\n\nNext section.\n'
        result = doc_rows.split_doc(body, 'Plan.md')
        text = '\n'.join(result.lines)
        self.assertIn('FEATURE-01', text)
        self.assertIn('PASS', text)
        self.assertIn('→ 주 FEATURE-01', text)
        self.assertIn('Evidence sentence.', text)
        self.assertTrue(all(len(row.encode('utf-8')) <= doc_rows.LIMIT for row in result.lines))
        maps = {'Plan': result}
        ref = doc_rows.build_ref(maps)
        updated = doc_rows.rewrite_refs('Plan.md:7', maps, ref)
        row = int(updated.rsplit(':', 1)[1])
        self.assertEqual(result.lines[row - 1], 'Next section.')

    def test_document_check_does_not_ignore_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            file = str(Path(tmp) / 'lost.md')
            self.assertEqual(doc_rows.cmd_check([file]), 1)

    def test_delete_audit_distinguishes_single_file_and_recursive_operations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scripts = root / 'custom'
            scripts.mkdir()
            (scripts / 'weeding.py').write_text('Path(file).unlink()\nshutil.rmtree(tree)\n', encoding='utf-8')
            hits = delete_audit.scan(root, ['custom'])
            self.assertEqual(hits, [('custom/weeding.py', '.py', 2, 'shutil.rmtree(tree)')])
            with redirect_stdout(io.StringIO()) as output:
                code = delete_audit.check(root, {('custom/weeding.py', 'removed()'): 'obsolete'}, ['custom'])
            self.assertEqual(code, 1)
            self.assertIn('stale exception', output.getvalue())

    def test_temp_delete_rejects_repository_roots_even_under_temp(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / 'repo'
            (repo / '.git/objects').mkdir(parents=True)
            work = root / 'scratch'
            (work / 'nested').mkdir(parents=True)
            (work / 'nested/asset').write_text('temporary', encoding='utf-8')
            for path in (root, repo, repo / '.git/objects'):
                with self.subTest(path=path), self.assertRaises(temp_delete.RefusedDelete):
                    temp_delete.delete_tree(path, repo=repo)
            temp_delete.delete_tree(work, repo=repo)
            self.assertFalse(work.exists())
            self.assertTrue((repo / '.git/objects').is_dir())


if __name__ == '__main__':
    unittest.main()
