import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from arch_gate import DEFAULT_CONFIG, GitDiff, scan


class DiffFixture:
    def __init__(self, before=None, after=None):
        self.base, self.work = before or {}, after or {}
        self.before, self.after = set(self.base), set(self.work)
        self.changed = {path for path in self.before | self.after if self.base.get(path) != self.work.get(path)}

    def read(self, path, before):
        return (self.base if before else self.work).get(path, '')


class ArchitectureTests(unittest.TestCase):
    def rules(self, before, after, **config):
        return [f.rule for f in scan(DiffFixture(before, after), DEFAULT_CONFIG | config)]

    def test_hub_comments_and_friends_are_different_rules(self):
        hub, a, b = 'Source/Hub.h', 'Source/A.cpp', 'Source/B.cpp'
        baseline = {hub: 'struct Hub {};\n', a: '#include "Hub.h"\n', b: '#include "Hub.h"\n'}
        self.assertEqual(self.rules(baseline, baseline | {hub: 'struct Hub { /* note */ };\n'}, threshold=1),
                         ['HUB-COMMENT-ONLY'])
        code = 'struct Hub { friend class FHubImpl; friend struct Stranger; };\n'
        self.assertEqual(self.rules(baseline, baseline | {hub: code}, threshold=1), ['HUB-FRIEND'])
        self.assertEqual(self.rules(baseline, baseline | {hub: code}, threshold=2), [])

    def test_include_checks_transitive_fanout_without_new_translation_units(self):
        hub, leaf, nested = ('Source/Hub.h', 'Source/Leaf.h', 'Source/Nested.h')
        baseline = {hub: '', leaf: '#include "Nested.h"\n', nested: '',
                    'Source/A.cpp': '#include "Hub.h"\n', 'Source/B.cpp': '#include "Hub.h"\n'}
        after = baseline | {hub: '#include "Leaf.h"\n', 'Source/New.cpp': '#include "Hub.h"\n'}
        self.assertEqual(self.rules(baseline, after, threshold=2), [])
        findings = list(scan(DiffFixture(baseline, after), DEFAULT_CONFIG | {'threshold': 1}))
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].rule, 'HUB-INCLUDE-FANOUT')
        self.assertIn('2 existing file(s)', findings[0].message)
        self.assertIn('0 → 2 TUs', findings[0].message)

    def test_snapshot_treats_pch_as_compiler_fact_not_text(self):
        hub, pch, unseen = 'Source/Hub.h', 'Source/PCH.h', 'Source/Inactive.h'
        tus = ['Source/A.cpp', 'Source/B.cpp']
        baseline = {hub: '', pch: '#if 0\n#include "Inactive.h"\n#endif\n', unseen: ''} | {
            tu: '#include "Hub.h"\n' for tu in tus}
        findings = list(scan(DiffFixture(baseline, baseline | {hub: '#include "PCH.h"\n'}),
                             DEFAULT_CONFIG | {'threshold': 1}, {tu: {hub} for tu in tus}, {pch}))
        self.assertEqual(findings, [])

    def test_cook_does_not_ignore_runtime_method_in_settings_file(self):
        header = 'Source/PropSettings.h'
        cpp = 'Source/PropSettings.cpp'
        before = {header: 'class UPropSettings : public UDeveloperSettings { };', cpp: ''}
        after = before | {cpp: '''void UPropSettings::Config() { auto Key = TEXT("/Game/Props/Allowed"); }
void UOther::Run() { auto Key = TEXT("/Game/Props/Oops"); }
'''}
        findings = list(scan(DiffFixture(before, after), DEFAULT_CONFIG))
        self.assertEqual([(f.rule, f.line) for f in findings], [('COOK-RAW-PATH', 2)])
        self.assertIn('/Game/Props/Oops', findings[0].message)

    def test_cook_excludes_comments_existing_literals_and_test_paths(self):
        cpp = 'Source/Run.cpp'
        before = {cpp: 'auto Path = TEXT("/Game/Existing.Item");\n'}
        after = before | {cpp: before[cpp] + '''// auto Demo = "/Game/Comment";
#if WITH_DEV_AUTOMATION_TESTS
auto Fixture = "/Game/Test";
#else
auto Runtime = R"pkg(/Game/Runtime.Asset)pkg";
#endif
''', 'Source/Tests/Scenario.cpp': 'auto Path = "/Game/Fixture";'}
        findings = list(scan(DiffFixture(before, after), DEFAULT_CONFIG))
        self.assertEqual([(f.rule, f.line) for f in findings], [('COOK-RAW-PATH', 6)])

    def test_only_new_milestone_folders_are_blocked(self):
        before = {'Game/Content/M1/Old.uasset': 'binary'}
        after = before | {'Game/Content/M1/New.uasset': 'binary', 'Game/Content/F12/Prop.uasset': 'binary',
                          'Game/Content/Environment/M2/Prop.uasset': 'binary', 'Game/Content/Foliage/Prop.uasset': 'binary'}
        findings = list(scan(DiffFixture(before, after), DEFAULT_CONFIG))
        self.assertEqual([(f.rule, f.path) for f in findings], [('CONTENT-MILESTONE', 'Game/Content/F12')])

    def test_git_index_not_worktree_is_used_with_staged(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            subprocess.run(['git', 'init', '-q', tmp], check=True)
            target = path / 'Game/Content/M1/Asset.uasset'
            target.parent.mkdir(parents=True)
            target.write_text('asset', encoding='utf-8')
            subprocess.run(['git', '-C', tmp, 'add', '--', 'Game'], check=True)
            target.unlink()
            source = path / 'Game/Source/Inspect.cpp'
            source.parent.mkdir()
            source.write_text("""auto Asset = TEXT("Shape'/Game/Props/Panel.Panel'");\n""", encoding='utf-8')
            subprocess.run(['git', '-C', tmp, 'add', '--', 'Game/Source'], check=True)
            source.write_text('// unstaged worktree edit\n', encoding='utf-8')
            cli = [sys.executable, '-B', str(Path(__file__).with_name('arch_gate.py')), '--project', tmp, '--staged']
            result = subprocess.run(cli, capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn('BLOCK CONTENT-MILESTONE', result.stdout)
            self.assertIn('BLOCK COOK-RAW-PATH Game/Source/Inspect.cpp:1', result.stdout)
            config = path / 'policy.json'
            config.write_text(json.dumps({'modes': {'CONTENT-MILESTONE': 'warn', 'COOK-RAW-PATH': 'warn'}}), encoding='utf-8')
            warned = subprocess.run([*cli, '--config', str(config)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(warned.returncode, 0, warned.stderr)
            self.assertIn('WARN CONTENT-MILESTONE', warned.stdout)
            self.assertFalse(list(scan(GitDiff(path), DEFAULT_CONFIG)))


if __name__ == '__main__':
    unittest.main()
