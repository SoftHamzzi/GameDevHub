"""The phone and tablet side: the private address, what another device may do, and the touch layout.

The layout tests drive a real browser. They run when GAMEDEVHUB_BROWSER_TESTS=1 and Playwright with Chromium is installed.
"""

from functools import lru_cache
from http.client import HTTPConnection
import json
import os
import socket
import socketserver
import struct
import sys
import textwrap
import threading
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlencode
import zlib

sys.dont_write_bytecode = True
from hub_i18n import msg
import phone
import plugins
import server
from server import MapServer
from test_dashboard import ServerCase, asset_hub, asset_hub_at, serving

NAME = 'my-pc.example.ts.net'
AFAR = {'Host': NAME, 'X-Forwarded-For': '100.64.1.2', 'X-Forwarded-Proto': 'https'}
# Stands in for the real program: it keeps its answers beside itself and records every change it was asked for.
FAKE = '''
import json, sys, time
from pathlib import Path
place = Path(__file__).with_name('state.json')
state = json.loads(place.read_text('utf-8'))
words = sys.argv[1:]
if words[0] == 'status':
    if state['backend'] is None:
        sys.exit('failed to connect to local Tailscale service')
    print('Warning: client version differs from the service')
    print(json.dumps({'BackendState': state['backend'], 'AuthURL': '', 'Self': {'DNSName': state['name'] + '.'}, 'CertDomains': [state['name']]}))
elif words == ['serve', 'status', '--json']:
    if state.get('unread'):
        sys.exit('failed to read the serve configuration')
    print(json.dumps(state['serve']))
else:
    state['changes'].append(words)
    port = next(word for word in words if word.startswith('--https=')).split('=')[1]
    if state.get('consent') and words[-1] != 'off':
        place.write_text(json.dumps(state), 'utf-8')
        print('Serve is not enabled on your tailnet.\\nTo enable, visit:\\n\\n         https://login.tailscale.com/f/serve?node=abc\\n', flush=True)
        time.sleep(20)
        sys.exit(1)
    site = f"{state['name']}:{port}"
    if words[-1] == 'off':
        state['serve']['Web'].pop(site)
        state['serve']['TCP'].pop(port)
    else:
        state['serve'].setdefault('TCP', {})[port] = {'HTTPS': True}
        state['serve'].setdefault('Web', {})[site] = {'Handlers': {'/': {'Proxy': words[-1]}}}
    place.write_text(json.dumps(state), 'utf-8')
'''


class FakeTailscale:
    def __init__(self, folder):
        self.folder = folder
        folder.mkdir()
        (folder / 'fake.py').write_text(FAKE, encoding='utf-8')
        if sys.platform == 'win32':
            (folder / 'tailscale.cmd').write_text(f'@"{sys.executable}" -B "{folder / "fake.py"}" %*\n', encoding='mbcs')
        else:
            program = folder / 'tailscale'
            program.write_text(f'#!/bin/sh\nexec "{sys.executable}" -B "{folder / "fake.py"}" "$@"\n', encoding='utf-8')
            program.chmod(0o755)
        self.write()

    def write(self, backend='Running', serve=None, **more):
        (self.folder / 'state.json').write_text(json.dumps(dict(backend=backend, name=NAME, serve=serve or {}, changes=[], **more)), encoding='utf-8')

    def read(self):
        return json.loads((self.folder / 'state.json').read_text(encoding='utf-8'))


def proxied(*rows):
    """What `tailscale serve status --json` says for (https port, target) rows."""
    return {'TCP': {str(port): {'HTTPS': True} for port, _ in rows},
            'Web': {f'{NAME}:{port}': {'Handlers': {'/': {'Proxy': target}}} for port, target in rows}}


class PhoneCase(ServerCase):
    def setUp(self):
        super().setUp()
        self.tailscale = FakeTailscale(self.home / 'bin')
        patches = patch.dict(os.environ, {'PATH': str(self.tailscale.folder)}), patch.object(phone, 'PLACES', {})
        for change in patches:
            change.start()
            self.addCleanup(change.stop)
        self.settings.add(self.folder)
        self.put('DOCS/STATUS.md', '# 상태\n')


class AddressTests(PhoneCase):
    def test_what_is_missing_is_told_apart(self):
        for backend, state in ((None, 'stopped'), ('NeedsLogin', 'signed_out'), ('NeedsMachineAuth', 'approval'), ('Stopped', 'stopped'), ('Starting', 'starting')):
            self.tailscale.write(backend)
            self.assertEqual(phone.look(4174)['state'], state, backend)
        with patch.dict(os.environ, {'PATH': str(self.folder)}):
            self.assertEqual(phone.look(4174), {'state': 'missing'})

    def test_a_free_port_is_proposed_and_nothing_is_changed_by_looking(self):
        self.tailscale.write(serve=proxied((443, 'http://127.0.0.1:3000')))
        found = phone.look(4174)
        self.assertEqual((found['state'], found['address']), ('ready', f'https://{NAME}:8443'))
        self.assertEqual(found['command'], 'tailscale serve --bg --https=8443 http://127.0.0.1:4174')
        self.assertEqual(self.tailscale.read()['changes'], [])

    def test_only_an_address_that_leads_to_this_app_counts(self):
        self.tailscale.write(serve=proxied((443, 'http://127.0.0.1:41740'), (8443, 'http://192.168.0.2:4174'), (8444, 'http://localhost:4174')))
        self.assertEqual(phone.addresses(4174), {f'https://{NAME}:8444': 8444})

    def test_an_address_opened_to_the_internet_is_never_offered(self):
        self.tailscale.write(serve={**proxied((443, 'http://127.0.0.1:4174')), 'AllowFunnel': {f'{NAME}:443': True}})
        self.assertEqual(phone.addresses(4174), {})
        found = phone.look(4174)
        self.assertEqual((found['state'], found['address']), ('ready', f'https://{NAME}:8443'))


