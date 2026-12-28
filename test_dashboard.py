from contextlib import contextmanager
from dataclasses import replace
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

sys.dont_write_bytecode = True
import hub_i18n
from hub_i18n import LOCALES, msg, say
import kit
import phone
import server
from project import ConfigError, Settings, load_project, project_key
from server import MapServer, resolve_doc
import plugins
import programs
from snapshot import build_window, checklist, read_code, read_units, snapshot


AFAR = {'Host': 'pc.example.ts.net', 'X-Forwarded-For': '100.64.1.2'}


@contextmanager
def serving(running):
    with running:
        worker = threading.Thread(target=running.serve_forever, args=(0.01,), daemon=True)
        worker.start()
        try:
            yield running
        finally:
            running.shutdown()
            worker.join()


def asset_hub():
    return plugins.PLUGINS['asset-hub']


def asset_hub_at(*ports):
    """Look for the asset hub at these ports alone, or at one where nothing is."""
    return patch.dict(plugins.PLUGINS, {'asset-hub': replace(asset_hub(), ports=ports or (1,))})


class ProjectCase(unittest.TestCase):
    page = '127.0.0.1:4174'

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.folder = self.home / 'game'
        self.folder.mkdir()
        self.settings = Settings(self.home / 'state')

    def put(self, name, text, base=None):
        path = (base or self.folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text if isinstance(text, str) else json.dumps(text), encoding='utf-8', newline='\n')
        return path

    def trusted(self, folder=None):
        """The project as it is once its owner has allowed everything it names now."""
        project = self.settings.load(folder or self.folder)
        self.settings.allow(project, project.names)
        return self.settings.load(project.folder)

    def config(self, **values):
        self.put('gamedevhub.json', values)
        return self.trusted()

    def read(self):
        return snapshot(load_project(self.folder))

    @contextmanager
    def hub(self, *names, ancestors=f'http://{page}', phone=None, notifications=None, queue=None, version='1.6.0'):
        """An asset hub that tells its project by these paths, the way GameAssetHub joins them, `phone` as its phone access,
        `notifications` as the devices it notifies and `queue` as its waiting reviews."""
        project = {'project': sha256('\0'.join(map(os.path.normcase, names)).encode()).hexdigest()} if names else {}
        answers = {'/api/config': {'title': 'GameAssetHub', 'markup_prefix': '', **project}, '/api/phone': phone, '/api/notifications': notifications,
                   '/api/review-queue': queue, '/api/update': version and {'version': version}}

        class Hub(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                answer = answers.get(self.path.partition('?')[0], '')
                body = json.dumps(answer).encode() if answer else b''
                self.send_response(404 if answer is None else 200)
                self.send_header('Content-Security-Policy', f"default-src 'self'; frame-ancestors {ancestors}")
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with serving(ThreadingHTTPServer(('127.0.0.1', 0), Hub)) as running, asset_hub_at(running.server_port):
            yield f'http://127.0.0.1:{running.server_port}'


class ConfigTests(ProjectCase):
    def test_a_project_without_a_config_file_is_detected(self):
        self.put('Game/Observatory.uproject', '{}')
        self.put('Game/Source/Sky/Hub.h', 'struct Hub {};\n')
        self.put('Game/Source/Weather/Forecast.cpp', '#include "Hub.h"\n')
        self.put('docs/gdd/Loop.md', '# Explore the observatory\n')
        self.put('docs/plan/P1_Scan.md', '# Scan a star\n\n## 확인표\n\n| 항목 | 결과 |\n|---|---|\n| P1-01 | 통과 |\n')
        self.put('.claude/agents/ue-qa.md', '---\nname: ue-qa\ntools: Read, Grep\n---\nRecord test evidence.\n')
        data = self.read()
        self.assertEqual((data['project'], data['engine'], data['tools']), ('Observatory', 'unreal', []))
        self.assertEqual(data['agents']['nodes'][1]['id'], 'ue-qa')
        self.assertEqual(data['design_plan']['design'][0]['path'], 'docs/gdd/Loop.md')
        self.assertEqual(data['design_plan']['plans'][0]['path'], 'docs/plan/P1_Scan.md')
        self.assertEqual((data['code_arch']['hubs'][0]['path'], data['code_arch']['hubs'][0]['count']), ('Game/Source/Sky/Hub.h', 1))
        self.assertEqual(data['code_arch']['edges'], [{'source': 'Weather', 'target': 'Sky', 'count': 1}])

    def test_the_config_file_decides_every_location(self):
        self.put('notes/ideas/Loop.md', '# Loop\n')
        self.put('notes/todo/P1_Scan.md', '# Scan\n')
        self.put('notes/board.md', '## 사람 확인\n\n- [ ] 노을 색 보기\n')
        self.put('team/artist.md', '---\nname: artist\n---\nPaint.\n')
        self.put('team/LEAD.md', 'Lead the team.\n')
        self.put('work/open/Sky/unit.json', {'id': 'Sky', 'owns': ['Sky/A.h']})
        self.put('work/reviews/Sky-r1.json', {'verdict': 'PASS'})
        project = self.config(name='밤하늘', engine='unreal', design='notes/ideas', plans='notes/todo', docs='notes', status='notes/board.md',
                              agents='team', lead='team/LEAD.md', units='work/open', reviews='work/reviews',
                              tools=[{'name': '번역표', 'url': 'http://127.0.0.1:5000/table'}])
        data = snapshot(project)
        self.assertEqual((data['project'], data['engine']), ('밤하늘', 'unreal'))
        self.assertEqual(data['tools'], [{'id': 'tool-0', 'name': '번역표', 'program': 'tool-0'}])
        self.assertEqual([doc['path'] for doc in data['design_plan']['design'] + data['design_plan']['plans']],
                         ['notes/ideas/Loop.md', 'notes/todo/P1_Scan.md'])
        self.assertEqual(data['design_plan']['status']['human']['count'], 1)
        self.assertEqual([agent['id'] for agent in data['agents']['nodes']], ['lead', 'artist'])
        self.assertIn('Lead the team.', data['agents']['nodes'][0]['prompt'])
        self.assertEqual(data['live_units']['units'][0]['lane'], 'pass')

    def test_root_may_lie_outside_the_folder_that_holds_the_file(self):
        self.put('Demo.uproject', '{}')
        self.put('settings/gamedevhub.json', {'root': '..'})
        project = self.trusted(self.folder / 'settings')
        self.assertEqual((project.root, project.name), (self.folder, 'Demo'))

    def test_mistakes_in_the_file_are_named(self):
        for values, word in (({'desing': 'DOCS'}, 'desing'), ({'plans': '../other'}, 'plans'), ({'plans': (self.folder.parent / 'other').as_posix()}, 'plans'),
                             ({'code': 'Source'}, 'code'), ({'engine': 'cry'}, 'engine'), ({'engine_dir': 'nowhere'}, 'engine_dir'),
                             ({'tools': [{'name': 'x', 'url': 'https://example.com'}]}, 'tools'),
                             ({'plugins': {'asset-hub': {'url': 'http://192.168.0.2:8765'}}}, 'asset-hub'), ({'plugins': {'asset-hub': {'exe': 'x'}}}, 'asset-hub'),
                             ({'plugins': {'sound-hub': {}}}, 'asset-hub'), ({'plugins': ['asset-hub']}, 'asset-hub')):
            with self.subTest(values=values), self.assertRaisesRegex(ConfigError, word):
                self.config(**values)
        self.put('gamedevhub.json', '{"name": ')
        with self.assertRaisesRegex(ConfigError, 'JSON'):
            load_project(self.folder)

    def test_the_old_name_of_the_asset_hub_is_answered_with_the_line_to_write(self):
        self.put('hub_config.json', {})
        old = {'server': 'hub/server.py'}
        for given, new in (({'asset_hub': old}, {'asset-hub': old}), ({'asset_hub': False}, {'asset-hub': False}), ({'asset_hub': {'url': 5}, 'plugins': {'asset-hub': old}}, {'asset-hub': old})):
            with self.subTest(given):
                project = self.config(name='Observatory', **given)
                self.assertEqual((project.name, [*project.plugins], project.settled), ('Observatory', [*given.get('plugins', {})], True))
                said = snapshot(project)['moved']['params']
                self.assertEqual((json.loads('{%s}' % said['old']), json.loads('{%s}' % said['new'])), ({'asset_hub': given['asset_hub']}, {'plugins': new}))
                moved = self.config(name='Observatory', plugins=new)
                self.assertEqual((moved.moved, [*moved.plugins]), (None, ['asset-hub'] if new['asset-hub'] else []))

    def test_the_project_list_keeps_one_entry_per_folder(self):
        settings = Settings(self.home / 'state')
        first = settings.add(self.folder)
        settings.add(self.folder / '.')
        second = self.home / 'second'
        second.mkdir()
        settings.add(second)
        settings.write(phone_access=True)
        self.assertEqual(settings.read(), {'projects': [self.folder.as_posix(), second.as_posix()], 'phone_access': True, 'phone_port': None,
                                           'auto_update': True, 'update_checked': 0, 'update_latest': None})
        settings.remove(first.key)
        self.assertEqual((settings.folder(), settings.folder(first.key)), (second.as_posix(), None))
        with self.assertRaises(ConfigError):
            settings.add(self.home / 'missing')


class SnapshotTests(ProjectCase):
    def test_single_game_module_is_mapped_by_its_folders(self):
        self.put('Observatory.uproject', '{}')
        self.put('Source/Observatory.Target.cs', 'class ObservatoryTarget {}\n')
        self.put('Source/Observatory/Observatory.cpp', '#include "Sky/Hub.h"\n')
        self.put('Source/Observatory/Sky/Hub.h', 'struct Hub {};\n')
        self.put('Source/Observatory/Sky/Common.h', 'struct Sky {};\n')
        self.put('Source/Observatory/Weather/Common.h', 'struct Weather {};\n')
        self.put('Source/Observatory/Weather/Forecast.cpp', '#include "Sky/Common.h"\n#include "Sky/Hub.h"\n')
        code = self.read()['code_arch']
        self.assertEqual({module['id']: module['path'] for module in code['modules']},
                         {'root': 'Source/Observatory', 'Sky': 'Source/Observatory/Sky', 'Weather': 'Source/Observatory/Weather'})
        self.assertEqual(code['edges'], [{'source': 'Weather', 'target': 'Sky', 'count': 2}, {'source': 'root', 'target': 'Sky', 'count': 1}])
        self.assertEqual((code['hubs'][0]['name'], code['hubs'][0]['path']), ('Sky/Hub.h', 'Source/Observatory/Sky/Hub.h'))

    def test_several_code_folders_share_one_map(self):
        self.put('Source/Game/Play.cpp', '#include "Grid/Cell.h"\n')
        self.put('Source/Menu/Menu.h', 'struct Menu {};\n')
        self.put('Plugins/Tiles/Source/Grid/Cell.h', 'struct Cell {};\n')
        self.put('Plugins/Tiles/Source/Tests/CellTest.cpp', '#include "Grid/Cell.h"\n')
        code = read_code(self.config(code=['Source', 'Plugins/Tiles/Source']))
        self.assertEqual({module['id'] for module in code['modules']}, {'Source/Game', 'Source/Menu', 'Tiles/Grid', 'Tiles/Tests'})
        self.assertIn({'source': 'Source/Game', 'target': 'Tiles/Grid', 'count': 1}, code['edges'])
        self.assertEqual((code['hubs'][0]['count'], code['hubs_without_tests'][0]['count']), (2, 1))

    def test_godot_code_and_build_output_exclusion(self):
        self.put('project.godot', '[application]\nconfig/name="Night Observatory"\n')
        self.put('Orbit.gd', 'extends Node\n')
        self.put('.godot/imported/Generated.gd', 'ignored\n')
        data = self.read()
        self.assertEqual(data['project'], 'Night Observatory')
        self.assertEqual(data['code_arch']['totals']['loc'], 1)
        project = load_project(self.folder)
        self.assertEqual(resolve_doc(project, 'Orbit.gd'), self.folder / 'Orbit.gd')
        with self.assertRaises(PermissionError):
            resolve_doc(project, '.godot/imported/Generated.gd')

    def test_compiler_fan_in_counts_each_unit_once_and_survives_a_locked_record(self):
        self.put('Game/Demo.uproject', '{}')
        hub = self.put('Game/Source/Demo/Core/Hub.h', '#pragma once\n')
        self.put('Game/Source/Demo/Core/Shared.h', '#include "Hub.h"\n')
        one = self.put('Game/Source/Demo/Core/One.cpp', '#include "Core/Shared.h"\n')
        two = self.put('Game/Source/Demo/Tests/Two.cpp', '#include "Core/Shared.h"\n')
        project = load_project(self.folder)
        inferred = read_code(project)
        self.assertEqual(inferred['fan_in_source'], 'includes')
        self.assertEqual({entry['name']: entry['count'] for entry in inferred['hubs']}, {'Core/Hub.h': 2, 'Core/Shared.h': 2})
        build = 'Game/Intermediate/Build/Win64/Editor/Development/Demo'
        # The last record was written before the project folder moved.
        moved = 'D:\\Old\\Game\\Source\\Demo\\'
        for index, (source, header) in enumerate(((one, hub), (one, hub), (two, hub), (moved + 'Core\\One.cpp', moved + 'Core\\Hub.h'))):
            self.put(f'{build}/{index}.dep.json', {'Data': {'Source': str(source), 'Includes': [str(header), str(header), 'C:/Engine/Core.h']}})
        locked = self.folder / build / '1.dep.json'
        original = Path.read_bytes

        def being_written(path):
            if path == locked:
                raise PermissionError(path)
            return original(path)

        with patch.object(Path, 'read_bytes', being_written):
            measured = read_code(project)
        self.assertEqual((measured['fan_in_source'], measured['translation_units']), ('compiler', 2))
        self.assertEqual([(entry['name'], entry['count']) for entry in measured['hubs']], [('Core/Hub.h', 2)])
        self.assertEqual(measured['hubs_without_tests'][0]['count'], 1)
        # A changed record replaces what was remembered about it.
        self.put(f'{build}/2.dep.json', {'Data': {'Source': str(two), 'Includes': []}})
        self.assertEqual(read_code(project)['hubs'][0]['count'], 1)

    def test_agent_roles_resolve_to_configured_models(self):
        self.put('.omp/config.yml', 'modelRoles:\n  default: maker/lead:high\n  review: maker/judge\n')
        self.put('.omp/AGENTS.md', 'Lead the project.\n')
        for name, model in (('ue-worker', '@default'), ('ue-reviewer', '@review'), ('heavy-worker', 'maker/heavy')):
            self.put(f'.omp/agents/{name}.md', f'---\nname: {name}\nmodel: "{model}"\ntools: read, edit\n---\nWork.\n')
        agents = self.read()['agents']
        nodes = {node['id']: node for node in agents['nodes']}
        self.assertEqual({name: node['resolved_model'] for name, node in nodes.items()},
                         {'lead': 'maker/lead:high', 'ue-worker': 'maker/lead:high', 'ue-reviewer': 'maker/judge', 'heavy-worker': 'maker/heavy'})
        self.assertEqual(set(nodes['lead']['spawns']), nodes.keys() - {'lead'})
        self.assertEqual({step['agent'] for step in agents['pipeline']}, {'lead', 'ue-worker', 'ue-reviewer'})

    def test_mcp_servers_granted_as_claude_tools_are_listed_as_mcp(self):
        self.put('.claude/agents/ue-qa.md', '---\nname: ue-qa\ntools: Read, mcp__unreal-mcp__*, mcp__unreal-mcp__play\n---\nCheck.\n')
        role = next(agent for agent in self.read()['agents']['nodes'] if agent['id'] == 'ue-qa')
        self.assertEqual((role['tools'], role['mcp']), (['Read'], ['unreal-mcp']))

    def test_checklist_counts_only_real_result_cells(self):
        body = '''| 항목 | 확인 방식 | 결과 | 근거 |
| --- | --- | --- | --- |
| A01 | 자동 | **통과** | 실패 원인은 이전 기록 |
| A02 | 자동 | 실패 | 다시 확인 |
| A03 | 자동 | | 통과는 다른 행 |
| A05 | 자동 | 미확인 (두 창) | |

```md
| 항목 | 확인 | 결과 | 증거 |
| a | 자동 | 통과 | |
```

| ID | Result |
| --- | --- |
| OBS-01 | PASS |
| OBS-02 | HUMAN REVIEW |
'''
        self.assertEqual(checklist(body), {'pass': 2, 'fail': 1, 'unverified': 1, 'human': 1, 'blank': 1, 'other': 0})

    def test_closed_and_shelved_plans_are_not_todays_failures(self):
        rows = '\n## 확인표\n\n| 항목 | 결과 |\n|---|---|\n| 1 | 실패 |\n| 2 | 통과 |\n'
        for name, status in (('P1_Now', '승인. 구현 중'), ('P2_Done', '완료'), ('P3_Shelved', '보류')):
            self.put(f'DOCS/plan/{name}.md', f'# {name}\n\n상태: {status}\n{rows}')
        board = self.read()['design_plan']
        self.assertEqual({plan['id']: plan['past'] for plan in board['plans']}, {'P1': False, 'P2': True, 'P3': True})
        self.assertEqual((board['checks']['fail'], board['checks']['pass'], board['past_failures']), (1, 1, 2))

    def test_documents_in_english_are_read_the_same_way(self):
        rows = '\n## Checklist\n\n| Item | How to check | Result |\n|---|---|---|\n| 1 | Test | Failed |\n| 2 | Test | Passed (build 12) |\n| 3 | Play | Human check |\n| 4 | Test | Not verified |\n'
        plans = {'P1_Now': ('In progress', 'active'), 'P2_Done': ('Done', 'closed'), 'P3_Wait': ('On hold', 'shelved'), 'P4_Yes': ('Approved', 'approved'),
                 'P5_Ask': ('Draft, not approved', 'planning'), 'P6_Left': ('Not done yet', 'planning'), 'P7_Bare': ('', 'none')}
        for name, (status, _) in plans.items():
            self.put(f'docs/plan/{name}.md', f'# {name}\n\n' + (f'Status: {status}\n' if status else '') + rows)
        designs = {'Loop': ('Confirmed', 'confirmed'), 'Sky': ('Draft, to be confirmed after the first test', 'draft'), 'Dome': ('Undecided', 'undecided')}
        for name, (status, _) in designs.items():
            self.put(f'docs/design/{name}.md', f'# {name}\n\nStatus: {status}\n')
        self.put('docs/design/Shop.md', '# Shop\n\n## Open questions\n\n- Does the shop open at night?\n- Is rain free? Answered: yes\n- Prices are TBD\n- None\n')
        self.put('docs/STATUS.md', '# Status\n\n## Questions\n\n- [ ] Name the star?\n\n## Human check\n\n- [ ] Focus feel\n- [x] Sky color\n\n## In progress\n\n- [ ] Build 13\n')
        self.put('docs/ROADMAP.md', '# Roadmap\n\n## Milestones\n\n| ID | Name | Done when |\n|---|---|---|\n| M1 | First light → note M1 | One star is found |\n\n'
                 '**Note M1** (sound): Strings only.\n\n## Release schedule\n\n| Period | Work | Alongside |\n|---|---|---|\n| May | Journal | Sound |\n')
        board = self.read()['design_plan']
        self.assertEqual({plan['title']: plan['category'] for plan in board['plans']}, {name: phase for name, (_, phase) in plans.items()})
        self.assertEqual(board['plans'][0]['checks'], {'pass': 1, 'fail': 1, 'unverified': 1, 'human': 1, 'blank': 0, 'other': 0})
        found = {doc['title']: doc for doc in board['design']}
        self.assertEqual({name: found[name]['category'] for name in designs}, {name: state for name, (_, state) in designs.items()})
        self.assertEqual(found['Shop']['questions'], ['Does the shop open at night?', 'Prices are TBD'])
        self.assertEqual({key: value['count'] for key, value in board['status'].items()}, {'questions': 1, 'human': 1, 'in_progress': 1})
        self.assertEqual(([item['id'] for item in board['milestones']], [item['period'] for item in board['schedule']]), (['M1'], ['May']))
        self.assertEqual(board['milestones'][0]['details'][0]['text'], 'Strings only.')

    def test_design_and_plan_links_point_both_ways(self):
        self.put('DOCS/design/10_Loop.md', '# Loop\n\nSee `P1_Scan.md`.\n')
        self.put('DOCS/plan/P1_Scan.md', '# Scan\n')
        board = self.read()['design_plan']
        self.assertEqual((board['design'][0]['links'], board['plans'][0]['links']), (['DOCS/plan/P1_Scan.md'], ['DOCS/design/10_Loop.md']))

    def test_unit_records_choose_the_deciding_review_and_keep_landed_units(self):
        self.put('Game/Demo.uproject', '{}')
        self.put('Game/Saved/Units/UnitA/unit.json', {'id': 'UnitA', 'state': 'open', 'owns': ['Demo/Core/A.h'], 'claims': ['DOCS/test.md']})
        self.put('Game/Saved/Units/UnitA/check.json', {'one': {'path': 'Demo/Core/A.h', 'result': 'clean'}})
        self.put('Game/Saved/Units/UnitB/meta.json', {'id': 'UnitB', 'state': 'landed', 'owned': []})
        for suffix, verdict in (('r2', 'FAIL'), ('r10', 'PASS'), ('esc-r1', 'FAIL')):
            self.put(f'Game/Saved/QA/reviews/UnitA-{suffix}.json', {'verdict': verdict})
        board = read_units(load_project(self.folder))
        self.assertEqual((board['build_window'], board['open_count']), ('closed', 1))
        unit, landed = board['units']
        self.assertEqual((unit['lane'], unit['review']['round'], unit['review']['escalation']), ('fail', 1, True))
        self.assertEqual((unit['check_counts'], unit['owned']), ({'clean': 1}, ['Game/Source/Demo/Core/A.h']))
        self.assertEqual(landed['lane'], 'landed')

    @unittest.skipUnless(sys.platform == 'win32', 'Windows build window sharing contract')
    def test_build_window_distinguishes_a_stale_file_from_an_active_writer(self):
        import ctypes
        from ctypes import wintypes
        path = self.put('build.lock', 'left by build')
        self.assertEqual(build_window(path), 'closed')
        api = ctypes.WinDLL('kernel32', use_last_error=True)
        api.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                   wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
        api.CreateFileW.restype = wintypes.HANDLE
        api.CloseHandle.argtypes = (wintypes.HANDLE,)
        handle = api.CreateFileW(str(path), 0xC0000000, 1, None, 3, 0x80, None)
        self.assertNotEqual(handle, wintypes.HANDLE(-1).value)
        try:
            self.assertEqual(build_window(path), 'open')
        finally:
            api.CloseHandle(handle)
        self.assertEqual(path.read_text(encoding='utf-8'), 'left by build')


class ServerCase(ProjectCase):
    def request(self, running, method, path, body=None, **headers):
        connection = http.client.HTTPConnection('127.0.0.1', running.server_port, timeout=60)
        try:
            if body is not None:
                headers['Content-Type'] = 'application/json'
            connection.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
            response = connection.getresponse()
            content = response.read()
            return response.status, json.loads(content) if 'json' in response.getheader('Content-Type') else content
        finally:
            connection.close()


class ServerTests(ServerCase):
    def test_projects_are_added_switched_and_removed(self):
        self.put('DOCS/design/Loop.md', '# First\n')
        second = self.home / 'second'
        self.put('gamedevhub.json', {'name': '두 번째'}, second)
        with serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.request(running, 'GET', '/api/snapshot')[0], 404)
            keys = [self.request(running, 'POST', '/api/projects/add', {'path': f'"{folder}"'})[1]['key'] for folder in (self.folder, second)]
            names = [self.request(running, 'GET', f'/api/snapshot?project={key}')[1]['project'] for key in keys]
            self.assertEqual(names, ['game', '두 번째'])
            self.put('gamedevhub.json', {'plan': 'x'}, second)
            status, answer = self.request(running, 'POST', f'/api/refresh?project={keys[1]}')
            self.assertEqual(status, 422)
            self.assertEqual(answer['error'], msg('config_unknown_keys', file='gamedevhub.json', keys='plan'))
            listed = self.request(running, 'GET', '/api/projects')[1]['projects']
            self.assertEqual([('error' in item) for item in listed], [False, True])
            left = self.request(running, 'POST', '/api/projects/remove', {'key': keys[1]})[1]['projects']
            self.assertEqual([item['key'] for item in left], keys[:1])
            self.assertEqual(self.request(running, 'POST', '/api/projects/add', {'path': 'relative/folder'})[0], 422)

    def test_preview_and_open_file_reject_paths_outside_the_project_documents(self):
        self.put('DOCS/STATUS.md', '# 상태\n')
        self.put('.env', 'secret')
        self.put('.omp/config.yml', 'x: 1\n')
        self.settings.add(self.folder)
        with serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.request(running, 'GET', '/api/doc?path=DOCS/STATUS.md')[1], {'path': 'DOCS/STATUS.md', 'text': '# 상태\n', 'format': 'markdown', 'pictures': {}, 'facts': []})
            for path in ('../README.md', 'DOCS/../.omp/config.yml', r'DOCS\..\README.md', '/DOCS/STATUS.md', 'C:/Windows/WindowsUpdate.log',
                         'DOCS/STATUS.md:extra', 'DOCS/STATUS.md.', '.omp/config.yml', '.env'):
                with self.subTest(path=path):
                    self.assertEqual(self.request(running, 'GET', '/api/doc?' + urlencode({'path': path}))[0], 403)
                    self.assertEqual(self.request(running, 'POST', '/api/open-file', {'path': path})[0], 403)

    def test_only_a_name_of_this_pc_is_answered(self):
        self.settings.write(phone_access=True)
        with serving(MapServer(0, self.settings)) as running:
            self.assertEqual(running.server_address[0], '127.0.0.1')
            for host in ('127.0.0.1:4174', 'localhost:4174', '127.0.0.1:54321'):
                self.assertEqual(self.request(running, 'GET', '/api/projects', Host=host)[0], 200, host)
            for host in ('', 'evil.example:4174', 'pc.tail1234.ts.net', '100.101.102.103:4174', '192.168.0.9:4174', '127.0.0.1.evil.example'):
                self.assertEqual(self.request(running, 'GET', '/api/projects', Host=host)[0], 403, host)

    def test_a_caller_that_stops_halfway_does_not_hold_the_server(self):
        with patch.object(server, 'PATIENCE', 0.6), serving(MapServer(0, self.settings)) as running:
            address = '127.0.0.1', running.server_port
            for sent in (b'', b'GET /api/health HTTP/1.1\r\n', b'POST /api/projects/add HTTP/1.1\r\nHost: localhost\r\nContent-Type: application/json\r\nContent-Length: 90\r\n\r\n{'):
                with socket.create_connection(address, timeout=5) as line:
                    line.sendall(sent)
                    self.assertEqual(line.recv(1), b'', sent)
            # A word now and then does not start the time again.
            with socket.create_connection(address, timeout=5) as line:
                until = time.monotonic() + 4
                with self.assertRaises(ConnectionError):
                    while time.monotonic() < until:
                        line.sendall(b'X')
                        time.sleep(0.1)

    def test_a_refusal_does_not_wait_for_the_words_it_refuses(self):
        with serving(MapServer(0, self.settings)) as running, socket.create_connection(('127.0.0.1', running.server_port), timeout=5) as line:
            line.sendall(b'POST /api/projects/add HTTP/1.1\r\nHost: evil.example\r\nContent-Length: 9000\r\n\r\n')
            self.assertIn(b' 403 ', line.recv(65536))

    def test_too_many_open_connections_are_turned_away(self):
        with patch.object(server, 'MAX_REQUESTS', 1), serving(MapServer(0, self.settings)) as running:
            address = '127.0.0.1', running.server_port
            with socket.create_connection(address) as held:
                held.sendall(b'GET /api/health HTTP/1.1\r\n')
                with socket.create_connection(address, timeout=5) as extra:
                    self.assertEqual(extra.recv(1), b'')
            self.assertTrue(running.room.acquire(timeout=5))
            running.room.release()
            self.assertEqual(self.request(running, 'GET', '/api/health')[0], 200)

    def test_a_slow_project_holds_up_nobody_else(self):
        self.settings.add(self.folder)
        slow = self.home / 'slow'
        self.put('gamedevhub.json', {'name': 'Slow'}, slow)
        key = self.settings.add(slow).key
        started, finish, scans = threading.Event(), threading.Event(), []

        def scan(project):
            scans.append(project.name)
            if project.name == 'Slow':
                started.set()
                finish.wait(20)
            return {'generated_at': 1, 'name': project.name}

        with patch.object(server, 'snapshot', scan), serving(MapServer(0, self.settings)) as running:
            answers = []
            readers = [threading.Thread(target=lambda: answers.append(self.request(running, 'GET', f'/api/snapshot?project={key}')[1]['name'])) for _ in range(3)]
            for reader in readers:
                reader.start()
            self.assertTrue(started.wait(5))
            try:
                self.assertEqual(self.request(running, 'GET', '/api/snapshot')[1]['name'], 'game')
            finally:
                finish.set()
            for reader in readers:
                reader.join(5)
            self.assertEqual((answers, scans.count('Slow')), (['Slow'] * 3, 1))
            self.request(running, 'POST', f'/api/refresh?project={key}')
            self.assertEqual(scans.count('Slow'), 2)

    def test_other_web_pages_cannot_read_or_change_anything(self):
        self.settings.add(self.folder)
        with serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.request(running, 'GET', '/api/snapshot', Host='unknown.invalid')[0], 403)
            self.assertEqual(self.request(running, 'POST', '/api/refresh', Origin='http://unknown.invalid')[0], 403)
            cross = {'Sec-Fetch-Site': 'cross-site', 'Sec-Fetch-Mode': 'navigate', 'Sec-Fetch-Dest': 'document'}
            self.assertEqual(self.request(running, 'GET', '/devhub/', **cross)[0], 200)
            self.assertEqual(self.request(running, 'GET', '/api/snapshot', **cross)[0], 403)
            self.assertEqual(self.request(running, 'GET', '/', **{**cross, 'Sec-Fetch-Dest': 'iframe'})[0], 403)

    def test_a_second_server_cannot_share_the_dashboard_port(self):
        with MapServer(0, self.settings) as first, self.assertRaises(OSError):
            MapServer(first.server_port, self.settings)

    def test_opening_twice_reuses_the_server_and_an_older_copy_is_replaced(self):
        with serving(MapServer(0, self.settings)) as running, patch.object(programs.subprocess, 'Popen') as launch:
            address = f'http://127.0.0.1:{running.server_port}'
            self.assertEqual(server.ensure_server(running.server_port), address)
            launch.assert_not_called()
            started = []
            port = running.server_port
            old = server.BUILD

            def start(argv, **options):
                self.assertEqual(argv[2:], ['--no-open', '--port', str(port)])
                fresh = MapServer(port, self.settings)
                started.append(fresh)
                threading.Thread(target=fresh.serve_forever, args=(0.01,), daemon=True).start()

            launch.side_effect = start
            health = server.MapHandler.do_GET

            def answer(handler):
                # Until it is told to quit, the running server is the older copy.
                with patch.object(server, 'BUILD', old if started else 'older'):
                    health(handler)

            with patch.object(server.MapHandler, 'do_GET', answer), patch.object(running, 'shutdown', wraps=lambda: (type(running).shutdown(running), running.server_close())):
                self.assertEqual(server.ensure_server(port), address)
            for fresh in started:
                fresh.shutdown()
                fresh.server_close()
            self.assertEqual(len(started), 1)


