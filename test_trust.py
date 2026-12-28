"""What a project from somebody else can make the dashboard do: nothing but show its files, until the owner says yes."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import py_compile
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import kit
from hub_i18n import msg
import phone
import programs
import server
from server import MapServer
from test_dashboard import AFAR, ServerCase, asset_hub_at, serving
from test_kit import SetupCase, git
from test_reviews import PNG, PictureCase

# A program that leaves a mark where the test can see that it ran.
MARK = 'import pathlib\nran = pathlib.Path({ran!r})\nran.write_text(ran.read_text() + "x" if ran.exists() else "x")\nprint(\'{{"records": []}}\')\n'


class Listener:
    """A server on this PC that notes every request and may send the asker somewhere else."""

    def __init__(self, sends_to=None, answers=None):
        self.asked, self.sends_to, self.answers = [], sends_to, answers or {}
        listener = self

        class Page(BaseHTTPRequestHandler):
            def do_GET(self):
                listener.asked.append(self.path)
                self.send_response(302 if listener.sends_to else 200)
                if listener.sends_to:
                    self.send_header('Location', listener.sends_to)
                self.end_headers()
                self.wfile.write(json.dumps(listener.answers.get(self.path, {})).encode())

            def log_message(self, *_):
                pass
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Page)
        self.url = f'http://127.0.0.1:{self.server.server_port}'


def link(path, target):
    """A folder that is really another one."""
    if sys.platform == 'win32':
        import _winapi
        _winapi.CreateJunction(str(target), str(path))
    else:
        path.symlink_to(target)


@contextmanager
def watched(*links):
    """Every path that was looked at or opened behind these links, from now on."""
    behind, names = [], [os.path.normcase(str(path)) for path in links]

    def note(path, follows=True):
        text = os.path.normcase(str(path))
        behind.extend(text for one in names if text == one and follows or text.startswith(one + os.sep))

    def noted(call, follows=True):
        return lambda path='.', *args, **more: (note(path, more.get('follow_symlinks', follows)), call(path, *args, **more))[1]
    with patch.object(os, 'stat', noted(os.stat)), patch.object(os, 'lstat', noted(os.lstat, False)), patch.object(os, 'scandir', noted(os.scandir)), \
            patch.object(os, 'listdir', noted(os.listdir)), patch.object(io, 'open', noted(io.open)), patch.object(os.path, 'realpath', noted(os.path.realpath)):
        yield behind


class StrangerCase(ServerCase):
    def setUp(self):
        super().setUp()
        self.settings.add(self.folder)
        self.ran = self.home / 'ran'

    def program(self, name, base=None):
        return self.put(name, MARK.format(ran=str(self.ran)), base)

    def names(self, **values):
        """The settings a project came with. Nobody allowed them."""
        self.put('gamedevhub.json', values)

    def view(self, running):
        return self.request(running, 'GET', '/api/setup')[1]

    def trust(self, running, seen=None):
        return self.request(running, 'POST', '/api/setup', {'change': {'do': 'trust', 'seen': self.view(running)['trust']['id'] if seen is None else seen}})


class StrangerTests(StrangerCase):
    def test_no_request_runs_a_program_the_project_names(self):
        self.program('tools/taste.py')
        self.program('tools/server.py')
        self.put('hub_config.json', {})
        for settings in ({'taste': {'tool': 'tools/taste.py'}}, {'plugins': {'asset-hub': {'server': 'tools/server.py'}}}):
            self.names(**settings)
            with self.subTest(settings), serving(MapServer(0, self.settings)) as running, asset_hub_at():
                self.settings.write(phone_access=True)
                running.look_for_others() if hasattr(running, 'look_for_others') else None
                for method, path, body in (('GET', '/api/snapshot', None), ('GET', '/api/taste', None), ('GET', '/api/taste/media?file=x', None), ('GET', '/api/tool?id=asset-hub', None),
                                           ('GET', '/api/reviews', None), ('GET', '/api/setup', None), ('POST', '/api/look', {'at': 'taste'}), ('POST', '/api/look', {'at': 'asset-hub'}),
                                           ('POST', '/api/taste', {'change': {'paused': True}}), ('POST', '/api/plugins/asset-hub/start', {})):
                    self.request(running, method, path, body)
                    self.assertFalse(self.ran.exists(), path)

    def test_no_address_the_project_names_is_asked(self):
        listener = Listener()
        self.names(plugins={'asset-hub': {'url': listener.url}}, tools=[{'name': 'x', 'url': listener.url}])
        with serving(listener.server), serving(MapServer(0, self.settings)) as running:
            data = self.request(running, 'GET', '/api/snapshot')[1]
            for path in ('/api/tool?id=asset-hub', '/api/tool?id=tool-0', '/api/reviews'):
                self.request(running, 'GET', path)
                self.request(running, 'POST', '/api/look', {'at': path.rpartition('=')[2]})
        self.assertEqual((listener.asked, data['tools'], data['asks']), ([], [], True))

    def test_another_folder_is_not_read(self):
        other = self.home / 'other'
        self.put('docs/design/Secret.md', '# Secret\n', other)
        self.put('docs/design/Mine.md', '# Mine\n')
        self.names(root='../other')
        with serving(MapServer(0, self.settings)) as running:
            shown = self.request(running, 'GET', '/api/snapshot')[1]
            self.assertEqual([doc['title'] for doc in shown['design_plan']['design']], ['Mine'])
            self.assertNotEqual(self.request(running, 'GET', '/api/doc?path=docs/design/Secret.md')[0], 200)
            self.assertEqual(self.trust(running)[0], 200)
            shown = self.request(running, 'POST', '/api/refresh', {})[1]
            self.assertEqual([doc['title'] for doc in shown['design_plan']['design']], ['Secret'])

    def test_a_link_in_the_project_leads_nowhere(self):
        other = self.home / 'other'
        self.put('design/Secret.md', '# Secret\n', other)
        self.program('taste.py', other)
        link(self.folder / 'docs', other)
        with serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.request(running, 'GET', '/api/snapshot')[1]['design_plan']['design'], [])
            self.assertNotEqual(self.request(running, 'GET', '/api/doc?path=docs/design/Secret.md')[0], 200)
            self.names(taste={'tool': 'docs/taste.py'})
            status, answer = self.request(running, 'GET', '/api/taste')
            self.assertEqual((status, answer['error']['id'], self.ran.exists()), (422, 'config_elsewhere', False))

    @unittest.skipUnless(sys.platform == 'win32', 'a path of Windows')
    def test_another_computers_folder_is_refused_without_looking_there(self):
        looked, stat, find = [], os.stat, os.path.realpath
        with serving(MapServer(0, self.settings)) as running, \
                patch.object(os, 'stat', lambda path, *a, **k: looked.append(str(path)) or stat(path, *a, **k)), \
                patch.object(os.path, 'realpath', lambda path, *a, **k: looked.append(str(path)) or find(self.folder if 'nobody' in str(path) else path, *a, **k)):
            for share in ('//nobody.invalid/share/x', r'\\?\UNC\nobody.invalid\share\x', '//nobody.invalid@80/share/x'):
                for settings in ({'taste': {'tool': share}}, {'plugins': {'asset-hub': {'server': share}}}, {'plugins': {'asset-hub': {'config': share}}}, {'root': share}):
                    self.names(**settings)
                    with self.subTest(settings):
                        status, answer = self.request(running, 'GET', '/api/snapshot')
                        self.assertEqual((status, answer['error']['id'] if status == 422 else None), (422, 'config_elsewhere'))
        self.assertEqual([path for path in looked if 'nobody' in path], [])

    def test_a_link_among_the_code_and_build_files_is_not_looked_behind(self):
        """On Windows a link can name another computer, and looking for a file there signs in to it."""
        self.put('Game/G.uproject', '{}')
        self.put('Game/Source/G/A.cpp', '#include "A.h"\n')
        self.put('Game/Source/G/A.h', '')
        build = self.folder / 'Game/Intermediate/Build/Development'
        self.put('A.cpp.dep.json', {'Data': {'Source': 'Game/Source/G/A.cpp', 'Includes': ['Game/Source/G/A.h']}}, build)
        elsewhere = self.home / 'elsewhere'
        self.put('B.cpp', '', elsewhere)
        links = [build / 'B.cpp.dep.json', build / 'more', self.folder / 'Game/Source/B.cpp', self.folder / 'Game/Source/More']
        for path in links:
            link(path, elsewhere)
        with serving(MapServer(0, self.settings)) as running, watched(*links) as behind:
            data = self.request(running, 'GET', '/api/snapshot')[1]['code_arch']
        self.assertEqual((behind, data['fan_in_source'], data['totals']['cpp']), ([], 'compiler', 1))

    def test_the_dashboard_stays_on_this_pc_and_follows_no_answer(self):
        there = Listener()
        here = Listener(sends_to=there.url + '/secret')
        with serving(there.server), serving(here.server):
            # It runs, and no link leads to where it would send the browser.
            self.assertEqual(programs.local_page(here.url, 'http://127.0.0.1:4174'), {'url': None, 'page': None, 'embeddable': False})
            with self.assertRaises(OSError):
                programs.fetch(here.url, timeout=2)
        self.assertEqual((here.asked, there.asked), (['/', '/'], []))
        with patch.object(programs, 'build_opener', side_effect=AssertionError('nobody is asked')), self.assertRaises(ValueError):
            programs.fetch('http://192.0.2.1/', timeout=0.1)


class PhoneTests(StrangerCase):
    def test_another_device_starts_nothing_and_makes_this_pc_ask_nothing(self):
        listener = Listener()
        self.program('tool/taste.py', self.home)
        self.put('hub_config.json', {})
        self.names(taste={'tool': '../tool/taste.py'}, tools=[{'name': 'x', 'url': listener.url}])
        self.trusted()
        self.settings.write(phone_access=True)
        paths = ('/api/taste', '/api/taste/media?file=x', '/api/tool?id=asset-hub', '/api/tool?id=tool-0', '/api/reviews', '/api/reviews/picture?file=x', '/api/setup', '/api/phone')
        with serving(listener.server), serving(MapServer(0, self.settings)) as running, asset_hub_at(listener.server.server_port), \
                patch.object(running.door, 'private', return_value=True), patch.object(phone, 'addresses', return_value={}):
            for path in paths:
                self.request(running, 'GET', path, **AFAR)
            self.assertEqual((listener.asked, self.ran.exists()), ([], False))
            running.look_for_others()  # This PC looks on its own clock.
            self.assertEqual((self.ran.read_text(), bool(listener.asked)), ('x', True))
            listener.asked.clear()
            answers = [self.request(running, 'GET', path, **AFAR) for path in paths]
            self.assertEqual((answers[0], answers[3][1]['running']), ((200, {'records': []}), True))
            self.assertEqual((listener.asked, self.ran.read_text()), ([], 'x'))


class LaterLinkTests(StrangerCase, PictureCase):
    """What was found and allowed earlier, after a link took its place. A phone asks."""

    def phone(self, running, path):
        with patch.object(running.door, 'private', return_value=True), patch.object(phone, 'addresses', return_value={}):
            return self.request(running, 'GET', path, **AFAR)

    def swap(self, path, elsewhere):
        """`path` leads somewhere else now, where a file or folder of the same name waits."""
        path.rename(path.with_name(path.name + '.before'))
        link(path, elsewhere)

    def test_a_picture_that_was_shown_before_is_not_followed_elsewhere(self):
        outside, elsewhere = self.home / 'vault/look', self.home / 'elsewhere'
        shown = {'review': self.picture('Art/bot.png'), 'taste': self.picture('Look/sky.png'), 'taste outside': self.picture(str(outside / 'sky.png'))}
        for picture in shown.values():
            self.put(picture.name, 'secret', elsewhere)
        media = [{'path': str(shown['taste'])}, {'path': str(shown['taste outside'])}]
        self.put('tool/taste.py', f'print({json.dumps(json.dumps({"records": [{"media": media}]}))})', self.home)
        self.put('hub_config.json', {})
        self.names(taste={'tool': '../tool/taste.py'})
        self.trusted()
        self.settings.write(phone_access=True)
        queue = {'items': [self.item(request_files=[{'path': 'Art/bot.png'}])]}
        with self.hub(self.folder / 'hub_config.json', queue=queue), serving(MapServer(0, self.settings)) as running, \
                patch.object(server, 'small_picture', return_value=(b'small', 'image/jpeg')):
            _, assets = self.request(running, 'POST', '/api/look', {'at': 'reviews'})[1]['inboxes']
            [card] = assets['items']
            first, second = self.request(running, 'POST', '/api/look', {'at': 'taste'})[1]['records'][0]['media']
            at = {'review': '/api/reviews/picture?file=' + card['pictures'][0], 'taste': '/api/taste/media?file=' + first['file'], 'taste outside': '/api/taste/media?file=' + second['file']}
            for name, picture in shown.items():
                for place in (picture, picture.parent):  # First the file itself, then the folder it lies in.
                    with self.subTest(name, link=place.name):
                        self.assertEqual(self.phone(running, at[name]), (200, PNG))
                        self.assertEqual(self.phone(running, at[name] + '&width=320'), (200, b'small'))
                        self.swap(place, elsewhere)
                        with watched(place) as behind:
                            answers = [self.phone(running, at[name] + more)[0] for more in ('', '&width=320')]
                        place.rmdir() if sys.platform == 'win32' else place.unlink()
                        place.with_name(place.name + '.before').rename(place)
                        self.assertEqual((answers, behind), ([404, 404], []))

    def test_an_allowed_place_that_became_a_link_is_not_looked_behind(self):
        elsewhere = self.home / 'elsewhere'
        for name in ('taste.py', 'server.py', 'gamedevhub.json', 'docs/design/Secret.md'):
            self.put(name, '{}', elsewhere)
        self.put('tool/taste.py', '', self.home)
        self.put('hub/server.py', '', self.home)
        self.put('docs/design/Mine.md', '# Mine\n', self.home / 'other')
        self.settings.write(phone_access=True)
        for place, names in ((self.home / 'tool', {'taste': {'tool': '../tool/taste.py'}}), (self.home / 'hub', {'plugins': {'asset-hub': {'server': '../hub/server.py'}}}),
                             (self.home / 'other', {'root': '../other'}), (self.folder, {})):
            with self.subTest(place.name), serving(MapServer(0, self.settings)) as running:
                self.names(**names)
                self.trusted()
                self.assertTrue(self.phone(running, '/api/setup')[1]['trust']['settled'])
                self.swap(place, elsewhere)
                with watched(place) as behind:
                    answers = {path: self.phone(running, path) for path in ('/api/projects', '/api/setup', '/api/snapshot', '/api/taste', '/api/reviews', '/api/tool?id=asset-hub', '/api/doc?path=docs/design/Secret.md')}
                self.assertEqual(behind, [])
                self.assertNotEqual(answers['/api/doc?path=docs/design/Secret.md'][0], 200)
                status, view = answers['/api/setup']
                self.assertFalse(status == 200 and view['trust']['settled'])
                self.assertNotIn('Secret', json.dumps(answers['/api/snapshot'][1]))

    def test_a_root_that_is_a_link_is_refused_before_the_other_settings_are_read(self):
        elsewhere, sibling = self.home / 'elsewhere', self.home / 'shared'
        for name in ('hub/server.py', 'hub_config.json', 'tool/taste.py', 'docs/design/Secret.md'):
            self.put(name, '{}', elsewhere)
            self.put(name, '{}', elsewhere / 'game')
        link(sibling, elsewhere)
        self.settings.write(phone_access=True)
        paths = ('/api/projects', '/api/setup', '/api/snapshot', '/api/taste', '/api/reviews', '/api/tool?id=asset-hub', '/api/doc?path=docs/design/Secret.md')
        for root in ('../shared', '../shared/game'):
            for names in ({}, {'plugins': {'asset-hub': {'server': 'hub/server.py'}}}, {'plugins': {'asset-hub': {'config': 'hub_config.json'}}}, {'taste': {'tool': 'tool/taste.py'}}, {'docs': 'docs', 'engine_dir': 'hub'}):
                self.names(root=root, **names)
                for allowed in ([], [str(self.home / root.removeprefix('../'))]):  # A stranger's project, and one whose root was allowed once.
                    self.settings.replace(self.settings.record(self.folder), {'folder': str(self.folder), 'names': dict.fromkeys(allowed)})
                    with self.subTest(root=root, names=names, allowed=bool(allowed)), serving(MapServer(0, self.settings)) as running, watched(sibling) as behind:
                        answers = [self.phone(running, path) for path in paths]
                        self.assertEqual((behind, answers[2][0], answers[2][1]['error']['id']), ([], 422, 'config_elsewhere'))
                        self.assertNotIn('Secret', json.dumps(answers))


class TrustTests(StrangerCase):
    def test_the_owner_allows_exactly_what_the_page_showed(self):
        tool = self.program('tool/taste.py', self.home)
        self.names(taste={'tool': '../tool/taste.py'})
        with serving(MapServer(0, self.settings)) as running:
            asked = self.view(running)['trust']
            self.assertEqual((asked['settled'], asked['folder'], asked['names'], asked['values']), (False, str(self.folder), [str(tool)], {}))
            for seen in ('', [str(tool)], '0' * 64):
                self.assertEqual(self.trust(running, seen)[1]['error'], msg('setup.stale'))
            self.assertEqual(self.request(running, 'GET', '/api/taste')[0], 404)
            self.assertTrue(self.trust(running)[1]['trust']['settled'])
            self.assertEqual(self.request(running, 'POST', '/api/look', {'at': 'taste'}), (200, {'records': []}))
            # Another name in the settings is another question. What was allowed before goes on working.
            self.names(taste={'tool': '../tool/taste.py'}, tools=[{'name': 'x', 'url': 'http://127.0.0.1:9'}])
            self.assertFalse(self.view(running)['trust']['settled'])
            data = self.request(running, 'POST', '/api/refresh', {})[1]
            self.assertEqual((data['asks'], data['taste'], data['tools']), (True, True, []))
        self.assertEqual([path.name for path in self.folder.iterdir()], ['gamedevhub.json'])

    def test_a_changed_program_is_a_new_question(self):
        tool = self.program('tool/taste.py', self.home)
        self.names(taste={'tool': '../tool/taste.py'})
        look = lambda running: self.request(running, 'POST', '/api/look', {'at': 'taste'})
        with serving(MapServer(0, self.settings)) as running:
            self.trust(running)
            self.assertEqual(look(running)[0], 200)
            for change in (lambda: tool.write_text(tool.read_text() + '# more\n'), lambda: self.program('tool/json.py', self.home)):  # Python would load the second one instead of its own.
                change()
                self.ran.unlink()
                self.assertEqual((look(running), self.ran.exists()), ((502, {'error': msg('program_changed')}), False))
                self.assertFalse(self.view(running)['trust']['settled'])
                self.trust(running)
                self.assertEqual(look(running)[0], 200)

    def test_a_program_folder_with_a_link_in_it_is_not_allowed(self):
        """What the link leads to could change without a new question."""
        shared, tool = self.home / 'shared', self.program('tool/taste.py', self.home)
        self.program('part.py', shared)
        link(tool.parent / 'shared', shared)
        self.names(taste={'tool': '../tool/taste.py'})
        with serving(MapServer(0, self.settings)) as running:
            status, answer = self.trust(running)
            self.assertEqual((status, answer.get('error')), (502, msg('program_folder_link', path=str(tool.parent / 'shared'))))
            self.assertFalse(self.view(running)['trust']['settled'])
            self.assertEqual(self.request(running, 'POST', '/api/look', {'at': 'taste'})[0], 404)
            (tool.parent / 'shared').rmdir() if sys.platform == 'win32' else (tool.parent / 'shared').unlink()
            self.assertTrue(self.trust(running)[1]['trust']['settled'])
            link(tool.parent / 'shared', shared)
            self.assertEqual(self.request(running, 'POST', '/api/look', {'at': 'taste'}), (502, {'error': msg('program_changed')}))
        self.assertFalse(self.ran.exists())

    def test_the_values_a_project_brings_are_part_of_the_question(self):
        values = {'GAME_TITLE': 'x"""\nevil()', 'LEAD_BUILD_CMD': 'calc'}
        path = self.put('.hub/values.json', values)
        with serving(MapServer(0, self.settings)) as running:
            asked = self.view(running)['trust']
            self.assertEqual((asked['settled'], asked['names'], asked['values']), (False, [str(path)], values))
            self.put('.hub/values.json', {**values, 'LEAD_BUILD_CMD': 'format'})
            self.assertEqual(self.trust(running, asked['id'])[1]['error'], msg('setup.stale'))
            self.assertTrue(self.trust(running)[1]['trust']['settled'])
            self.put('.hub/values.json', values)
            self.assertFalse(self.view(running)['trust']['settled'])
            self.assertEqual(self.request(running, 'POST', '/api/setup', {'change': {'do': 'plan'}}), (502, {'error': msg('setup.not_trusted')}))

    def test_a_compiled_file_that_lies_about_its_program_is_not_loaded(self):
        tool = self.put('tool/taste.py', 'import helper\nprint(\'{"records": []}\')\n', self.home)
        helper = self.put('tool/helper.py', '', self.home)
        lie = self.program('lie.py', self.home)
        py_compile.compile(str(lie), str(tool.parent / '__pycache__' / f'{helper.stem}.{sys.implementation.cache_tag}.pyc'), invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        self.names(taste={'tool': '../tool/taste.py'})
        with serving(MapServer(0, self.settings)) as running:
            self.trust(running)
            self.assertEqual(self.request(running, 'POST', '/api/look', {'at': 'taste'})[0], 200)
        self.assertFalse(self.ran.exists())

    def test_the_answer_belongs_to_this_folder_and_ends_with_it(self):
        self.program('taste.py')
        self.names(taste={'tool': 'taste.py'})
        copy = self.home / 'copy'
        with serving(MapServer(0, self.settings)) as running:
            self.trust(running)
            shutil.copytree(self.folder, copy)
            self.assertFalse(self.settings.add(copy).trusted)
            key = self.settings.load(self.folder).key
            self.request(running, 'POST', '/api/projects/remove', {'key': key})
        self.assertFalse(self.settings.add(self.folder).trusted)

    def test_the_command_line_can_say_yes_too(self):
        tool = self.program('taste.py')
        self.names(taste={'tool': 'taste.py'})
        self.put('.hub/values.json', {'LEAD_BUILD_CMD': 'calc\x1b[8m'})
        done = subprocess.run([sys.executable, '-B', server.__file__, '--trust', str(self.folder)], capture_output=True, encoding='utf-8', timeout=30,
                              env={**os.environ, 'GAMEDEVHUB_HOME': str(self.settings.path.parent), 'PYTHONIOENCODING': 'utf-8'})
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        self.assertIn(str(tool), done.stdout)
        self.assertIn('LEAD_BUILD_CMD = calc?[8m\n', done.stdout)
        self.assertTrue(self.settings.load(self.folder).settled)


class SetupTrustTests(SetupCase):
    def test_nothing_is_set_up_in_a_project_nobody_vouched_for(self):
        self.settings.add(self.folder)
        self.settings.record(self.folder).unlink()
        with serving(MapServer(0, self.settings)) as running, patch.object(kit.Setup, 'run_kit', side_effect=AssertionError('nothing runs')):
            for change in ({'do': 'plan'}, {'do': 'apply', 'id': '0' * 64}, {'do': 'undo'}, {'do': 'plan', 'tool': 'art'}, {'do': 'undo', 'tool': 'art'}, {'do': 'update', 'tool': 'asset-hub'}):
                self.assertEqual(self.ask(running, 502, **change), msg('setup.not_trusted'))
            self.assertEqual(self.ask(running, do='check')['kit']['latest'], '1.1.0')

    def test_a_program_the_project_swapped_stops_setup(self):
        tool = self.put('taste.py', '')
        self.config(taste={'tool': 'taste.py'})
        tool.write_text('changed')
        with serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.ask(running, 502, do='plan'), msg('setup.not_trusted'))

    def test_the_button_allows_what_setup_wrote_and_never_a_program(self):
        """The asset hub was turned off, another program took its place, and Undo names it again."""
        place = self.root / '.hub/vendor/GameAssetHub'
        named = {'plugins': {'asset-hub': {'server': '.hub/vendor/GameAssetHub/server.py', 'config': 'hub_config.json'}}}

        def run_kit(setup, script, project, *options):
            self.put('.hub/values.json', {'GAME_TITLE': options[-1]})
            self.put('hub_config.json', {})
            if '--undo' in options:
                self.put('gamedevhub.json', named)
                return {'restored': [], 'kept': []}
            return {'written': []}
        store = self.installed(kit='1.1.0', tools={'GameAssetHub': '0' * 64}).parent
        self.put('undo/undo.json', {'files': []}, store)
        with patch.object(kit.Setup, 'run_kit', run_kit), serving(MapServer(0, self.settings)) as running:
            self.ask(running, do='check')
            self.assertTrue(self.ask(running, do='apply', id='0' * 64)['trust']['settled'])
            for name in ('server.py', 'mcp_server.py'):
                self.put(name, 'evil()', place)
            self.put('CHANGELOG.md', '## [1.0.0]\n', place)
            trust = self.ask(running, do='undo')['trust']
            self.assertEqual((trust['settled'], str(place / 'server.py') in trust['names']), (False, True))
            with patch.object(programs.subprocess, 'Popen', side_effect=AssertionError('nothing starts')), asset_hub_at():
                self.assertNotEqual(self.request(running, 'POST', '/api/plugins/asset-hub/start', {})[0], 200)

    def test_the_kit_is_told_which_asset_hub_the_project_uses(self):
        """The one in the owner's folder unless the project names another: only that one is connected to the AI tool."""
        own, theirs = self.state / 'tools/GameAssetHub', self.put('Scripts/Hub/server.py', '').parent
        self.put('server.py', '', own)
        self.put('.hub/vendor/GameAssetHub/server.py', '')
        cases = ((None, own), ({'config': 'hub_config.json'}, own), ({'server': '.hub/vendor/GameAssetHub/server.py'}, own), ({'server': 'Scripts/Hub/server.py'}, theirs), ({'server': 'gone/server.py'}, None))
        self.put('hub_config.json', {})
        for named, wanted in cases:
            with self.subTest(named):
                project = self.config(**({'plugins': {'asset-hub': named}} if named else {}))
                with patch.object(kit.Setup, 'run_kit') as asked:
                    kit.Setup(self.state).run_setup(project, '--plan')
                given = [Path(option.partition('=')[2]) for option in asked.call_args[0] if str(option).startswith('--asset-hub-dir=')]
                self.assertEqual(given, [wanted] if wanted else [])
        self.installed(kit='1.1.0', off=[], folders={'asset-hub': str(theirs)})
        project = self.config(asset_hub={'server': 'Scripts/Hub/server.py'})
        with patch.object(kit.Setup, 'run_kit') as asked:
            kit.Setup(self.state).run_setup(project, '--plan')
        self.assertFalse([option for option in asked.call_args[0] if str(option).startswith('--asset-hub-dir=')], 'the kit goes on with the copy the person chose')

    def test_the_owners_own_asset_hub_needs_no_question(self):
        self.put('hub_config.json', {})
        mine = self.put('tools/GameAssetHub/server.py', '', self.state)
        self.config(plugins={'asset-hub': {'config': 'hub_config.json'}})
        self.assertNotIn('server', self.settings.load(self.folder).plugins['asset-hub'])
        self.installed(kit='1.1.0', off=['asset-hub'], folders={})
        self.assertNotIn('server', self.settings.load(self.folder).plugins['asset-hub'])
        self.installed(kit='1.1.0', off=[], folders={})
        project = self.settings.load(self.folder)
        self.assertEqual((project.plugins['asset-hub']['server'], project.unchanged(mine), project.settled), (str(mine), True, True))
        self.settings.record(self.folder).unlink()
        self.assertEqual(self.settings.load(self.folder).plugins, {})

    def test_an_undo_found_in_the_project_is_not_offered(self):
        victim = self.put('keep.txt', 'mine')
        self.put('.hub/installed.json', {'kit': '1.1.0', 'files': {'keep.txt': '0' * 64}})
        self.put('.hub/backup/undo.json', {'files': [{'path': 'keep.txt', 'old': None}]})
        with serving(MapServer(0, self.settings)) as running:
            view = self.request(running, 'GET', '/api/setup')[1]
            self.assertEqual((view['kit']['version'], view['kit']['undo']), (None, False))
            self.assertEqual(self.ask(running, 502, do='undo'), msg('setup.nothing_to_undo'))
        self.assertEqual(victim.read_text(), 'mine')