class PhonePageTests(PhoneCase):
    def test_turning_on_and_off_touches_only_the_address_it_made(self):
        theirs = proxied((443, 'http://127.0.0.1:3000'))
        self.tailscale.write(serve=theirs)
        with serving(MapServer(0, self.settings)) as running:
            port = running.server_port
            on = self.request(running, 'POST', '/api/phone', {'on': True})[1]
            self.assertEqual((on['state'], on['access'], on['added'], on['address']), ('on', True, True, f'https://{NAME}:8443'))
            self.assertEqual(self.request(running, 'GET', '/api/snapshot', **{**AFAR, 'Host': f'{NAME}:8443'})[0], 200)
            off = self.request(running, 'POST', '/api/phone', {'on': False})[1]
            self.assertEqual((off['state'], off['access']), ('ready', False))
            self.assertEqual(self.request(running, 'GET', '/api/snapshot', **{**AFAR, 'Host': f'{NAME}:8443'})[0], 403)
        left = self.tailscale.read()
        self.assertEqual(left['serve'], theirs)
        self.assertEqual(left['changes'], [['serve', '--bg', '--https=8443', f'http://127.0.0.1:{port}'], ['serve', '--https=8443', '--set-path=/', 'off']])

    def test_nothing_is_changed_when_the_addresses_could_not_be_read(self):
        # The list fails, but a change right after it would work and take the port of whoever is there.
        theirs = proxied((443, 'http://127.0.0.1:3000'))
        with serving(MapServer(0, self.settings)) as running:
            self.tailscale.write(serve=theirs, unread=True)
            on = self.request(running, 'POST', '/api/phone', {'on': True})[1]
            self.assertEqual((on['state'], on['access'], on['problem']), ('no_answer', False, msg('phone_not_ready')))
            self.assertEqual((self.tailscale.read()['serve'], self.tailscale.read()['changes']), (theirs, []))
            # An address of this app's own is still known afterwards, so it can be removed once the list is readable.
            self.settings.write(phone_access=True, phone_port=8443)
            self.tailscale.write(serve=proxied((8443, f'http://127.0.0.1:{running.server_port}')), unread=True)
            off = self.request(running, 'POST', '/api/phone', {'on': False})[1]
            self.assertEqual((off['state'], off['access'], off['problem']), ('no_answer', False, msg('phone_no_answer')))
            self.assertEqual((self.tailscale.read()['changes'], self.settings.read()['phone_port']), ([], 8443))

    def test_an_address_someone_else_made_is_used_and_left_alone(self):
        with serving(MapServer(0, self.settings)) as running:
            self.tailscale.write(serve=proxied((443, f'http://127.0.0.1:{running.server_port}')))
            on = self.request(running, 'POST', '/api/phone', {'on': True})[1]
            self.assertEqual((on['state'], on['access'], on['added'], on['address']), ('on', True, False, f'https://{NAME}'))
            self.assertFalse(self.request(running, 'POST', '/api/phone', {'on': False})[1]['access'])
        self.assertEqual(self.tailscale.read()['changes'], [])

    def test_the_owner_is_sent_to_allow_https_and_the_phone_stays_off(self):
        self.tailscale.write(consent=True)
        with serving(MapServer(0, self.settings)) as running:
            answer = self.request(running, 'POST', '/api/phone', {'on': True})[1]
        self.assertEqual((answer['allow'], answer['access']), ('https://login.tailscale.com/f/serve?node=abc', False))

    def test_another_device_reads_but_never_decides(self):
        self.settings.write(phone_access=True)
        with serving(MapServer(0, self.settings)) as running:
            self.tailscale.write(serve=proxied((443, f'http://127.0.0.1:{running.server_port}')))
            running.door.ask()
            self.assertEqual(self.request(running, 'GET', '/api/phone', **AFAR), (200, {'this_pc': False}))
            self.assertFalse(self.request(running, 'GET', '/api/projects', **AFAR, Origin=f'https://{NAME}')[1]['this_pc'])
            for route, body in (('projects/add', {'path': str(self.home)}), ('projects/remove', {'key': 'x'}), ('phone', {'on': False}), ('plugins/asset-hub/start', {}),
                                ('open-file', {'path': 'DOCS/STATUS.md'}), ('taste', {'change': {'paused': True}}), ('look', {'at': 'taste'}),
                                ('setup', {'change': {'do': 'trust', 'seen': []}}), ('quit', {})):
                self.assertEqual(self.request(running, 'POST', f'/api/{route}', body, **AFAR), (403, {'error': msg('only_on_the_pc')}), route)
        self.assertEqual(self.tailscale.read()['changes'], [])

    def test_only_a_private_address_from_an_own_device_is_let_in(self):
        with serving(MapServer(0, self.settings)) as running:
            look = lambda **headers: self.request(running, 'GET', '/api/projects', **headers)[0]
            private = proxied((443, f'http://127.0.0.1:{running.server_port}'))
            self.tailscale.write(serve=private)
            self.assertEqual(look(**AFAR), 403, 'phone access is off')
            self.settings.write(phone_access=True)
            self.assertEqual(look(**AFAR), 403, 'this PC has not heard of the address yet')
            running.door.ask()
            self.assertEqual((look(**AFAR), look(**{**AFAR, 'X-Forwarded-For': 'fd7a:115c:a1e0::5'})), (200, 200))
            for headers in ({'Host': NAME}, {**AFAR, 'Host': f'{NAME}:8443'}, {**AFAR, 'Host': '100.64.1.1'}, {'X-Forwarded-For': '100.64.1.2'},
                            {'X-Forwarded-Proto': 'https'}, {**AFAR, 'X-Forwarded-For': '203.0.113.9'}, {**AFAR, 'X-Forwarded-For': '100.64.1.2, 203.0.113.9'},
                            {**AFAR, 'X-Forwarded-For': ''}, {**AFAR, 'Tailscale-Funnel-Request': '?1'}):
                self.assertEqual(look(**headers), 403, headers)
            # Older versions of Tailscale do not mark what comes from the internet, so the address itself has to be private.
            for serve in ({**private, 'AllowFunnel': {f'{NAME}:443': True}}, {}, 'no answer'):
                self.tailscale.write(serve=private)
                running.door.ask()
                self.assertEqual(look(**AFAR), 200)
                if serve == 'no answer':
                    (self.tailscale.folder / 'state.json').write_text('{', encoding='utf-8')
                else:
                    self.tailscale.write(serve=serve)
                running.door.ask()
                if serve == 'no answer':
                    self.assertEqual(look(**AFAR), 200, 'one missing answer does not shut the phone out')
                    running.door.known = running.door.known[0], time.monotonic() - running.door.TRUST
                self.assertEqual((look(**AFAR), look()), (403, 200), serve)

    def test_a_request_from_another_device_never_asks_tailscale(self):
        """Neither while its answer is fresh, nor when it is old, nor about an address nobody knows."""
        self.settings.write(phone_access=True)
        with serving(MapServer(0, self.settings)) as running:
            here = proxied((443, f'http://127.0.0.1:{running.server_port}'))
            self.tailscale.write(serve=here)
            started, start = [], phone.start
            with patch.object(phone, 'start', lambda command: started.append(command) or start(command)):
                look = lambda **headers: self.request(running, 'GET', '/api/projects', **{**AFAR, **headers})[0]
                self.assertEqual((look(), started), (403, []))
                running.door.ask()
                asked = len(started)
                self.assertEqual((asked > 0, look(), look(Host='other.example.ts.net')), (True, 200, 403))
                with patch.object(phone.time, 'monotonic', lambda now=time.monotonic() + running.door.TRUST: now):
                    self.assertEqual(look(), 403)
                time.sleep(.2)  # Nor beside the request.
                self.assertEqual(len(started), asked)

    def test_this_pc_asks_on_its_own_clock_and_when_the_settings_are_open(self):
        class Enough(Exception):
            pass
        with serving(MapServer(0, self.settings)) as running, patch.object(running, 'look_for_others'), patch.object(server.time, 'sleep', side_effect=Enough):
            private = lambda: running.door.private(f'https://{NAME}')
            def turn():
                with self.assertRaises(Enough):
                    running.watch()
            self.tailscale.write(serve=proxied((443, f'http://127.0.0.1:{running.server_port}')))
            turn()
            self.assertFalse(private(), 'phone access is off')
            self.settings.write(phone_access=True)
            turn()
            self.assertTrue(private())
            self.tailscale.write(serve={})
            turn()
            self.assertFalse(private(), 'a clear no counts at once')
            self.assertTrue(self.request(running, 'POST', '/api/phone', {'on': True})[1]['access'])
            self.assertTrue(private(), 'a phone can come in as soon as it was turned on')

    def test_turning_off_keeps_the_phone_out_even_when_tailscale_does_not_answer(self):
        self.settings.write(phone_access=True, phone_port=443)
        with serving(MapServer(0, self.settings)) as running:
            self.tailscale.write(serve=proxied((443, f'http://127.0.0.1:{running.server_port}')))
            with patch.object(phone, 'change', side_effect=phone.PhoneError('no')):
                answer = self.request(running, 'POST', '/api/phone', {'on': False})[1]
        self.assertEqual((answer['access'], answer['added'], answer['problem']), (False, True, 'no'))

    def test_a_phone_gets_only_the_address_the_asset_hub_approved(self):
        config = self.put('hub_config.json', {})
        self.settings.write(phone_access=True)
        route = '/api/tool?' + urlencode({'project': self.trusted().key, 'id': 'asset-hub'})
        for answer, address in (({'state': 'on', 'address': f'https://{NAME}:8443', 'approved': f'https://{NAME}:8443'}, f'https://{NAME}:8443/assethub/'),
                                ({'state': 'ready', 'address': f'https://{NAME}', 'approved': None}, None),
                                ({'state': 'stopped', 'approved': f'https://{NAME}:8443'}, None),
                                (None, None)):
            with self.subTest(answer=answer), self.hub(config, phone=answer) as hub, serving(MapServer(0, self.settings)) as running:
                # Both addresses lead to the hub, and the shorter one is not the one it approved.
                self.tailscale.write(serve=proxied((443, hub), (8443, hub), (8444, f'http://127.0.0.1:{running.server_port}')))
                running.door.ask()
                running.look_for_others()
                self.assertEqual(self.request(running, 'GET', route, **{**AFAR, 'Host': f'{NAME}:8444'}),
                                 (200, {'this_pc': False, 'running': True, 'version': '1.6.0', 'too_old': False, 'oldest': '1.6.0', 'address': address, 'frames': False, 'notifications': None}))
        with asset_hub_at():
            self.assertEqual(asset_hub().from_afar(self.trusted(), phone.Door(4174)),
                             {'this_pc': False, 'running': False, 'version': None, 'too_old': False, 'oldest': '1.6.0', 'address': None, 'frames': False, 'notifications': None})

    def test_only_a_private_address_of_this_pc_is_offered_on_a_phone(self):
        config, project, door = self.put('hub_config.json', {}), self.trusted(), phone.Door(4174)
        door.known = {f'https://{NAME}': 443}, 0
        for address, offered in ((f'https://{NAME}', f'https://{NAME}/assethub/'), (f'https://{NAME.upper()}:8443/?a=b#c', f'https://{NAME}:8443/assethub/'),
                                 ('', None), (None, None), ('/there', None), (f'//{NAME}', None), (f'http://{NAME}', None), ('javascript:alert(1)', None),
                                 ('https://example.com', None), (f'https://{NAME}.example.com', None), (f'https://{NAME}@example.com', None), (f'https://{NAME}:port', None)):
            with self.subTest(address=address), self.hub(config, phone={'state': 'on', 'address': address}, ancestors='http://127.0.0.1:4174'):
                found = asset_hub().from_afar(project, door)
                self.assertEqual((found['running'], found['address'], found['frames']), (True, offered, bool(offered)))

    def test_questions_open_in_the_dashboard_on_a_phone_when_the_asset_hub_allows_it(self):
        config, access = self.put('hub_config.json', {}), {'state': 'on', 'address': f'https://{NAME}:8443'}
        project, door = self.trusted(), phone.Door(4174)
        door.known = {f'https://{NAME}': 443}, 0
        for version, ancestors, frames in (('1.6.0', 'http://127.0.0.1:4174', True), ('1.5.0', 'http://127.0.0.1:4174', False), ('1.6.0', "'none'", False), (None, 'http://127.0.0.1:4174', False)):
            with self.subTest(version=version, ancestors=ancestors), self.hub(config, phone=access, version=version, ancestors=ancestors):
                found = asset_hub().from_afar(project, door)
                self.assertEqual((found['frames'], found['too_old'], bool(found['address'])), (frames, version != '1.6.0', version == '1.6.0'))
        self.settings.write(phone_access=True)
        with serving(MapServer(0, self.settings)) as running:
            self.tailscale.write(serve=proxied((443, f'http://127.0.0.1:{running.server_port}')))
            running.door.ask()
            for headers, wanted in ((AFAR, f'frame-src https://{NAME}:*;'), ({}, 'frame-src http://127.0.0.1:* http://localhost:*;')):
                connection = HTTPConnection('127.0.0.1', running.server_port, timeout=10)
                connection.request('GET', server.APP_PATH, headers=headers)
                with connection.getresponse() as answer:
                    self.assertEqual((answer.status, wanted in answer.headers['Content-Security-Policy']), (200, True))
                connection.close()

    def test_a_phone_gets_the_private_address_of_another_tool(self):
        table = 'http://127.0.0.1:5000/table'
        self.tailscale.write(serve=proxied((8443, 'http://127.0.0.1:5000')))
        self.assertEqual(server.tool_from_afar(table), {'this_pc': False, 'running': True, 'address': f'https://{NAME}:8443/table'})
        self.assertIsNone(server.tool_from_afar('http://127.0.0.1:9000')['address'])
        self.assertEqual(server.tool_from_afar(None), {'this_pc': False, 'running': False, 'address': None})
        self.tailscale.write(serve=proxied((8443, 'http://127.0.0.1:5000')), unread=True)
        self.assertEqual(server.tool_from_afar(table), {'this_pc': False, 'running': True, 'address': None})