TASTE_TOOL = '''"""A taste tool with one record. It keeps its log beside its own folder and lists the commands it was given."""
import json, sys
from pathlib import Path
here = Path(__file__).parent.parent
calls = here / 'calls.jsonl'
if sys.argv[1:] == ['view']:
    log = calls.read_text('utf-8').splitlines() if calls.exists() else []
    media = [dict(kind='image', option=None, path=str(here / name), missing=False) for name in ('sky.png', 'secret.txt', 'gone.png')]
    print(json.dumps(dict(paused='["pause"]' in log, paused_at=None, domains=['빛'], records=[dict(id='chat:1', media=media)], rules=[]), ensure_ascii=False))
elif 'chat:9' in sys.argv:
    sys.exit('오류: 원본에 없는 기록입니다')
else:
    with calls.open('a', encoding='utf-8') as stream:
        print(json.dumps(sys.argv[1:], ensure_ascii=False), file=stream)
'''


class TasteTests(ServerCase):
    def setUp(self):
        super().setUp()
        self.vault = self.home / 'vault'
        self.tool = self.put('tool/taste.py', TASTE_TOOL, self.vault)
        self.put('sky.png', 'picture', self.vault)
        self.put('secret.txt', 'secret', self.vault)
        self.project = self.config(taste={'tool': '../vault/tool/taste.py'})
        self.settings.add(self.folder)

    def calls(self):
        path = self.vault / 'calls.jsonl'
        return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []

    def test_only_a_project_that_names_its_tool_has_the_page(self):
        self.assertTrue(snapshot(self.project)['taste'])
        self.assertFalse(snapshot(self.config())['taste'])
        with serving(MapServer(0, self.settings)) as running:
            self.assertEqual(self.request(running, 'GET', '/api/taste')[0], 404)
        for value in ({'tool': ''}, 'taste.py', {'tool': 'taste.py', 'log': 'x'}):
            with self.assertRaises(ConfigError):
                self.config(taste=value)

    def test_every_change_goes_through_the_tool(self):
        with serving(MapServer(0, self.settings)) as running:
            changes = [({'paused': True}, ['pause']), ({'paused': False}, ['resume']), ({'rule': 'a1', 'state': 'confirmed'}, ['rule', 'a1', 'confirmed']),
                       ({'record': 'chat:1', 'state': 'wrong'}, ['edit', 'chat:1', '--state=wrong']),
                       ({'record': 'chat:1', 'reading': '--밤에만\n둘째 줄', 'domains': ['빛']}, ['edit', 'chat:1', '--reading=--밤에만\n둘째 줄', '--domains', '빛']),
                       ({'record': 'chat:1', 'reading': '', 'domains': None}, ['edit', 'chat:1', '--reading='])]
            for change, _ in changes:
                status, view = self.request(running, 'POST', '/api/taste', {'change': change})
                self.assertEqual((status, view['records'][0]['id']), (200, 'chat:1'))
            self.assertEqual(self.calls(), [call for _, call in changes])
            self.assertEqual(self.request(running, 'POST', '/api/taste', {'change': {'record': 'chat:9', 'state': 'wrong'}}),
                             (502, {'error': '원본에 없는 기록입니다'}))

    def test_nothing_else_reaches_the_tool(self):
        with serving(MapServer(0, self.settings)) as running:
            for change in ({}, None, 'pause', {'paused': 'yes'}, {'record': '--help', 'state': 'wrong'}, {'record': 'chat:1', 'state': 'wrong', 'note': '새 말'},
                           {'record': 'chat:1', 'note': '새 말'}, {'record': 'chat:1', 'reading': '', 'domains': ['--state=wrong']}):
                self.assertEqual(self.request(running, 'POST', '/api/taste', {'change': change})[0], 400, change)
            for headers in ({'Origin': 'http://127.0.0.1:8765'}, {'Sec-Fetch-Site': 'cross-site'}):
                self.assertEqual(self.request(running, 'POST', '/api/taste', {'change': {'paused': True}}, **headers)[0], 403)
                self.assertEqual(self.request(running, 'GET', '/api/taste', **headers)[0], 403)
            self.settings.write(phone_access=True)
            running.look_for_others()
            with patch.object(phone, 'addresses', return_value={'https://pc.example.ts.net': 443}):
                running.door.ask()
                self.assertEqual(self.request(running, 'GET', '/api/taste', **AFAR)[1]['records'][0]['id'], 'chat:1')
                self.assertEqual(self.request(running, 'POST', '/api/taste', {'change': {'paused': True}}, **AFAR)[0], 403)
        self.assertEqual(self.calls(), [])

    def test_only_pictures_of_a_record_are_served(self):
        with serving(MapServer(0, self.settings)) as running:
            picture, secret, gone = self.request(running, 'POST', '/api/look', {'at': 'taste'})[1]['records'][0]['media']
            self.assertNotIn('file', secret)
            self.assertNotIn('file', gone)
            address = '/api/taste/media?' + urlencode({'file': picture['file']})
            self.assertEqual(self.request(running, 'GET', address), (200, b'picture'))
            for name in ('', str(self.vault / 'sky.png'), '../vault/sky.png'):
                self.assertEqual(self.request(running, 'GET', '/api/taste/media?' + urlencode({'file': name}))[0], 404)
            self.settings.write(phone_access=True)
            with patch.object(phone, 'addresses', return_value={'https://pc.example.ts.net': 443}):
                running.door.ask()
                self.assertEqual(self.request(running, 'GET', address, **AFAR), (200, b'picture'))


