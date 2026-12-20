import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from server import APP_ID, MapServer, resolve_doc
from snapshot import checklist, snapshot


class ProjectMapTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)

    def put(self, name, text):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
        return path

    def test_generic_nested_unreal_project_and_claude_roles(self):
        self.put('Game/Observatory.uproject', '{}')
        self.put('Game/Source/Sky/Hub.h', 'struct Hub {};\n')
        self.put('Game/Source/Weather/Forecast.cpp', '#include "Hub.h"\n')
        self.put('DOCS/design/Loop.md', '# Explore the observatory\n')
        self.put('DOCS/plan/P1_Scan.md', '# Scan a star\n\n## 확인표\n\n| 항목 | 결과 |\n|---|---|\n| P1-01 | 통과 |\n')
        self.put('DOCS/STATUS.md', '# Status\n\n- [Plan](plan/P1_Scan.md)\n')
        self.put('.claude/agents/ue-qa.md', '---\nname: ue-qa\ntools: Read, Grep\n---\nRecord test evidence.\n')
        data = snapshot(self.project)
        self.assertEqual(data['project'], 'Observatory')
        self.assertEqual(data['agents']['nodes'][1]['id'], 'ue-qa')
        self.assertEqual(data['design_plan']['design'][0]['path'], 'DOCS/design/Loop.md')
        self.assertEqual(data['design_plan']['plans'][0]['path'], 'DOCS/plan/P1_Scan.md')
        self.assertEqual(data['code_arch']['hubs'][0]['path'], 'Game/Source/Sky/Hub.h')
        self.assertEqual(data['code_arch']['hubs'][0]['count'], 1)
        self.assertEqual(data['code_arch']['edges'], [{'source': 'Weather', 'target': 'Sky', 'count': 1}])

    def test_checklist_accepts_both_supported_result_vocabularies(self):
        body = """| ID | Result |
| --- | --- |
| OBS-01 | PASS |
| OBS-02 | HUMAN REVIEW |

| 항목 | 결과 |
| --- | --- |
| OBS-03 | 미확인 |
"""
        self.assertEqual(checklist(body), {'pass': 1, 'fail': 0, 'unverified': 1, 'human': 1, 'blank': 0, 'other': 0})

    def test_godot_code_and_build_output_exclusion(self):
        self.put('project.godot', '[application]\nconfig/name="Night Observatory"\n')
        self.put('Orbit.gd', 'extends Node\n')
        self.put('.godot/imported/Generated.gd', 'ignored\n')
        data = snapshot(self.project)
        self.assertEqual(data['project'], 'Night Observatory')
        self.assertEqual(data['code_arch']['totals']['loc'], 1)
        self.assertEqual(resolve_doc(self.project, 'Orbit.gd'), self.project / 'Orbit.gd')
        with self.assertRaises(PermissionError):
            resolve_doc(self.project, '.godot/imported/Generated.gd')

    def test_compiler_dependencies_are_preferred_to_text_estimate(self):
        self.put('Demo.uproject', '{}')
        self.put('Source/Use.cpp', '#include "A.h"\n')
        self.put('Source/A.h', 'struct A {};')
        self.put('Source/B.h', 'struct B {};')
        record = {'Data': {'Source': 'Source/Use.cpp', 'Includes': ['Source/B.h']}}
        self.put('Intermediate/Build/Example/Development/Module/Use.cpp.dep.json', json.dumps(record))
        code = snapshot(self.project)['code_arch']
        self.assertEqual(code['fan_in_source'], 'compiler')
        self.assertEqual([h['name'] for h in code['hubs']], ['B.h'])

    def test_asset_hub_uses_folder_listing_before_opening_over_the_pane(self):
        import subprocess
        import server
        self.put('tools/GameAssetHub/config.json', '{}')
        stub = self.put('tools/GameAssetHub/server.py', r"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/api/folder':
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({'breadcrumbs': [], 'folders': []}).encode('utf-8'))

with HTTPServer(('127.0.0.1', 0), Handler) as server:
    print(f'Test asset browser: http://127.0.0.1:{server.server_port}', flush=True)
    server.handle_request()
""")
        self.put('.hub/project-map.json', json.dumps({
            'asset_server': stub.as_posix(), 'asset_config': 'tools/GameAssetHub/config.json',
        }))
        launched = []
        popen = subprocess.Popen

        def launch(*args, **kwargs):
            process = popen(*args, **kwargs)
            launched.append(process)
            return process

        with patch.object(server, 'open_url_in_tern') as open_browser, \
                patch.object(server.subprocess, 'Popen', side_effect=launch):
            server.open_asset_hub(self.project, pane=7)
            args, kwargs = open_browser.call_args
            self.assertRegex(args[0], r'^http://127\.0\.0\.1:\d+$')
            self.assertEqual(kwargs, {'pane': 7, 'how': 'over'})
            with launched[0] as process:
                self.assertEqual(process.wait(timeout=3), 0)

    def test_http_preview_host_restrictions_and_project_identity(self):
        self.put('DOCS/design/Loop.md', '# Play loop\n')
        self.put('.env', 'not a preview')
        with MapServer(0, self.project) as server:
            worker = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
            worker.start()
            try:
                def fetch(route, host=None):
                    with_connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
                    try:
                        with_connection.request('GET', route, headers={'Host': host} if host else {})
                        response = with_connection.getresponse()
                        return response.status, json.loads(response.read())
                    finally:
                        with_connection.close()
                status, health = fetch('/api/health')
                self.assertEqual(status, 200)
                self.assertEqual(health['app'], APP_ID)
                self.assertTrue(health['project'])
                status, doc = fetch('/api/doc?' + urlencode({'path': 'DOCS/design/Loop.md'}))
                self.assertEqual((status, doc['text']), (200, '# Play loop\n'))
                self.assertEqual(fetch('/api/doc?path=DOCS%2F..%2F.env')[0], 403)
                self.assertEqual(fetch('/api/health', 'untrusted.invalid')[0], 403)
            finally:
                server.shutdown()
                worker.join()


if __name__ == '__main__':
    unittest.main()