class SlowLinkTests(PhoneCase):
    def test_an_unchanged_project_is_not_sent_again(self):
        with serving(MapServer(0, self.settings)) as running:
            first = self.request(running, 'GET', '/api/snapshot')[1]
            address = '/api/snapshot?' + urlencode({'since': first['version']})
            again = self.request(running, 'GET', address)[1]
            self.assertEqual(again.keys(), {'generated_at', 'version', 'unchanged'})
            self.put('DOCS/STATUS.md', '# 상태\n\n## 사람 확인\n\n- [ ] 노을 색 보기\n')
            running.cache.clear()
            self.assertEqual(self.request(running, 'GET', address)[1]['design_plan']['status']['human']['count'], 1)

    @unittest.skipUnless(server.Image, 'needs Pillow')
    def test_a_picture_can_be_asked_for_smaller(self):
        picture = self.home / 'sky.png'
        picture.write_bytes(night_sky())
        data, kind = server.small_picture(picture, 320)
        self.assertEqual(kind, 'image/jpeg')
        self.assertLess(len(data) * 5, picture.stat().st_size)
        broken = self.put('broken.png', 'x' * 70_000, self.home)
        self.assertIsNone(server.small_picture(broken, 320))

    def test_a_picture_being_made_holds_up_nobody_else(self):
        slow, ready = (self.put(f'{name}.png', name, self.home) for name in ('slow', 'ready'))
        started, finish, made = threading.Event(), threading.Event(), []

        def make(path, width):
            made.append(path)
            if path == slow:
                started.set()
                finish.wait(20)
            return path.name

        with patch.object(server, 'small_picture', make), MapServer(0, self.settings) as running:
            answers = []
            waiting = [threading.Thread(target=lambda: answers.append(running.picture(slow, 320))) for _ in range(3)]
            for thread in waiting:
                thread.start()
            self.assertTrue(started.wait(5))
            try:
                self.assertEqual([running.picture(ready, 320) for _ in range(2)], ['ready.png'] * 2)
            finally:
                finish.set()
            for thread in waiting:
                thread.join(5)
        self.assertEqual((answers, sorted(made)), (['slow.png'] * 3, sorted([slow, ready])))