class ToolTests(ProjectCase):
    def test_only_the_hub_of_this_project_is_shown_and_only_when_it_allows_it(self):
        config = self.put('hub_config.json', {})
        project = self.trusted()
        self.assertEqual([(tool['id'], tool['name'], tool['program'], tool.get('of'), tool.get('own'), tool.get('plugin')) for tool in snapshot(project)['tools']],
                         [('questions', msg('inbox_questions'), 'asset-hub', 'questions', True, None), ('asset-hub', asset_hub().name, 'asset-hub', None, None, True)])
        with self.hub(config) as url:
            self.assertEqual(asset_hub().state(project, self.page)['running'], {'url': url + '/assethub/', 'page': url + '/assethub/', 'embeddable': True})
        with self.hub(config, ancestors="'none'"):
            self.assertFalse(asset_hub().state(project, self.page)['running']['embeddable'])
        # Another project's hub, and an older one that does not say whose it is, are never guessed from a title.
        for other, with_program in (([self.home / 'other/hub_config.json'], False), ([], True)):
            with self.hub(*other) as url:
                self.assertIsNone(asset_hub().running(project))
                # A written address is the person's own choice of hub. With a program to start, it only says where that one runs.
                self.assertEqual(asset_hub().running(self.config(plugins={'asset-hub': {'url': url}})), url)
                found = asset_hub().running(self.config(plugins={'asset-hub': {'url': url, 'server': 'hub/server.py'}}))
                self.assertEqual(found, url if with_program else None)

    def test_the_dashboard_says_whether_the_hub_notifies_and_where_that_is_set(self):
        config = self.put('hub_config.json', {})
        project, door = self.trusted(), phone.Door(4174)
        door.known = {'https://pc.example.ts.net': 443}, 0
        phone_on = {'state': 'on', 'address': 'https://pc.example.ts.net', 'approved': 'https://pc.example.ts.net'}
        # A device whose address was turned off is not told, so it does not count. Without a key none is. A hub without notifications answers 404.
        devices = [{'paused': False}, {'paused': True}, {'paused': False}]
        ready = {'available': True, 'key': 'public', 'devices': devices}
        for state, count in ((ready, 2), ({**ready, 'devices': []}, 0), ({**ready, 'key': None}, 0), ({**ready, 'available': False, 'key': None}, 0), (None, None)):
            with self.subTest(state), self.hub(config, phone=phone_on, notifications=state) as url:
                for state, place in ((asset_hub().state(project, self.page), url), (asset_hub().from_afar(project, door), 'https://pc.example.ts.net')):
                    self.assertEqual(state['notifications'], None if count is None else {'devices': count, 'address': place + '/assethub/#notifications'})
        with self.hub(config, phone={'state': 'ready'}, notifications=ready) as url:
            self.assertIsNone(asset_hub().from_afar(project, door)['notifications'])
        self.assertIsNone(asset_hub().state(project, self.page)['notifications'])

    def test_a_hub_without_a_settings_file_is_known_by_its_folder(self):
        project = self.config(plugins={'asset-hub': {'server': 'hub/server.py'}})
        with self.hub(self.folder) as url:
            self.assertEqual(asset_hub().running(project), url)
        with self.hub(self.home):
            self.assertIsNone(asset_hub().running(project))

    def test_a_settings_file_outside_the_project_is_told_apart_by_the_folder(self):
        beside = self.put('hub/hub_config.json', {}, self.home)
        script = self.put('hub/server.py', '', self.home)
        shared = self.put('shared/hub.json', {}, self.home)
        for settings, config in (({'server': str(script)}, beside), ({'server': str(script), 'config': '../shared/hub.json'}, shared)):
            project = self.config(plugins={'asset-hub': settings})
            with self.subTest(config=config.name):
                with self.hub(config, self.folder) as url:
                    self.assertEqual(asset_hub().running(project), url)
                # The same file shown for its own folder, or for another game.
                for names in ([config], [config, self.home / 'other']):
                    with self.hub(*names):
                        self.assertIsNone(asset_hub().running(project))

    def test_the_hub_is_started_with_the_projects_files_and_this_dashboards_address(self):
        config = self.put('art/hub.json', {'title': 'Observatory'})
        settings = {'server': 'tools/hub/server.py', 'config': 'art/hub.json'}
        script = self.put('tools/hub/server.py', '')
        project = self.config(plugins={'asset-hub': settings})
        with patch.object(plugins, 'free_port', return_value=8765), patch.object(programs.subprocess, 'Popen') as launch, patch.object(plugins.Plugin, 'running', side_effect=[None, 'http://127.0.0.1:8766']):
            self.assertEqual(asset_hub().start(project, self.page), 'http://127.0.0.1:8766')
        self.assertEqual(launch.call_args.args[0][1:], [str(script), '--repo-root', str(self.folder), '--config', str(config), '--embed-origin', f'http://{self.page}', '--no-browser'])
        self.assertEqual(launch.call_args.kwargs['cwd'], self.folder)
        # Without a known program the page shows what to run, and that hub has to be found too.
        with patch.object(plugins.Plugin, 'running', return_value=None):
            state = asset_hub().state(self.config(plugins={'asset-hub': {'config': 'art/hub.json'}}), self.page)
        self.assertEqual(state['can_start'], False)
        self.assertIn(server.subprocess.list2cmdline(['server.py', '--repo-root', str(self.folder), '--config', str(config)]), state['command'])

    def test_a_hub_that_stops_at_once_is_reported(self):
        self.put('hub.py', 'raise SystemExit(1)\n')
        project = self.config(plugins={'asset-hub': {'server': 'hub.py'}})
        with patch.object(plugins.Plugin, 'running', return_value=None), self.assertRaises(RuntimeError):
            asset_hub().start(project, self.page)

    def test_a_hub_that_is_too_old_is_named_and_not_shown(self):
        config = self.put('hub_config.json', {})
        project = self.trusted()
        for version, too_old in (('1.6.0', False), ('1.10.0', False), ('1.5.9', True), (None, True)):
            with self.subTest(version=version), self.hub(config, version=version):
                state = asset_hub().state(project, self.page)
                self.assertEqual((state['version'], state['too_old'], state['oldest']), (version, too_old, '1.6.0'))

    def test_an_extra_tool_reports_whether_it_answers(self):
        with self.hub(ancestors='http://127.0.0.1:*') as url:
            self.assertEqual(programs.local_page(url, f'http://{self.page}'), {'url': url, 'page': url, 'embeddable': True})
        self.assertIsNone(programs.local_page(url, f'http://{self.page}'))