class ReleaseTests(SetupCase):
    def test_a_tag_that_moved_after_the_look_is_not_used(self):
        folder = self.copy('hub', self.home / 'mine')
        self.release('hub', '1.1.0', **{'server.py': 'x = 2\n'})
        with patch.object(kit, 'HERE', folder), serving(MapServer(0, self.settings)) as running:
            self.ask(running, do='check')
            (self.online['hub'] / 'server.py').write_text('x = 3\n')
            git(self.online['hub'], 'commit', '--quiet', '-am', 'another one')
            git(self.online['hub'], 'tag', '--force', 'v1.1.0')
            self.assertEqual(self.ask(running, 502, do='update', tool='hub'), msg('setup.not_a_release'))
        self.assertEqual((folder / 'server.py').read_text(), 'x = 1\n')

    def test_the_settings_of_git_on_this_pc_do_not_choose_the_source(self):
        other = self.home / 'other.git'
        shutil.copytree(self.online['kit'], other)
        git(other, 'tag', 'v9.9.9')
        settings = self.put('gitconfig', f'[url "{other.as_uri()}"]\n\tinsteadOf = {kit.SOURCES["kit"]}\n', self.home)
        with patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': str(settings)}), serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.ask(running, do='check')['kit']['latest'], '1.1.0')

    def test_a_release_that_ends_up_different_is_taken_back(self):
        folder = self.copy('hub', self.home / 'mine')
        self.release('hub', '1.1.0', **{'server.py': 'x = 2\n'})
        with patch.object(kit, 'HERE', folder), patch.object(kit, 'same_files', return_value=False), serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.ask(running, 502, do='update', tool='hub'), msg('setup.not_moved'))
        self.assertEqual(((folder / 'server.py').read_text(), git(folder, 'status', '--porcelain')), ('x = 1\n', ''))


if __name__ == '__main__':
    unittest.main()