@lru_cache
def night_sky(hue=0, width=900, height=560):
    """A picture that needs no library: a dusk sky with stars above a dark ridge."""
    rows = bytearray()
    seed = 7 + hue
    for y in range(height):
        rows.append(0)
        ridge = height * 0.72
        for x in range(width):
            seed = (seed * 1103515245 + 12345) & 0x7fffffff
            slope = ridge + abs((x * 3 // 2 + hue * 97) % 640 - 320) * 0.35
            if y > slope:
                pixel = 14 + (seed >> 16) % 5, 18 + (seed >> 12) % 5, 30 + hue % 3 * 6
            elif seed % 2600 == 0 and y < ridge * 0.8:
                pixel = 250, 248, 226
            else:
                light = y / slope
                pixel = int(22 + 170 * light ** 3) , int(26 + (60 + hue * 25) * light ** 2), int(66 + (70 - hue * 20) * light) + (seed >> 20) % 3
            rows += bytes(min(255, max(0, value)) for value in pixel)

    def chunk(name, data):
        return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(rows), 6)) + chunk(b'IEND', b''))


TASTE_TOOL = '''
import json, sys
from pathlib import Path
here = Path(__file__).parent.parent
print((here / 'taste.json').read_text('utf-8').replace('HERE', here.as_posix()) if sys.argv[1:] == ['view'] else '')
'''