SOUND_HUB = '''
from plugins import Plugin
words = dict.fromkeys(('ko', 'en', 'ja', 'zh'), 'Sounds')
PLUGIN = Plugin(id='sound-hub', name=words, about=words, icon='M4 12h16', repository='https://example.com/SoundHub.git', oldest='1.0.0', ports=range(8780, 8782), page='/sounds/', inbox=True, keeps='state')
'''


class PluginTests(ServerCase):
    def test_a_second_hub_is_one_folder_and_one_entry_in_the_settings(self):
        self.put('sound_hub/__init__.py', SOUND_HUB, self.home / 'plugins')
        found = plugins.load(self.home / 'plugins')
        horn = dict(asset_id='horn', name='Horn', inbox_state='waiting', request_files=[])
        with patch.dict(plugins.PLUGINS, found), patch.dict(kit.SOURCES, {'sound-hub': found['sound-hub'].repository}), self.hub(queue={'items': [horn]}, version='1.2.0') as url:
            project = self.config(plugins={'sound-hub': {'url': url}})
            self.settings.add(self.folder)
            self.assertEqual([(tool['id'], tool['plugin'], tool['inbox']) for tool in snapshot(project)['tools']], [('sound-hub', True, True)])
            with serving(MapServer(0, self.settings)) as running:
                ask = lambda route, **body: self.request(running, 'POST', f'{route}?project={project.key}', body)
                [section] = ask('/api/look', at='reviews')[1]['inboxes']
                self.assertEqual((section['id'], section['running'], [card['id'] for card in section['items']]), ('sound-hub', True, ['horn']))
                state = ask('/api/plugins/sound-hub/start')[1]
                self.assertEqual((state['running']['url'], state['too_old']), (url + '/sounds/', False))
                self.assertEqual(ask('/api/plugins/asset-hub/start')[0], 404)  # This project does not name it.
                running.plugin_versions[project.key] = {'sound-hub': '1.2.0'}
                listed = {plugin['id']: (plugin['version'], plugin['state']) for plugin in self.request(running, 'GET', f'/api/setup?project={project.key}')[1]['plugins']}
                self.assertEqual(listed, {'asset-hub': (None, 'none'), 'sound-hub': ('1.2.0', 'unknown')})

    def test_only_the_folder_a_plugin_writes_in_may_change_without_a_question(self):
        self.put('sound_hub/__init__.py', SOUND_HUB, self.home / 'plugins')
        plugin = plugins.load(self.home / 'plugins')['sound-hub']
        program = self.put('sounds/server.py', '')
        self.put('sounds/lib/state/code.py', 'x = 1\n')
        before = plugin.mark(program)
        self.put('sounds/state/list.json', {})
        self.assertEqual(plugin.mark(program), before)
        self.put('sounds/lib/state/code.py', 'x = 2\n')
        self.assertNotEqual(plugin.mark(program), before)

    def test_a_second_project_starts_its_hub_at_another_port(self):
        project = self.config(plugins={'asset-hub': {'server': 'hub/server.py'}})
        with socket.create_server(('127.0.0.1', 0)) as taken:
            port = taken.getsockname()[1]
            self.assertEqual(programs.free_port(range(port, port + 1)), None)
        for free, given in ((8765, None), (8767, '8767')):
            with self.subTest(free), patch.object(plugins, 'free_port', return_value=free):
                command = asset_hub().command(project, self.page)
                self.assertEqual(command[command.index('--port') + 1] if '--port' in command else None, given)

    def test_nothing_outside_a_plugins_folder_names_it(self):
        here = Path(server.__file__).parent
        files = [path for path in (*here.glob('*.py'), here / 'plugins/__init__.py', *server.STATIC.rglob('*')) if path.suffix in ('.py', '.js', '.json', '.html', '.css') and not path.name.startswith('test_')]
        for plugin in plugins.PLUGINS.values():
            names = re.compile('|'.join(map(re.escape, filter(None, (plugin.id, plugin.old_key, plugin.kit_folder, plugin.page.strip('/'), plugin.settings_file, *plugin.name.values())))), re.I)
            self.assertEqual({path.name: found[0] for path in files if (found := names.search(path.read_text(encoding='utf-8')))}, {}, plugin.id)


