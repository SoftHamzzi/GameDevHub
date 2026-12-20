"""Serve the Project Director Map on the local machine only."""

import argparse
from hashlib import sha256
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import threading
import time
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import ProxyHandler, build_opener
import webbrowser

sys.dont_write_bytecode = True
from snapshot import CODE_SUFFIXES, ROOT, json_object, snapshot, source_directory

LOOPBACK = '127.0.0.1'
PORT = 4174
STATIC = Path(__file__).resolve().with_name('static')
MAX_DOC = 2 * 1024 * 1024
APP_ID = 'gamedevhub-map'
ASSETS = {'/': ('index.html', 'text/html'), '/app.css': ('app.css', 'text/css'),
          '/app.js': ('app.js', 'text/javascript'), '/favicon.svg': ('favicon.svg', 'image/svg+xml')}


def allowed_path(path, source):
    parts = path.parts
    extension = path.suffix.lower()
    if extension == '.md':
        return (parts[:1] == ('DOCS',) or parts[:2] in {('.omp', 'agents'), ('.claude', 'agents')}
                or parts[:3] == ('.hub', 'mixdog', 'agents')
                or path.as_posix() in {'.omp/AGENTS.md', 'AGENTS.md', 'CLAUDE.md'})
    if extension == '.toml':
        return parts[:2] == ('.codex', 'agents')
    return extension in CODE_SUFFIXES and path.is_relative_to(source) and not any(p.startswith('.') for p in parts)


def resolve_doc(root, value):
    if (not isinstance(value, str) or not value or len(value) > 1024
            or re.search(r'[\\:\x00-\x1f]', value)
            or any(not part or part.endswith((' ', '.')) or part in ('.', '..') for part in value.split('/'))):
        raise PermissionError
    relative = PurePosixPath(value)
    path = root.joinpath(*relative.parts).resolve()
    source = PurePosixPath(source_directory(root).relative_to(root).as_posix())
    if not allowed_path(relative, source) or not path.is_relative_to(root) or not allowed_path(path.relative_to(root), source):
        raise PermissionError
    if not path.is_file():
        raise FileNotFoundError
    return path


class MapServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=PORT, root=ROOT):
        self.root = Path(root).resolve()
        self.cache_lock = threading.Lock()
        self.cached = None
        self.cached_until = 0.0
        super().__init__((LOOPBACK, port), MapHandler)

    def snapshot_payload(self, refresh=False):
        with self.cache_lock:
            if refresh or time.monotonic() >= self.cached_until or self.cached is None:
                self.cached = json_bytes(snapshot(self.root))
                self.cached_until = time.monotonic() + 1.0
            return self.cached


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


class MapHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Auto-refresh is intentionally quiet.

    def send_body(self, data, content_type, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header('Content-Type', content_type + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; "
                         "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def reply(self, data, status=HTTPStatus.OK):
        self.send_body(json_bytes(data), 'application/json', status)

    def reject(self, status, message):
        self.reply({'error': message}, status)

    def local_request(self):
        host = f'{LOOPBACK}:{self.server.server_port}'
        origin = self.headers.get('Origin')
        if (self.headers.get('Host') != host or (origin and origin != 'http://' + host)
                or self.headers.get('Sec-Fetch-Site') == 'cross-site'):
            self.reject(HTTPStatus.FORBIDDEN, '이 주소에서는 지도에 접근할 수 없습니다.')
            return False
        return True

    def doc(self, value):
        try:
            return resolve_doc(self.server.root, value)
        except (PermissionError, ValueError, RuntimeError):
            self.reject(HTTPStatus.FORBIDDEN, '이 경로는 미리보기 대상이 아닙니다.')
        except FileNotFoundError:
            self.reject(HTTPStatus.NOT_FOUND, '파일을 찾지 못했습니다.')
        except OSError:
            self.reject(HTTPStatus.FORBIDDEN, '파일을 읽을 수 없습니다.')
        return None

    def map_data(self, *, refresh=False):
        try:
            payload = self.server.snapshot_payload(refresh=refresh)
        except OSError:
            self.reject(HTTPStatus.SERVICE_UNAVAILABLE, '저장소를 읽지 못했습니다. 잠시 뒤 새로고침해 주세요.')
            return
        self.send_body(payload, 'application/json')

    def do_GET(self):
        if not self.local_request():
            return
        request = urlsplit(self.path)
        route = request.path
        if route in ASSETS:
            filename, content_type = ASSETS[route]
            self.send_body((STATIC / filename).read_bytes(), content_type)
        elif route == '/api/health':
            self.reply({'app': APP_ID, 'project': project_key(self.server.root)})
        elif route == '/api/snapshot':
            self.map_data()
        elif route == '/api/doc':
            params = parse_qs(request.query, keep_blank_values=True)
            values = params.get('path', [])
            path = self.doc(values[0] if len(values) == 1 else None)
            if path is None:
                return
            try:
                with path.open('rb') as handle:
                    data = handle.read(MAX_DOC + 1)
            except OSError:
                self.reject(HTTPStatus.NOT_FOUND, '파일을 읽지 못했습니다.')
                return
            if len(data) > MAX_DOC:
                self.reject(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, '미리보기에는 파일이 너무 큽니다.')
            else:
                self.reply(dict(path=values[0], text=data.decode('utf-8-sig', errors='replace'),
                                format='markdown' if path.suffix.lower() == '.md' else 'code'))
        else:
            self.reject(HTTPStatus.NOT_FOUND, '이 주소를 찾지 못했습니다.')

    def do_POST(self):
        if not self.local_request():
            return
        route = urlsplit(self.path).path
        if route == '/api/refresh':
            self.map_data(refresh=True)
        elif route == '/api/open-file':
            self.open_file()
        else:
            self.reject(HTTPStatus.NOT_FOUND, '이 주소를 찾지 못했습니다.')

    def open_file(self):
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 4096 or self.headers.get_content_type() != 'application/json':
                raise ValueError
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or set(body) != {'path'}:
                raise ValueError
        except ValueError:
            self.reject(HTTPStatus.BAD_REQUEST, '파일 경로가 필요합니다.')
            return
        path = self.doc(body['path'])
        if path is None:
            return
        executable = shutil.which('tern.com') or shutil.which('tern')
        if executable is None:
            self.reject(HTTPStatus.SERVICE_UNAVAILABLE, 'Tern 실행 파일을 찾지 못했습니다.')
            return
        try:
            subprocess.run([executable, 'open', '--tab', str(path)], cwd=self.server.root,
                           stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=8)
        except (OSError, subprocess.SubprocessError):
            self.reject(HTTPStatus.BAD_GATEWAY, 'Tern에서 파일을 열지 못했습니다.')
        else:
            self.reply({'ok': True})


def project_key(root):
    return sha256(os.fsencode(root)).hexdigest()[:24]


def ensure_server(port, root):
    url = f'http://{LOOPBACK}:{port}'
    opener = build_opener(ProxyHandler({}))

    def healthy():
        try:
            with opener.open(url + '/api/health', timeout=0.4) as response:
                return json.loads(response.read(256)) == {'app': APP_ID, 'project': project_key(root)}
        except (OSError, URLError, ValueError, AttributeError):
            return False

    if not healthy():
        # A second click may race startup; the bound server's health check decides success.
        if sys.platform == 'win32':
            flags = {'creationflags': subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
        else:
            flags = {'start_new_session': True}
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--no-open', '--port', str(port),
                          '--project', str(root)], cwd=root, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **flags)
        for _ in range(30):
            if healthy():
                break
            time.sleep(0.1)
        else:
            sys.exit('지도 서버를 열지 못했습니다. 같은 포트를 다른 프로그램이 쓰는지 확인해 주세요.')
    return url


def open_asset_hub(root, *, pane=None, external=False):
    settings = json_object(root / '.hub/project-map.json')
    script = Path(settings.get('asset_server', ''))
    config = (root / settings.get('asset_config', '')).resolve()
    if not script.is_absolute() or not script.is_file() or not config.is_relative_to(root) or not config.is_file():
        sys.exit('GameAssetHub is not installed for this project. Run GameDevHub setup first.')
    argv = [sys.executable, str(script), '--config', str(config), '--port', '0']
    if external:
        flags = {'creationflags': subprocess.DETACHED_PROCESS} if sys.platform == 'win32' else {'start_new_session': True}
        subprocess.Popen(argv, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, **flags)
        return
    # Read the actual bound port, not a well-known port possibly owned by another project.
    process = subprocess.Popen([*argv, '--no-browser'], cwd=root, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf-8',
                               errors='replace', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    ready = threading.Event()
    urls = []
    def read_output():
        for line in process.stdout:
            if not ready.is_set() and (match := re.search(r'http://127\.0\.0\.1:\d+\s*$', line)):
                urls.append(match[0].strip())
                ready.set()
        ready.set()

    threading.Thread(target=read_output, daemon=True).start()
    if not ready.wait(8) or not urls:
        process.terminate()
        process.wait()
        sys.exit('GameAssetHub did not report a listening address.')
    try:
        opener = build_opener(ProxyHandler({}))
        with opener.open(urls[0] + '/api/folder', timeout=2) as response:
            data = json.load(response)
            if response.status != 200 or not isinstance(data, dict) or not {'breadcrumbs', 'folders'} <= data.keys():
                sys.exit('GameAssetHub did not return a folder listing.')
        open_url_in_tern(urls[0], pane=pane, how='over')
    except (OSError, ValueError, SystemExit) as exc:
        process.terminate()
        process.wait()
        sys.exit(str(exc))


def open_url_in_tern(url, pane=None, how='over'):
    executable = shutil.which('tern.com') or shutil.which('tern')
    if executable is None:
        sys.exit('Tern 실행 파일을 찾지 못했습니다.')
    env = {**os.environ}
    if pane is not None:
        env['TERN_PANE'] = str(pane)

    def call(operation):
        result = subprocess.run([executable, 'browser', json.dumps(operation, separators=(',', ':')), '--timeout', '7'],
                                env=env, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=9)
        return json.loads(result.stdout)['ok']

    try:
        req = {'op': 'open', 'url': url, 'how': how}
        if pane is not None:
            req['owner'] = pane
        browser = call(req)
        call({'op': 'release', 'block': browser['block']})
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        sys.exit('Tern 브라우저에서 화면을 열지 못했습니다.')


def open_in_tern(port, pane, root):
    open_url_in_tern(ensure_server(port, root), pane=pane, how='over')


def open_external_url(url):
    if sys.platform == 'win32':
        # cmd receives only a fixed loopback URL and the validated integer port, never a repo path or UI text.
        subprocess.run(f'cmd.exe /d /c start "" {url}', check=True, timeout=4,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif not webbrowser.open(url):
        sys.exit('기본 브라우저를 열지 못했습니다.')


def open_from_plugin(port, root):
    open_external_url(ensure_server(port, root))


def main():
    parser = argparse.ArgumentParser(description='Show the local GameDevHub ProjectMap.')
    parser.add_argument('--project', type=Path, default=ROOT, help='project repository root')
    parser.add_argument('--port', type=int, default=PORT, help='지도 서버 포트')
    parser.add_argument('--no-open', action='store_true', help='브라우저를 열지 않음')
    launch = parser.add_mutually_exclusive_group()
    launch.add_argument('--tern-pane', type=int, help=argparse.SUPPRESS)
    launch.add_argument('--browser', action='store_true', help=argparse.SUPPRESS)
    launch.add_argument('--asset-hub', action='store_true', help='에셋 매니저를 기본 브라우저에서 열기')
    launch.add_argument('--tern-asset-hub', nargs='?', const=0, type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535 or (args.port == 0 and (args.browser or args.tern_pane is not None)):
        parser.error('port must be 0–65535 (fixed nonzero port for Tern launch)')
    root = args.project.resolve()
    if not root.is_dir():
        parser.error('--project must be an existing directory')
    if args.browser:
        open_from_plugin(args.port, root)
        return
    if args.asset_hub:
        open_asset_hub(root, external=True)
        return
    if args.tern_asset_hub is not None:
        pane = args.tern_asset_hub if args.tern_asset_hub > 0 else None
        open_asset_hub(root, pane=pane)
        return
    if args.tern_pane is not None:
        if args.tern_pane <= 0:
            parser.error('Tern 블록 번호는 양수여야 합니다.')
        open_in_tern(args.port, args.tern_pane, root)
        return
    with MapServer(args.port, root) as server:
        address = f'http://{LOOPBACK}:{server.server_port}'
        print(f'ProjectMap: {address}', flush=True)
        if not args.no_open:
            threading.Thread(target=webbrowser.open, args=(address,), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