def demo(case):
    """An invented game with enough in every view to fill a phone."""
    put = case.put
    rows = lambda *results: '\n## 확인표\n\n| 항목 | 확인 방식 | 결과 | 근거 |\n|---|---|---|---|\n' + ''.join(
        f'| P-{index + 1:02} | 자동 시험 | {result} | `Telescope.Focus.{index + 1}` |\n' for index, result in enumerate(results))
    put('Game/Observatory.uproject', '{}')
    put('DOCS/STATUS.md', textwrap.dedent('''\
        # 상태
        ## 답을 기다리는 질문
        - [ ] 별자리 이름을 화면에 바로 보여 줄까요, 일지에만 둘까요? → design/02_Journal.md (2030-11-14)
        - [ ] 돔 수리 부품은 산길에서 찾나요? (2030-11-12)
        ## 사람 확인
        - [ ] 망원경 초점이 손에 맞는지 → plan/F2_Focus.md (2030-11-14)
        - [ ] 랜턴 밝기로 산길이 읽히는지 (2030-11-13)
        ## 진행 중과 다음 빌드
        - [ ] 빌드 13: 관측 일지 이름 붙이기 → plan/M2_Journal.md (2030-11-14)
          - 저장한 날짜로 이어하기까지 넣습니다.
        '''))
    put('DOCS/ROADMAP.md', '# 로드맵\n\n## 마일스톤\n\n| ID | 이름 | 완료 기준 |\n|---|---|---|\n| M1 | 첫 관측 | 망원경으로 별자리 하나를 찾는다 |\n'
        '| M2 | 관측 일지 | 기록하고 다시 본다 |\n\n## 출시까지 일정\n\n| 기간 | 할 일 | 함께 |\n|---|---|---|\n| 11/1 ~ 11/20 | 관측 일지와 저장 | 소리 |\n')
    put('DOCS/design/README.md', '# 기획\n\n| 문서 | 내용 | 상태 |\n|---|---|---|\n| 01_Loop.md | 밤마다 하는 일 | 확정 |\n')
    put('DOCS/design/01_Loop.md', '# 01 밤마다 하는 일\n\n상태: 확정\n\n산길을 올라 별을 찾고 적습니다.\n')
    put('DOCS/design/02_Journal.md', '# 02 관측 일지\n\n상태: 초안\n\n## 열린 질문\n\n- 별자리 이름을 언제 보여 줄까요?\n')
    put('DOCS/plan/M1_FirstLight.md', '# M1 첫 관측: 망원경 초점과 별자리 하나\n\n상태: 완료\n' + rows('통과', '통과', '사람 확인'))
    put('DOCS/plan/M2_Journal.md', '# M2 관측 일지: 기록, 다시 보기, 이름 붙이기\n\n상태: 진행 중\n등급: full\n\n관측한 별을 일지에 적습니다. 기획은 `../design/02_Journal.md`에 있습니다.\n'
        + rows('통과', '실패', '실패', '미확인', '') + '\n' + ''.join(f'문단 {index}. 저장한 날짜와 이름이 다시 열었을 때 그대로 보여야 합니다. 아주긴이름의파일도/화면을/넘기지/않아야/합니다_VeryLongFileNameWithoutAnySpace_{index}.uasset\n\n' for index in range(14)))
    put('DOCS/plan/F2_Focus.md', '# F2 초점 소리: 맞을수록 또렷해지는 현악기\n\n상태: 진행 중\n' + rows('통과', '사람 확인', '실패'))
    for index, name in enumerate(('Weather', 'Trail', 'Dome', 'Lantern', 'Save', 'Menu', 'Map', 'Radio', 'Tutorial'), 3):
        put(f'DOCS/plan/F{index}_{name}.md', f'# F{index} {name} 계획: 산길과 천문대에서 쓰는 기능\n\n상태: 승인\n' + rows('통과', '미확인', '', '사람 확인'))
    for index, name in enumerate(('Sky', 'Weather', 'Journal', 'Focus', 'Trail', 'Dome', 'Save', 'Menu', 'Tests')):
        put(f'Game/Source/{name}/{name}.h', 'struct Part {};\n' * (index + 3))
        put(f'Game/Source/{name}/{name}.cpp', '#include "Sky/Sky.h"\n#include "Journal/Journal.h"\n' + 'void Work() {}\n' * 20 * (index + 1))
    put('CLAUDE.md', 'Lead the project.\n')
    for name, tools in (('planner', 'Read, Grep'), ('ue-worker', 'Read, Edit, Bash'), ('ue-reviewer', 'Read, Grep'), ('ue-qa', 'Read, Bash, mcp__unreal__*')):
        put(f'.claude/agents/{name}.md', f'---\nname: {name}\ndescription: 맡은 단계의 일을 하고 근거를 남깁니다\ntools: {tools}\nmodel: maker/large\n---\nWork.\n')
    for name, state, verdict in (('M2Names', 'open', 'FAIL'), ('F2Strings', 'open', 'PASS'), ('F4Trail', 'open', None), ('F5Dome', 'landed', 'PASS')):
        put(f'Game/Saved/Units/{name}/unit.json', {'id': name, 'state': state, 'owns': ['Journal/Journal.cpp'], 'claims': []})
        if verdict:
            put(f'Game/Saved/QA/reviews/{name}-r1.json', {'verdict': verdict})
    vault = case.home / 'vault'
    put('tool/taste.py', TASTE_TOOL, vault)
    for index in range(3):
        (vault / f'sky-{index}.png').write_bytes(night_sky(index))
    records = [dict(id=f'ask:{index}', at=f'2030-11-{14 - index // 3:02}', source='ask', project='Observatory', asset=None, subject=subject, words=words, notes=['밤 장면의 색 대비를 말한 답입니다.'],
                    reading='', question='어느 쪽 하늘이 좋은가요?', options=[dict(key='a', label='노을이 남은 하늘'), dict(key='b', label='완전히 어두운 하늘')], picked=['a'], recommended=['b'],
                    option_notes={}, used_precheck=False, weak=index % 4 == 3, status='approved' if index % 2 else 'changes', state='active', domains=['빛', '색'][:1 + index % 2],
                    domains_by='ai', measures=None, evidence=f'answers/{index}.json',
                    media=[dict(kind='image', option=None, path=f'HERE/sky-{index % 3}.png', missing=False)])
               for index, (subject, words) in enumerate([('밤하늘 색', ['산 능선이 보일 만큼만 밝게, 별은 더 또렷하게 해 주세요.']), ('랜턴 불빛', ['따뜻한 쪽이 좋아요.']), ('돔 안쪽', []), ('일지 종이', ['낡은 느낌은 좋은데 글씨는 잘 보여야 해요.'])] * 3)]
    rules = [dict(key='r1', area='빛', text='밤 장면에서도 갈 길은 늘 읽혀야 한다.', state='draft', evidence=['ask:0', 'ask:1']), dict(key='r2', area='색', text='따뜻한 빛은 사람이 있는 곳에만 쓴다.', state='confirmed', evidence=['ask:1'])]
    put('taste.json', dict(paused=False, paused_at=None, domains=['빛', '색', '소리'], records=records, rules=rules), vault)
    return case.config(name='Observatory', taste={'tool': '../vault/tool/taste.py'})


class Relay(socketserver.BaseRequestHandler):
    """What Tailscale does with a request from the owner's phone: it says for whom it asks and passes everything on."""

    def handle(self):
        head = b''
        while b'\r\n\r\n' not in head:
            part = self.request.recv(65536)
            if not part:
                return
            head += part
        line, rest = head.split(b'\r\n', 1)
        try:
            with socket.create_connection(('127.0.0.1', self.server.port)) as app:
                app.sendall(line + b'\r\nX-Forwarded-For: 100.64.1.2\r\nX-Forwarded-Proto: https\r\n' + rest)
                while part := app.recv(65536):
                    self.request.sendall(part)
        except OSError:
            pass


class RelayServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    request_queue_size = 128


BROWSER = os.environ.get('GAMEDEVHUB_BROWSER_TESTS') == '1'
PHONE = dict(viewport={'width': 411, 'height': 891}, device_scale_factor=2.6, is_mobile=True, has_touch=True)
# Anything a finger is meant to hit. A link inside a sentence is part of the text, and a row's own name opens the same thing as the row.
TARGETS = '''() => [...document.querySelectorAll('button,select,summary,input,a[href],[role=button]')].filter(node => {
  const box = node.getBoundingClientRect();
  if (!node.checkVisibility({visibilityProperty: true}) || !box.width || !box.height) return false;
  if (node.closest('.doc-markdown,code') || node.matches('input') && node.closest('label') || node.matches('svg *')) return false;
  if (node.matches('tr[data-action] .link')) return false;
  return box.height < 43.5 || box.width < 43.5;
}).map(node => `${node.tagName} ${node.id || node.className} "${node.textContent.trim().slice(0, 20)}" ${Math.round(node.getBoundingClientRect().width)}x${Math.round(node.getBoundingClientRect().height)}`)'''
# The page itself and every panel that scrolls up and down must not also move sideways.
SIDEWAYS = '''() => [document.scrollingElement, ...document.querySelectorAll('#panel,#tabs,#tabs .label,#detail-body,#toolbar,.popup')].filter(node => node.scrollWidth > node.clientWidth + 1)
  .map(node => `${node.id || node.tagName} ${node.scrollWidth} > ${node.clientWidth}`)'''