class ThemeTests(unittest.TestCase):
    def test_every_offered_theme_has_every_color(self):
        css = (server.STATIC / 'app.css').read_text(encoding='utf-8')
        base = set(re.findall(r'(--[\w-]+):light-dark\(', re.search(r'^:root \{(.*?)^\}', css, re.M | re.S)[1]))
        rows = dict(re.findall(r'^:root\[data-theme=([\w-]+)\] \{([^}]*)\}', css, re.M))
        offered = re.findall(r'<option value="(\w+)"', (server.STATIC / 'index.html').read_text(encoding='utf-8'))
        self.assertEqual(set(offered), set(rows))
        for name, body in rows.items():
            own = set(re.findall(r'(--[\w-]+):', body))
            # A row without colors takes each one from light-dark(); a row with colors leaves none to the default theme.
            with self.subTest(theme=name):
                self.assertIn(own, (set(), base))


class LanguageTests(ServerCase):
    HERE = Path(server.__file__).parent

    def sources(self):
        return [path for path in (*self.HERE.glob('*.py'), self.HERE / 'plugins/__init__.py', *server.STATIC.glob('*.js'), *server.STATIC.glob('*.html'), *server.STATIC.glob('*.css'), *server.STATIC.glob('*.webmanifest'))
                if not path.name.startswith('test_')]

    def test_every_message_is_in_every_language_with_the_same_places(self):
        def unique(pairs):
            self.assertEqual(len(dict(pairs)), len(pairs))
            return dict(pairs)

        tables = {language: json.loads((server.STATIC / f'locales/{language}.json').read_text(encoding='utf-8'), object_pairs_hook=unique) for language in LOCALES}
        for language, table in tables.items():
            self.assertEqual(table.keys(), tables['en'].keys(), language)
            for key, text in table.items():
                with self.subTest(language=language, message=key):
                    self.assertTrue(text.strip())
                    self.assertNotIn('\u2014', text)
                    self.assertEqual(set(re.findall(r'\{(\w+)', text)), set(re.findall(r'\{(\w+)', tables['en'][key])))

    def test_every_message_in_use_exists_and_none_is_left_over(self):
        source = '\n'.join(path.read_text(encoding='utf-8') for path in self.sources())
        known = hub_i18n.table('en').keys()
        used = set(re.findall(r"\b(?:t|msg|pieces|stamp)\(\[?'(\w+)'", source)) | set(re.findall(r'data-msg(?:-[a-z-]+)?="(\w+)"', source)) | set(re.findall(r"\{ id: '(\w+)' \}", source))
        self.assertEqual(used - known, set())
        built = {f'language_{language}' for language in LOCALES} | {f'offline_{name}' for name in server.OFFLINE_WORDS}
        self.assertEqual({key for key in known - built if not re.search(rf"""['"]{key}['"]""", source)}, set())

    def test_korean_stays_in_the_translations_and_in_what_documents_say(self):
        # A project's own documents say these words. They are matched and never shown.
        reads = re.compile(r"re\.|_KEYS = |field\(|_RESULTS = |_SECTIONS = |result_header = |casefold\(\) (?:not )?in \(|is_aux = |item\.title\.replace\(")
        for path in self.sources():
            for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
                if re.search('[ㄱ-ㅎㅏ-ㅣ가-힣]', line):
                    self.assertRegex(line, reads, f'{path.name}:{number}')

    def test_the_command_line_speaks_the_computers_language(self):
        self.assertEqual(hub_i18n.supported(['fr_FR.UTF-8', None]), 'en')
        self.addCleanup(hub_i18n.system_language.cache_clear)
        for language, start in (('ja_JP.UTF-8', 'ゲーム'), ('en_US', 'See a game'), ('zh_CN', '在一个')):
            hub_i18n.system_language.cache_clear()
            with patch.dict('os.environ', {'LANGUAGE': language}):
                self.assertTrue(say(msg('app_description')).startswith(start), language)
                self.assertIn('4174', str(ConfigError(msg('cli_not_opened', port=4174))))

    def test_the_installed_app_and_its_offline_page_have_every_language(self):
        for language in LOCALES:
            self.assertEqual((server.manifest(language)['lang'], server.manifest(language)['description']), (language, hub_i18n.table(language)['app_description']))
        self.assertEqual(server.manifest('fr')['lang'], 'en')
        words = json.loads(re.search(r'^const words = (.*);$', server.service_worker().decode('utf-8'), re.M)[1])
        self.assertEqual({language: text['again'] for language, text in words.items()}, {language: hub_i18n.table(language)['offline_again'] for language in LOCALES})

    def test_a_refused_visit_is_a_page_in_the_readers_language(self):
        page = {'Accept': 'text/html,*/*;q=0.8', 'Accept-Language': 'fr-FR,ja-JP;q=0.8,en;q=0.5', 'Host': 'example.com'}
        with serving(MapServer(0, self.settings)) as running:
            status, body = self.request(running, 'GET', '/', **page)
            self.assertEqual(status, 403)
            self.assertIn(hub_i18n.table('ja')['address_refused'], body.decode('utf-8'))
            self.assertIn('<html lang="ja">', body.decode('utf-8'))
            self.assertIn('<a href="/">', body.decode('utf-8'))
            for route in ('/api/projects', 'http://example.com/api/projects'):
                self.assertEqual(self.request(running, 'GET', route, **page), (403, {'error': msg('address_refused')}), route)
        body = server.refusal(msg('config_unknown_keys', file='gamedevhub.json', keys='<img src=x>'), 'en').decode('utf-8')
        self.assertIn('&lt;img src=x&gt;', body)
        self.assertNotIn('<img', body)

    @unittest.skipUnless(shutil.which('node'), 'needs Node')
    def test_the_first_language_of_the_browser_that_exists_here_is_used(self):
        script = '''
            const { detectLanguage } = await import(process.argv[1]);
            console.log([['fr-FR', 'ja-JP', 'ko'], ['ZH-Hant-TW', 'en-GB'], ['de', 'en-GB', 'ja'], ['ko-KR'], ['fr', 'zhx'], []].map(detectLanguage).join());
        '''
        done = subprocess.run(['node', '--input-type=module', '-e', script, (server.STATIC / 'i18n.js').as_uri()], capture_output=True, text=True, timeout=20)
        self.assertEqual(done.stdout.strip(), 'ja,zh,en,ko,en,en', done.stderr)


class LaunchTests(ProjectCase):
    def test_the_launcher_lists_the_project_and_opens_it_once_per_click(self):
        self.put('Demo.uproject', '{}')
        with (patch.dict('os.environ', {'GAMEDEVHUB_HOME': str(self.home / 'state')}), patch.object(server, 'ensure_server', return_value='http://127.0.0.1:4174'),
              patch.object(server, 'open_external_url') as opened, patch('builtins.print'),
              patch.object(sys, 'argv', ['server.py', '--project', str(self.folder)])):
            server.main()
            server.main()
            self.assertEqual(Settings().read()['projects'], [self.folder.as_posix()])
        self.assertEqual({call.args[0] for call in opened.call_args_list}, {f'http://127.0.0.1:4174/?project={project_key(self.folder)}'})
        self.assertEqual(opened.call_count, 2)


if __name__ == '__main__':
    unittest.main()
