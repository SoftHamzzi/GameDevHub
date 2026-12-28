"""The Setup page: what it finds, what it refuses, and what it hands to GameDevKit."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import tempfile
from unittest.mock import call, patch

import kit
from hub_i18n import msg
from plugins import PLUGINS
import server
from server import MapServer
from test_dashboard import ServerCase, serving

PLUGIN = PLUGINS['asset-hub']
AFAR = {'Host': 'pc.example.ts.net', 'X-Forwarded-For': '100.64.1.2'}
# Speaks as GameDevKit's setup.py does, with one file it wants to change.
FAKE_KIT = '''
import hashlib, json, os, pathlib, sys
args = dict(part.lstrip("-").partition("=")[::2] for part in sys.argv[1:])
game = pathlib.Path(args["project"])
def say(value): print(json.dumps(value)); sys.exit(int("problem" in value))
def problem(code, **more): say({"problem": {"code": code, "text": "raw words", **more}})
store = pathlib.Path(args["state"]) / "projects" / hashlib.sha256(os.path.normcase(args["project"]).encode()).hexdigest()[:16] / "setup"
rules, old, installed = game / "RULES.md", store / "undo/undo.json", store / "installed.json"
if (game / "two").exists() and "engine-project" not in args: problem("several_engines", choices=["a", "b"])
if (game / "odd").exists(): problem("failed")
if "undo" in args:
    if not old.exists(): problem("nothing_to_undo")
    rules.write_text(json.loads(old.read_text())); old.unlink(); say({"restored": ["RULES.md"], "kept": []})
if "update-tools" in args: (pathlib.Path(args["state"]) / "tools/GameAssetHub/VERSION").write_text("1.1.0"); say({"written": []})
now = hashlib.sha256(rules.read_bytes() + args.get("on", "").encode()).hexdigest()
if "plan" in args: say({"protocol": PROTOCOL, "id": now, "files": [{"path": "RULES.md", "state": "both", "group": "rules", "diff": [["+", "new"]]}]})
if args["apply"] != now: problem("stale")
old.parent.mkdir(parents=True, exist_ok=True); old.write_text(json.dumps(rules.read_text())); rules.write_text("kit " + args.get("take", ""))
installed.write_text(json.dumps({"kit": "1.1.0"})); say({"written": ["RULES.md"]})
'''

FAKE_PACK = '''
import hashlib, json, os, pathlib, sys, zipfile
rest, game = sys.argv[1:], None
args = dict(part.lstrip("-").partition("=")[::2] for part in rest if part.startswith("--"))
assert args["name"] == "art-direction" and args["state"]
def say(value): print(json.dumps(value)); sys.exit(0)
if "undo" in args: say({"restored": ["x"], "kept": []})
into = [rest[at + 1:at + 3] for at, part in enumerate(rest) if part == "--into"]
packed = zipfile.ZipFile(args["new"])
if "plan" in args: say({"protocol": 1, "id": "1" * 64, "files": [], "into": into, "new": {name: packed.read(name).decode() for name in packed.namelist()}})
old = pathlib.Path(args["state"]) / "projects" / hashlib.sha256(os.path.normcase(args["project"]).encode()).hexdigest()[:16] / args["name"] / "undo/undo.json"
old.parent.mkdir(parents=True); old.write_text("{}")
(pathlib.Path(args["project"]) / "taken").write_text(args["take"]); say({"written": ["x"]})
'''


def git(folder, *args):
    return subprocess.run(['git', '-C', str(folder), '-c', 'user.name=t', '-c', 'user.email=t@example.com', *args], check=True, capture_output=True, text=True).stdout.strip()


class SetupCase(ServerCase):
    def setUp(self):
        super().setUp()
        self.settings.add(self.folder)
        self.trusted()
        self.state = self.settings.path.parent
        self.root = self.folder.resolve()
        self.put('RULES.md', 'mine')
        self.online = {name: self.home / f'online/{name}.git' for name in kit.SOURCES}
        for folder in self.online.values():
            folder.mkdir(parents=True)
            git(folder, 'init', '--quiet')
        sources = patch.dict(kit.SOURCES, {name: folder.as_uri() for name, folder in self.online.items()})
        sources.start()
        self.addCleanup(sources.stop)
        self.release('kit', '1.1.0', **{'setup.py': FAKE_KIT.replace('PROTOCOL', '1')})
        self.release('hub', '1.0.0', **{'server.py': 'x = 1\n'})
        self.release('asset-hub', '1.0.0', **{'server.py': '', 'VERSION': '1.0.0\n'})

    def release(self, name, version, **files):
        folder = self.online[name]
        for path, text in {'CHANGELOG.md': f'# Changelog\n\n## [{version}] - 2030-01-01\n', **files}.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text, encoding='utf-8', newline='\n')
        git(folder, 'add', '.')
        git(folder, 'commit', '--quiet', '-m', version)
        git(folder, 'tag', f'v{version}')

    def installed(self, **record):
        return self.put('installed.json', record, kit.Setup(self.state).store(self.root))

    def copy(self, name, folder, *options):
        folder.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['git', 'clone', '--quiet', '-c', 'core.autocrlf=false', *options, kit.SOURCES[name], str(folder)], check=True, capture_output=True)
        return folder

    def ask(self, running, status=200, **change):
        found, answer = self.request(running, 'POST', '/api/setup', {'change': change})
        self.assertEqual(found, status, answer)
        return answer if status == 200 else answer['error']


class SetupTests(SetupCase):
    def test_a_project_is_set_up_updated_and_taken_back(self):
        with serving(MapServer(0, self.settings)) as running:
            status, view = self.request(running, 'GET', '/api/setup')
            self.assertEqual((status, view['kit'], view['offline']), (200, {'version': None, 'latest': None, 'state': 'none', 'undo': False}, False))
            self.assertEqual(self.ask(running, do='check')['kit']['latest'], '1.1.0')
            plan = self.ask(running, do='plan')['plan']
            self.assertEqual(plan['files'][0]['state'], 'both')
            self.assertEqual((self.root / 'RULES.md').read_text(), 'mine')
            self.assertEqual(self.ask(running, do='plan', on=['audio'])['plan']['protocol'], 1)
            self.assertEqual(self.ask(running, 502, do='apply', id='0' * 64), msg('setup.stale'))
            done = self.ask(running, do='apply', id=plan['id'], take=['RULES.md'])
            self.assertEqual((done['written'], done['kit']['state'], done['kit']['version']), (1, 'current', '1.1.0'))
            self.assertEqual((self.root / 'RULES.md').read_text(), 'kit RULES.md')
            self.assertEqual(self.ask(running, do='undo')['restored'], 1)
            self.assertEqual((self.root / 'RULES.md').read_text(), 'mine')
            self.assertEqual(self.ask(running, 502, do='undo'), msg('setup.nothing_to_undo'))

    def test_a_newer_release_is_noticed_and_used(self):
        self.installed(kit='1.1.0')
        with serving(MapServer(0, self.settings)) as running:
            self.ask(running, do='plan')
            self.release('kit', '1.10.0', **{'setup.py': FAKE_KIT.replace('PROTOCOL', '2')})
            self.assertEqual(self.ask(running, do='check')['kit']['state'], 'current')  # Asked a moment ago.
            self.assertEqual(self.ask(running, do='check', again=True)['kit']['state'], 'new')
            self.assertEqual(self.ask(running, 502, do='plan'), msg('setup.newer_kit'))

    def test_what_was_set_up_before_is_recognised(self):
        def found():
            setup = kit.Setup(self.state)
            return setup.kit_version(self.root), setup.can_undo(self.root)
        self.assertEqual(found(), (None, False))
        self.put('.hub/values.json', {'GAME_TITLE': 'x'})
        # Records in the project itself say nothing: they can come from anybody.
        self.put('.hub/installed.json', {'kit': '9.9.9'})
        self.put('.hub/backup/undo.json', {'from': '1.1.0', 'to': '1.2.3', 'files': []})
        self.assertEqual(found(), ('1.0.0', False))
        store = self.installed(kit='1.2.3').parent
        self.put('undo/undo.json', {'files': []}, store)
        self.assertEqual(found(), ('1.2.3', True))
        self.installed(kit='half')
        self.assertEqual(found(), ('1.0.0', True))

    def test_without_a_network_the_last_kit_still_works(self):
        with serving(MapServer(0, self.settings)) as running:
            with patch.dict(kit.SOURCES, {name: (self.home / 'nowhere').as_uri() for name in kit.SOURCES}):
                view = self.ask(running, do='check')
                self.assertEqual((view['offline'], view['hub']['state']), (True, 'unknown'))
                with patch.object(kit, 'releases', side_effect=AssertionError('that look had no answer, and nobody asked for another')):
                    self.assertEqual(self.ask(running, 502, do='plan'), msg('setup.no_network'))
                    self.assertEqual(self.ask(running, 502, do='update', tool='hub'), msg('setup.no_network'))
            self.ask(running, do='check', again=True)
            self.ask(running, do='plan')
            with patch.dict(kit.SOURCES, {name: (self.home / 'nowhere').as_uri() for name in kit.SOURCES}):
                self.assertTrue(self.ask(running, do='check', again=True)['offline'])
                self.assertIn('id', self.ask(running, do='plan')['plan'])

    def test_a_kit_that_cannot_show_its_changes_is_not_run(self):
        shutil.rmtree(self.online['kit'] / '.git', onerror=lambda remove, path, _: (Path(path).chmod(0o700), remove(path)))
        git(self.online['kit'], 'init', '--quiet')
        self.release('kit', '1.0.0')
        with serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.ask(running, 502, do='plan'), msg('setup.old_kit'))
        self.assertFalse((self.state / 'kit').exists())

    def test_what_the_kit_asks_or_says_reaches_the_page(self):
        with serving(MapServer(0, self.settings)) as running:
            (self.root / 'two').mkdir()
            self.assertEqual(self.ask(running, do='plan')['plan'], {'ask': 'engine_project', 'choices': ['a', 'b']})
            self.assertIn('id', self.ask(running, do='plan', engine_project='a')['plan'])
            (self.root / 'odd').mkdir()
            self.assertEqual(self.ask(running, 502, do='plan', engine_project='a'), 'raw words')

    def test_only_this_pc_changes_anything(self):
        self.settings.write(phone_access=True)
        self.installed(kit='1.1.0')
        with serving(MapServer(0, self.settings)) as running, patch.object(running.door, 'private', return_value=True), \
                patch.object(kit, 'releases', side_effect=AssertionError('no network for others')):
            status, view = self.request(running, 'GET', '/api/setup', **AFAR)
            self.assertEqual((status, view['this_pc'], view['kit']['version']), (200, False, '1.1.0'))
            for change in ({'do': 'check'}, {'do': 'plan'}, {'do': 'undo'}, {'do': 'update', 'tool': 'hub'}, {'do': 'plan', 'tool': 'art'}):
                self.assertEqual(self.request(running, 'POST', '/api/setup', {'change': change}, **AFAR), (403, {'error': msg('only_on_the_pc')}))
                for headers in ({'Origin': 'https://example.com'}, {'Host': 'example.com'}, {'Sec-Fetch-Site': 'cross-site'}):
                    self.assertEqual(self.request(running, 'POST', '/api/setup', {'change': change}, **headers), (403, {'error': msg('address_refused')}))

    def test_a_project_whose_settings_name_another_folder_is_not_written(self):
        other = self.home / 'other'
        other.mkdir()
        (other / 'RULES.md').write_text('theirs')
        self.config(root=other.as_posix())
        with serving(MapServer(0, self.settings)) as running:
            for change in ({'do': 'plan'}, {'do': 'apply', 'id': '0' * 64}, {'do': 'undo'}, {'do': 'undo', 'tool': 'art'}, {'do': 'update', 'tool': 'asset-hub'}):
                self.assertEqual(self.ask(running, 502, **change), msg('setup.other_folder', path=str(other.resolve())))
            with patch.object(kit, 'HERE', self.copy('hub', self.home / 'mine')):  # The dashboard's own copy is not the project's.
                self.assertEqual(self.ask(running, do='update', tool='hub')['updated'], 'hub')
        self.assertEqual([path.name for path in other.iterdir()], ['RULES.md'])

    def test_new_releases_are_looked_for_only_when_asked(self):
        with serving(MapServer(0, self.settings)) as running:
            self.ask(running, do='check')
            running.kit.checked = float('-inf')  # The page stayed open for a while.
            with patch.object(kit, 'releases', side_effect=AssertionError('nobody asked')):
                self.assertIn('id', self.ask(running, do='plan')['plan'])

    def test_a_request_that_makes_no_sense_runs_nothing(self):
        with serving(MapServer(0, self.settings)) as running, patch.object(kit.subprocess, 'run', side_effect=AssertionError('nothing runs')):
            running.kit.latest, running.kit.checked = {'kit': None}, float('inf')
            for change in (None, [], {}, {'do': 'format'}, {'do': 'plan', 'project': 'C:/'}, {'do': 'apply'}, {'do': 'apply', 'id': 'x'}, {'do': 'update', 'tool': 'kit'}, {'do': 'update'}, {'do': 'plan', 'tool': 'hub'},
                           {'do': 'plan', 'tool': ['art']}, {'do': 'plan', 'tool': 'art', 'on': ['x']}, {'do': 'undo', 'tool': 'art', 'take': []},
                           {'do': 'apply', 'id': '0' * 64, 'take': 'RULES.md'}, {'do': 'apply', 'id': '0' * 64, 'take': [['x']]}, {'do': 'apply', 'id': '0' * 64, 'harness': 'a\nb'}):
                self.assertEqual(self.request(running, 'POST', '/api/setup', {'change': change})[0], 400, change)
        self.assertEqual(kit.choices({'harness': '--undo', 'on': ['--take', 'x']}), ['--harness=--undo', '--on=--take,x'])


class ArtTests(SetupCase):
    """The optional skill. FAKE_PACK stands in for GameDevKit's pack.py and says what it was given."""

    def setUp(self):
        super().setUp()
        self.release('kit', '1.1.1', **{'tools/pack.py': FAKE_PACK})

    def art(self, version, name=None):
        self.release('art', version, **{kit.ART_SKILL + '/SKILL.md': f'skill {version}\n', kit.ART_SKILL + '/VERSION': (name or version) + '\n'})

    def test_it_goes_where_the_ai_tools_of_the_project_look(self):
        self.assertEqual(kit.art_folders(self.root), {})
        for folder in ('.claude', '.codex', '.agents'):
            (self.root / folder).mkdir()
        self.assertEqual(kit.art_folders(self.root), {'.claude/skills/art-direction': None, '.agents/skills/art-direction': None})
        self.put('.omp/skills/art-direction/VERSION', '0.1.0\n')
        self.assertEqual(kit.art_folders(self.root), {'.omp/skills/art-direction': '0.1.0'})
        self.put('.omp/skills/art-direction/VERSION', 'mine')
        self.assertEqual(kit.art_folders(self.root), {'.omp/skills/art-direction': None})

    def test_it_is_installed_and_updated_from_its_releases(self):
        self.art('0.1.0')
        with serving(MapServer(0, self.settings)) as running:
            view = self.ask(running, do='check')
            self.assertEqual(view['art'], {'version': None, 'latest': '0.1.0', 'state': 'none', 'undo': False, 'why': msg('setup.art_no_tool')})
            self.assertEqual(self.ask(running, 502, do='plan', tool='art'), msg('setup.art_no_tool'))
            (self.root / '.claude/skills').mkdir(parents=True)
            plan = self.ask(running, do='plan', tool='art')['plan']
            self.assertEqual((plan['installed'], plan['kit'], plan['new'], plan['into']),
                             (None, '0.1.0', {'SKILL.md': 'skill 0.1.0\n', 'VERSION': '0.1.0\n'}, [['.claude/skills/art-direction', '-']]))
            self.ask(running, do='apply', tool='art', id=plan['id'], take=['a'])
            self.assertEqual((self.root / 'taken').read_text(), 'a')
            self.put('.claude/skills/art-direction/VERSION', '0.1.0\n')
            self.art('0.2.0')
            view = self.ask(running, do='check', again=True)['art']
            self.assertEqual((view['version'], view['latest'], view['state']), ('0.1.0', '0.2.0', 'new'))
            plan = self.ask(running, do='plan', tool='art')['plan']
            self.assertEqual((plan['installed'], plan['new']['VERSION'], Path(plan['into'][0][1]).name), ('0.1.0', '0.2.0\n', '0.1.0.zip'))
            self.assertEqual(self.ask(running, do='undo', tool='art')['restored'], 1)

    def test_a_release_that_is_not_there_yet_is_no_error(self):
        (self.root / '.omp/skills').mkdir(parents=True)
        with serving(MapServer(0, self.settings)) as running:
            with patch.dict(kit.SOURCES, art=(self.home / 'nowhere').as_uri()):
                view = self.ask(running, do='check')
                self.assertEqual((view['offline'], view['art']['state'], view['art']['why']), (False, 'none', msg('setup.art_no_release')))
                self.assertEqual(view['kit']['latest'], '1.1.1')
                self.assertEqual(self.ask(running, 502, do='plan', tool='art'), msg('setup.art_no_release'))
            # A tag without the skill, and one that is not the release it says it is, are not offered in the first place.
            for make in (lambda: self.release('art', '0.0.9'), lambda: self.art('0.1.0', name='0.9.0')):
                make()
                view = self.ask(running, do='check', again=True)['art']
                self.assertEqual((view['latest'], view['why']), (None, msg('setup.art_no_release')))
                self.assertEqual(self.ask(running, 502, do='plan', tool='art'), msg('setup.art_no_release'))
            self.art('0.2.0')
            self.assertEqual(self.ask(running, do='check', again=True)['art']['latest'], '0.2.0')