@unittest.skipUnless(BROWSER, 'set GAMEDEVHUB_BROWSER_TESTS=1 to drive a browser')
class TouchTests(PhoneCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from playwright.sync_api import sync_playwright
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch(channel='chromium', args=[f'--unsafely-treat-insecure-origin-as-secure=http://{NAME}'])
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        super().setUp()
        demo(self)
        self.settings.write(phone_access=True)
        self.running = serving(MapServer(0, self.settings))
        self.server = self.running.__enter__()
        self.addCleanup(self.running.__exit__, None, None, None)
        self.tailscale.write(serve=proxied((443, f'http://127.0.0.1:{self.server.server_port}')))
        self.server.door.ask()
        self.server.look_for_others()
        relay = RelayServer(('127.0.0.1', 0), Relay)
        relay.port = self.server.server_port
        self.relay = serving(relay)
        self.relay.__enter__()
        self.addCleanup(self.relay.__exit__, None, None, None)
        self.relay_port = relay.server_address[1]

    def open(self, address='/', **device):
        """The page as another device sees it: by its private name, handed on by Tailscale."""
        context = self.browser.new_context(**{**PHONE, 'locale': 'ko-KR', **device}, color_scheme='dark', proxy={'server': f'http://127.0.0.1:{self.relay_port}'})
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(15000)
        self.problems = []
        page.on('pageerror', lambda error: self.problems.append(str(error)))
        page.goto(f'http://{NAME}{address}')
        page.locator('#panel .today').wait_for()
        return page

    def fits(self, page, where):
        self.assertEqual(page.evaluate(SIDEWAYS), [], where)
        self.assertEqual(page.evaluate(TARGETS), [], where)

    def until(self, page, condition):
        """Playwright's own wait needs eval, which the page's security policy forbids."""
        end = time.monotonic() + 15
        while not page.evaluate(condition):
            self.assertLess(time.monotonic(), end, condition)
            page.wait_for_timeout(50)

    def test_every_view_fits_a_phone_and_can_be_tapped(self):
        for name, device in (('upright', {}), ('sideways', {'viewport': {'width': 891, 'height': 411}})):
            page = self.open(**device)
            self.fits(page, f'{name} overview')
            for tab in ('docs', 'units', 'taste'):
                page.locator(f'#tab-{tab}').tap()
                page.locator('#panel :is(.doc-cards,.unit-grid,.wall)').first.wait_for()
                self.fits(page, f'{name} {tab}')
            for title in ('코드 지도', '에이전트'):
                page.locator('#more-button').tap()
                self.fits(page, f'{name} more')
                page.locator('#more').get_by_text(title).tap()
                self.fits(page, f'{name} {title}')
            page.locator('#tab-docs').tap()
            page.locator('.doc-card[data-value$="M2_Journal.md"]').tap()
            page.locator('.doc-markdown').wait_for()
            self.fits(page, f'{name} document')
            page.go_back()
            page.locator('#settings').tap()
            self.fits(page, f'{name} settings')
        self.assertEqual(self.problems, [])

    def test_the_bar_is_shown_only_as_it_stays(self):
        bar = '''() => [...document.querySelectorAll('#tabs>button,#more-button')].filter(node => node.checkVisibility({visibilityProperty: true}))
          .map(node => (node.matches('[aria-selected=true],[data-on]') ? '*' : '')
            + [...node.querySelectorAll('.label,.short')].filter(word => word.checkVisibility()).map(word => word.textContent).join(' '))'''
        page = self.open()
        final = page.evaluate(bar)
        self.assertEqual(final, ['*오늘', '문서', '작업', '취향', '더보기'])
        held = []
        page.route('**/api/snapshot*', lambda route: held.append(route))
        # What this device saw last is drawn while the project is still being read, also for a view kept under More.
        for address, marked in (('', '*오늘'), ('#taste', '*취향'), ('#code', '*더보기')):
            page.goto('about:blank')
            page.goto(f'http://{NAME}/devhub/{address}')
            self.until(page, "!document.body.hasAttribute('data-starting')")
            self.assertEqual(page.evaluate(bar), [marked if marked[1:] == word.lstrip('*') else word.lstrip('*') for word in final], address)
        # A device that has not seen the project yet shows no entry rather than a wrong one.
        page.evaluate('localStorage.clear()')
        page.goto('about:blank')
        page.goto(f'http://{NAME}/devhub/')
        self.until(page, "!document.body.hasAttribute('data-starting')")
        self.assertEqual(page.evaluate(bar), [])
        page.unroute('**/api/snapshot*')
        for route in held[-1:]:
            route.continue_()
        page.locator('#panel .today').wait_for()
        self.assertEqual(page.evaluate(bar), final)
        self.assertEqual(self.problems, [])

    def test_every_language_fits_a_phone_and_a_pc(self):
        small = {'viewport': {'width': 390, 'height': 844}}
        desk = {'viewport': {'width': 1440, 'height': 900}, 'is_mobile': False, 'has_touch': False, 'device_scale_factor': 1}
        views = (('overview', 'Today', '今日', '今天'), ('docs', 'Design and plans', '企画と計画', '策划与计划'), ('units', 'Work', '作業', '工作'),
                 ('code', 'Code map', 'コードマップ', '代码地图'), ('agents', 'Agents', 'エージェント', '智能体'), ('taste', 'Taste', '好み', '偏好'))
        for index, (locale, tag) in enumerate((('en-GB', 'en'), ('ja-JP', 'ja'), ('zh-CN', 'zh-Hans')), 1):
            for device in (small, {'viewport': {'width': 1180, 'height': 820}}, desk):
                page = self.open(locale=locale, **device)
                self.assertEqual(page.evaluate('document.documentElement.lang'), tag)
                if device is small:
                    page.locator('#tab-docs').tap()
                    page.locator('[data-action=filters]').tap()
                for tab, *titles in views:
                    page.evaluate("tab => { location.hash = '#' + tab; }", tab)
                    self.until(page, f"document.getElementById('view-title').textContent === '{titles[index - 1]}'")
                    kinds = ('records', 'rules') if tab == 'taste' else ('',)
                    for kind in kinds:
                        if kind:
                            page.locator(f'[data-action=taste-kind][data-value={kind}]').click()
                        page.locator('#panel>*').first.wait_for()
                        self.assertEqual(page.evaluate(SIDEWAYS), [], f'{locale} {tab} {kind}')
                page.locator('#settings').click()
                self.assertEqual(page.evaluate(SIDEWAYS), [], f'{locale} settings')
                self.assertEqual(self.problems, [])

    def test_a_chosen_language_is_drawn_at_once_and_remembered(self):
        page = self.open()
        page.locator('#tab-docs').tap()
        page.locator('#settings').tap()
        page.evaluate('window.kept = true')
        page.locator('#language').select_option('ja')
        self.until(page, "document.getElementById('view-title').textContent === '企画と計画'")
        self.assertTrue(page.evaluate('window.kept'))
        self.assertIn('進めている計画', page.locator('.doc-cards').inner_text())
        self.assertEqual(page.evaluate("fetch(document.querySelector('link[rel=manifest]').href).then(answer => answer.json()).then(it => it.lang)"), 'ja')
        page.reload()
        self.until(page, "document.documentElement.lang === 'ja' && document.getElementById('view-title').textContent === '企画と計画'")
        page.locator('#settings').tap()
        page.locator('#language').select_option('')
        self.until(page, "document.documentElement.lang === 'ko'")
        self.assertEqual(self.problems, [])

    def test_back_closes_what_is_open_before_it_leaves_a_view(self):
        page = self.open()
        view = lambda: (page.evaluate('location.hash'), page.locator('#inspector').is_visible(), page.locator('[popover]:popover-open').count())
        page.locator('#tab-docs').tap()
        page.locator('#panel').evaluate('node => node.scrollTop = 120')
        page.locator('.doc-card[data-value$="M2_Journal.md"]').tap()
        page.locator('.doc-markdown').wait_for()
        page.locator('.doc-markdown').get_by_text('design/02_Journal.md').tap()
        self.until(page, "document.getElementById('detail-kind').textContent === '기획 · 초안'")
        page.go_back()
        self.until(page, "document.getElementById('detail-kind').textContent.startsWith('계획')")
        page.go_back()
        self.until(page, "document.getElementById('workspace').dataset.right === 'closed'")
        self.assertEqual(view(), ('#docs', False, 0))
        self.assertEqual(page.locator('#panel').evaluate('node => node.scrollTop'), 120)
        page.locator('#more-button').tap()
        page.go_back()
        self.until(page, "!document.querySelector('[popover]:popover-open')")
        self.assertEqual(view(), ('#docs', False, 0))
        page.locator('#more-button').tap()
        page.locator('#more').get_by_text('에이전트').tap()
        self.until(page, "location.hash === '#agents'")
        page.go_back()
        self.until(page, "location.hash === '#docs'")
        self.assertEqual(view(), ('#docs', False, 0))
        page.go_back()
        self.until(page, "location.hash === '#overview'")
        self.assertEqual(self.problems, [])

    def test_the_app_can_be_installed_and_says_so_when_the_pc_is_off(self):
        page = self.open()
        page.evaluate('navigator.serviceWorker.ready.then(() => true)')
        page.reload()
        tools = page.context.new_cdp_session(page)
        complaints = lambda: [error['errorId'] for error in tools.send('Page.getInstallabilityErrors')['installabilityErrors']]
        # The page names the manifest of its own language while it opens, and the browser then looks again.
        for _ in range(60):
            if 'manifest-location-changed' not in (found := complaints()):
                break
            page.wait_for_timeout(50)
        # A private window is the only complaint a test browser may have.
        self.assertEqual([name for name in found if name != 'in-incognito'], [])
        manifest = tools.send('Page.getAppManifest')
        self.assertEqual((manifest['errors'], json.loads(manifest['data'])['id']), ([], '/devhub/'))
        self.running.__exit__(None, None, None)
        page.reload()
        page.get_by_text('PC에 연결하지 못했습니다').wait_for()
        self.fits(page, 'offline')

    def test_a_link_from_the_other_hub_or_another_site_opens_the_installed_app(self):
        page = self.open()
        page.evaluate('navigator.serviceWorker.ready.then(() => true)')
        page.reload()
        self.until(page, 'Boolean(navigator.serviceWorker.controller)')
        for other in (f'http://{NAME}:8443/', 'http://another-site.example/'):
            page.route(other, lambda route: route.fulfill(content_type='text/html', body=f'<a href="http://{NAME}/devhub/">Dashboard</a>'))
            page.goto(other)
            page.get_by_text('Dashboard').tap()
            page.locator('#panel .today').wait_for()
        self.assertEqual(self.problems, [])

    def test_the_bar_is_only_away_while_the_keyboard_is_up(self):
        page = self.open()
        prepare = '''() => {
          window.covered = 0;
          Object.defineProperty(visualViewport, 'height', {get: () => innerHeight - window.covered, configurable: true});
        }'''
        page.evaluate(prepare)
        cover = lambda height, event='resize': page.evaluate(
            '([height, event]) => { window.covered = height; (event === "resize" ? visualViewport : window).dispatchEvent(new Event(event)); }', [height, event])
        there = lambda: self.until(page, '''(() => { const bar = document.querySelector('.library').getBoundingClientRect();
          return bar.height > 0 && Math.abs(bar.bottom - innerHeight) < 1; })()''')
        away = lambda: self.until(page, "document.querySelector('.library').offsetHeight === 0")
        page.locator('#tab-docs').tap()
        cover(336)
        page.wait_for_timeout(100)
        there()
        field = page.locator('#toolbar input').first
        field.focus()
        away()
        cover(0)  # Android's Back closes the keyboard and the field keeps the focus.
        there()
        cover(336)
        away()
        field.blur()
        there()
        field.focus()
        away()
        # Off to the asset hub with the field still focused, and back.
        hub = f'http://{NAME}:8443/'
        page.route(hub, lambda route: route.fulfill(content_type='text/html', body='Assets'))
        page.goto(hub)
        page.go_back()
        page.locator('#panel .doc-cards').wait_for()
        there()
        cover(0, 'pageshow')
        there()

    def test_the_asset_hubs_notifications_are_shown_with_the_way_to_their_switch(self):
        config = self.put('hub_config.json', {})
        self.trusted()
        address = f'https://{NAME}:8443'
        devices = {'available': True, 'key': 'public', 'devices': [{'paused': False}, {'paused': False}]}
        with self.hub(config, phone={'state': 'on', 'address': address, 'approved': address}, notifications=devices) as hub:
            for name, words, there in (('phone', '에셋 허브 알림: 기기 2대에서 켜짐', address), ('pc', '에셋 허브 알림: 기기 2대에서 켜짐', hub), ('off', '에셋 허브 알림: 꺼짐', hub)):
                if name == 'off':
                    devices['devices'].clear()
                place = there + '/assethub/#notifications'
                if name == 'phone':
                    self.tailscale.write(serve=proxied((443, f'http://127.0.0.1:{self.server.server_port}'), (8443, hub)))
                    self.server.look_for_others()
                    page = self.open()
                    self.fits(page, 'overview')
                else:  # The page as the PC itself opens it.
                    page = self.browser.new_context(locale='ko-KR', viewport={'width': 1280, 'height': 800}).new_page()
                    self.addCleanup(page.context.close)
                    page.on('pageerror', lambda error: self.problems.append(str(error)))
                    page.set_default_timeout(15000)
                    page.goto(f'http://127.0.0.1:{self.server.server_port}/')
                    page.locator('#panel .today').wait_for()
                page.locator('#settings').click()
                row = page.locator('#app-settings .hub-notices')
                row.wait_for()
                self.assertEqual((row.inner_text().strip(), row.get_attribute('href')), (words, place))
                self.fits(page, 'settings') if name == 'phone' else self.assertEqual(page.evaluate(SIDEWAYS), [])
                self.assertEqual(page.locator('iframe').count(), 0)
                page.keyboard.press('Escape')
                page.evaluate("location.hash = '#asset-hub'")
                link = page.locator('.tool-pane .hub-notices' if name == 'phone' else '#toolbar .icon-link[href$="#notifications"]')
                link.wait_for()
                self.assertEqual(link.get_attribute('href'), place)
                self.assertNotIn('false', page.locator('#tool').inner_text())
                self.assertEqual(self.problems, [])

    def test_a_hub_whose_page_leads_elsewhere_gets_no_link(self):
        config = self.put('hub_config.json', {})
        self.trusted()
        waits = dict(asset_id='horn', name='Horn', inbox_state='waiting', request_files=[])
        refused = {'url': None, 'page': None, 'embeddable': False}
        with self.hub(config, queue={'items': [waits]}, notifications={'available': True, 'key': 'public', 'devices': []}) as hub, patch.object(plugins, 'local_page', return_value=refused):
            page = self.browser.new_context(locale='ko-KR').new_page()
            self.addCleanup(page.context.close)
            problems = []
            page.on('pageerror', lambda error: problems.append(str(error)))
            page.set_default_timeout(15000)
            page.goto(f'http://127.0.0.1:{self.server.server_port}/')
            page.locator('#panel .review-card', has_text='Horn').click()
            page.get_by_text('이 화면에 넣을 수 없습니다').wait_for()
            self.assertEqual((page.locator(f'a[href*="{hub.rpartition(":")[2]}"], a[href*="null"], #tool a, iframe').count(), problems), (0, []))
            self.assertNotRegex(page.locator('#tool').inner_text(), 'false|null')

    def test_a_pc_window_keeps_its_layout(self):
        page = self.open(viewport={'width': 1280, 'height': 800}, is_mobile=False, has_touch=False, device_scale_factor=1)
        self.assertEqual(page.evaluate("[...document.querySelectorAll('.touch-only')].filter(node => node.checkVisibility()).length"), 0)
        self.assertLess(page.locator('#tab-docs').bounding_box()['height'], 40)
        self.assertFalse(page.locator('#inspector').is_visible())
        page.locator('#panel .tile').first.click()
        self.assertTrue(page.locator('#panel').is_visible() and page.locator('#inspector').is_visible())

    def test_the_address_is_also_a_code_for_the_camera(self):
        address = f'https://{NAME}:8443/devhub/'
        page = self.open()
        cells = page.evaluate('text => qrCode(text)', address)
        try:
            import cv2
            import numpy
        except ImportError:
            self.skipTest('needs OpenCV to read the code')
        for text in (address, 'a', 'x' * 60, 'x' * 130, 'x' * 200):
            cells = numpy.array(page.evaluate('text => qrCode(text)', text))
            picture = numpy.pad(numpy.where(cells, 0, 255).astype('uint8'), 4, constant_values=255).repeat(6, 0).repeat(6, 1)
            self.assertEqual(cv2.QRCodeDetector().detectAndDecode(picture)[0], text)


if __name__ == '__main__':
    unittest.main()