class UpdateTests(SetupCase):
    def shown(self, view):
        [plugin] = view['plugins']
        return plugin['version'], plugin['latest'], plugin['state'], plugin.get('why')

    def forward(self, folder, version='1.1.0'):
        commit = kit.releases('hub')[version]
        staged = kit.stage('hub', version, commit, Path(tempfile.mkdtemp(dir=self.home), 'hub'), among=True)
        kit.move_forward(folder, version, commit, staged)

    def refused(self, folder, message):
        before = git(folder, 'rev-parse', 'HEAD')
        with self.assertRaises(kit.SetupError) as error:
            self.forward(folder)
        self.assertEqual(error.exception.message, msg(message))
        self.assertEqual(git(folder, 'rev-parse', 'HEAD'), before)

    def test_the_dashboard_updates_its_own_copy_and_starts_again(self):
        folder = self.copy('hub', self.home / 'mine')
        with patch.object(kit, 'HERE', folder), serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.ask(running, do='check')['hub'], {'version': '1.0.0', 'latest': '1.0.0', 'state': 'current'})
            self.release('hub', '1.1.0', **{'server.py': 'x = 2\n'})
            self.assertEqual(self.ask(running, do='check', again=True)['hub'], {'version': '1.0.0', 'latest': '1.1.0', 'state': 'new', 'why': None})
            self.assertFalse(running.again)
            self.assertEqual(self.ask(running, do='update', tool='hub')['hub']['version'], '1.1.0')
            self.assertTrue(running.again)
        self.assertEqual((folder / 'server.py').read_text(), 'x = 2\n')

    def a_day_later(self):
        self.settings.write(update_checked=self.settings.read()['update_checked'] - server.UPDATE_EVERY)

    def health(self, running):
        answer = self.request(running, 'GET', '/api/health')[1]
        return answer['version'], answer['newer']

    def test_a_newer_release_goes_in_by_itself_and_github_is_asked_once_a_day(self):
        folder = self.copy('hub', self.home / 'mine')
        with patch.object(kit, 'HERE', folder), patch.object(kit, 'releases', side_effect=kit.releases) as asked, \
                serving(MapServer(0, self.settings)) as running:
            self.assertFalse(running.update_itself())
            self.assertEqual((asked.call_args_list, self.health(running)), ([call('hub')], ('1.0.0', None)))
            self.release('hub', '1.1.0', **{'server.py': 'x = 2\n'})
            self.assertFalse(running.update_itself())  # It was asked within the day.
            self.assertEqual(asked.call_count, 1)
            self.a_day_later()
            self.assertTrue(running.update_itself())
            self.assertEqual(asked.call_args_list, [call('hub')] * 2)
            # The running code is still the old one, until the server has started again.
            self.assertEqual(self.health(running), ('1.0.0', '1.1.0'))
        self.assertEqual((folder / 'server.py').read_text(), 'x = 2\n')

    def test_with_the_switch_off_only_the_page_asks(self):
        folder = self.copy('hub', self.home / 'mine')
        self.release('hub', '1.1.0', **{'server.py': 'x = 2\n'})
        with patch.object(kit, 'HERE', folder), serving(MapServer(0, self.settings)) as running:
            self.assertTrue(self.request(running, 'GET', '/api/setup')[1]['auto'])
            self.assertFalse(self.ask(running, do='auto', on=False)['auto'])
            self.ask(running, 400, do='auto', on='no')
            self.assertEqual(self.request(running, 'POST', '/api/setup', {'change': {'do': 'auto', 'on': True}}, **AFAR)[0], 403)
            with patch.object(kit, 'releases', side_effect=AssertionError('nobody asked')):
                self.assertFalse(running.update_itself())
                self.assertEqual(self.health(running), ('1.0.0', None))
            self.ask(running, do='check')
            self.assertEqual(self.health(running), ('1.0.0', '1.1.0'))
        with serving(MapServer(0, self.settings)) as running:  # Both are remembered.
            self.assertFalse(running.update_itself())
            self.assertFalse(self.request(running, 'GET', '/api/setup')[1]['auto'])
        self.assertEqual((folder / 'server.py').read_text(), 'x = 1\n')

    def test_the_automatic_update_refuses_what_the_button_refuses(self):
        folder = self.copy('hub', self.home / 'mine')
        with patch.object(kit, 'HERE', folder), serving(MapServer(0, self.settings)) as running:
            def stays(source):
                self.a_day_later()
                self.assertFalse(running.update_itself())
                self.assertEqual((folder / 'server.py').read_text(), source)
                self.ask(running, do='check')  # And the dashboard goes on answering.

            self.release('hub', '1.1.0', **{'server.py': 'this is not Python\n'})
            stays('x = 1\n')
            self.release('hub', '1.2.0', **{'server.py': 'x = 3\n'})
            (folder / 'server.py').write_text('x = 0  # mine\n')
            stays('x = 0  # mine\n')
            git(folder, 'commit', '-am', 'mine')
            stays('x = 0  # mine\n')
            self.assertEqual(self.health(running), ('1.0.0', '1.2.0'))

    def test_a_copy_with_work_in_it_stays_as_it_is(self):
        folder = self.copy('hub', self.home / 'mine')
        self.release('hub', '1.1.0', **{'server.py': 'x = 2\n'})
        (folder / 'notes.txt').write_text('mine')
        self.refused(folder, 'setup.changed_copy')
        git(folder, 'add', '.')
        git(folder, 'commit', '-m', 'mine')
        self.refused(folder, 'setup.own_commits')
        git(folder, 'remote', 'set-url', 'origin', 'https://example.com/other.git')
        self.refused(folder, 'setup.not_official')
        inside = self.home / 'mine/unpacked'
        inside.mkdir()
        self.refused(inside, 'setup.not_a_clone')

    def test_settings_that_change_what_an_update_does_stop_it(self):
        folder = self.copy('hub', self.home / 'mine')
        for key in ('alias.st', 'user.signingkey', 'branch.main.vscode-merge-base', 'remote.origin.gh-resolved'):
            git(folder, 'config', key, 'base')
        self.assertIsNone(kit.why_not(folder))
        self.release('hub', '1.1.0', **{'server.py': 'x = 2\n'})
        for section, key in (('url.https://example.com/', 'insteadOf'), (f"remote.{kit.SOURCES['hub']}", 'url'), ('filter.x', 'smudge'), ('merge.x', 'driver')):
            git(folder, 'config', f'{section}.{key}', 'base')
            self.refused(folder, 'setup.own_settings')
            git(folder, 'config', '--remove-section', section)

    def test_a_file_git_ignores_is_not_replaced(self):
        folder = self.copy('hub', self.home / 'mine')
        (folder / '.git/info/exclude').write_text('notes.txt\n')
        (folder / 'notes.txt').write_text('mine')
        self.release('hub', '1.1.0', **{'notes.txt': 'theirs'})
        self.refused(folder, 'setup.not_moved')
        git(folder, 'checkout', '--quiet', '--detach')
        self.refused(folder, 'setup.not_moved')
        self.assertEqual((folder / 'notes.txt').read_text(), 'mine')

    def test_a_release_that_does_not_start_never_takes_the_old_ones_place(self):
        folder = self.copy('hub', self.home / 'mine')
        self.release('hub', '1.1.0', **{'server.py': 'this is not Python\n'})
        with patch.object(kit, 'HERE', folder), patch.object(kit, 'move_forward', side_effect=AssertionError('nothing is moved')), \
                serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.ask(running, 502, do='update', tool='hub'), msg('setup.does_not_start'))
        self.assertEqual([path.name for path in self.state.glob('new-*')], [])
        self.assertEqual((folder / 'server.py').read_text(), 'x = 1\n')
        self.assertEqual(git(folder, 'status', '--porcelain'), '')

    def test_only_the_copy_in_the_owners_folder_is_updated(self):
        self.put('hub_config.json', {})
        elsewhere = self.home / 'elsewhere'
        for folder in (elsewhere, self.root / kit.OLD_PLACE / 'GameAssetHub'):
            self.put('server.py', '', folder)
            self.put('VERSION', '1.0.0', folder)
        self.release('asset-hub', '1.1.0', VERSION='1.1.0\n')
        with serving(MapServer(0, self.settings)) as running:
            for folder, why in ((elsewhere, msg('setup.elsewhere', name=PLUGIN.name)), (self.root / kit.OLD_PLACE / 'GameAssetHub', msg('setup.with_the_kit'))):
                self.config(plugins={'asset-hub': {'server': (folder / 'server.py').as_posix(), 'config': 'hub_config.json'}})
                self.assertEqual(self.shown(self.ask(running, do='check')), ('1.0.0', '1.1.0', 'new', why))
                self.assertEqual(self.ask(running, 502, do='update', tool='asset-hub'), msg('setup.elsewhere', name=PLUGIN.name))
            self.copy('asset-hub', self.state / 'tools/GameAssetHub', '--branch', 'v1.0.0')
            self.config(plugins={'asset-hub': {'config': 'hub_config.json'}})
            self.assertEqual(self.shown(self.ask(running, do='check'))[2], 'unknown')  # Another project's.
            self.installed(kit='1.1.0', off=[], folders={})
            self.assertIsNone(self.shown(self.ask(running, do='check'))[3])
            answer = self.ask(running, do='update', tool='asset-hub')
            self.assertEqual((self.shown(answer)[0::2], answer['trust']['settled']), (('1.1.0', 'current'), True))
            self.assertFalse(running.again)

    def test_an_asset_hub_cannot_send_the_question_elsewhere(self):
        class Page(BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append(self.path)
                self.send_response(302 if self.path == '/api/update' else 200)
                self.send_header('Location', '/elsewhere')
                self.end_headers()
                self.wfile.write(b'{"version": "9.9.9"}')

            def log_message(self, *_):
                pass
        asked = []
        with serving(ThreadingHTTPServer(('127.0.0.1', 0), Page)) as page:
            self.assertIsNone(PLUGIN.version(f'http://127.0.0.1:{page.server_port}'))
        self.assertEqual(asked, ['/api/update'])

    def test_an_asset_hub_that_does_not_say_its_version_is_asked(self):
        project = self.config(plugins={'asset-hub': {'url': 'http://127.0.0.1:8765'}})
        view = kit.Setup(self.home).view
        self.assertEqual(self.shown(view(project, {'asset-hub': '1.2.0'})), ('1.2.0', None, 'unknown', None))
        self.assertEqual(self.shown(view(project)), (None, None, 'unknown', None))
