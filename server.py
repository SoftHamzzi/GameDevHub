"""Serve the dashboard on this computer only. Phone access is a choice the person makes in the settings."""

import argparse
from concurrent.futures import Future, ThreadPoolExecutor
import gzip
from hashlib import sha256
from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import ProxyHandler, Request, build_opener
import webbrowser

try:
    from PIL import Image, ImageOps
except ImportError:  # Optional: without it phones get the original picture files.
    Image = None

sys.dont_write_bytecode = True
from hub_i18n import LOCALES, Told, msg, say, supported, table
import phone
from project import ConfigError, Settings, load_project, project_key
from snapshot import CODE_SUFFIXES, snapshot

LOOPBACK = '127.0.0.1'
PORT = 4174
HERE = Path(__file__).resolve().parent
STATIC = HERE / 'static'
MAX_DOC = 2 * 1024 * 1024
APP_ID = 'gamedevhub'
# Tells a server started from an older copy or another folder apart from this one.
BUILD = sha256(b'\0'.join([str(HERE).encode('utf-8', 'surrogatepass'),
                           *((HERE / name).read_bytes() for name in ('hub_i18n.py', 'phone.py', 'project.py', 'snapshot.py', 'server.py'))])).hexdigest()[:16]
ASSET_PORTS = range(8765, 8773)  # GameAssetHub starts at 8765 and moves up when a port is taken.
HUB_APP_PATH = '/assethub/'  # Where its installed app lives.
MEDIA_TYPES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.gif': 'image/gif', '.bmp': 'image/bmp',
               '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.flac': 'audio/flac', '.m4a': 'audio/mp4'}
# Android tells installed web apps on one computer apart by path, not by port, so the installed app lives below its own.
APP_PATH = '/devhub/'
ASSETS = {APP_PATH: ('index.html', 'text/html'), '/app.css': ('app.css', 'text/css'),
          '/touch.css': ('touch.css', 'text/css'), '/app.js': ('app.js', 'text/javascript'), '/i18n.js': ('i18n.js', 'text/javascript'),
          '/gestures.js': ('gestures.js', 'text/javascript'), '/qr.js': ('qr.js', 'text/javascript'), '/favicon.svg': ('favicon.svg', 'image/svg+xml'),
          **{f'/locales/{language}.json': (f'locales/{language}.json', 'application/json') for language in LOCALES},
          **{f'/{name}.png': (f'{name}.png', 'image/png') for name in ('icon-192', 'icon-512', 'icon-maskable', 'apple-touch-icon')}}
OFFLINE_WORDS = ('title', 'text', 'step_pc', 'step_hub', 'step_tailscale', 'running_title', 'running_text', 'off_title', 'off_text', 'again')
PICTURE_WIDTHS = ('320', '1440')
THIS_PC = (LOOPBACK, 'localhost')
MAX_BODY = 16384
MAX_REQUESTS = 64  # At once. A browser opens about six connections for each page.
PATIENCE = 20  # Seconds for a whole request to arrive, and for each piece of the answer to be taken.
BACKGROUND = {'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL,
              **({'creationflags': subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
                 if sys.platform == 'win32' else {'start_new_session': True})}


class ToolError(Told, RuntimeError):
    """A program this dashboard starts did not do its part."""


def allowed_path(path, project):
    extension, name = path.suffix.lower(), path.as_posix()
    if extension == '.md':
        return (name in (project.status, project.roadmap, project.lead)
                or any(path.is_relative_to(folder) for folder in (project.docs, project.design, project.plans, project.agents)))
    if extension == '.toml':
        return path.is_relative_to(project.agents)
    return (extension in CODE_SUFFIXES and any(path.is_relative_to(folder) for folder in project.code)
            and not any(part.startswith('.') for part in path.parts))


def resolve_doc(project, value):
    if (not isinstance(value, str) or not value or len(value) > 1024
            or re.search(r'[\\:\x00-\x1f]', value)
            or any(not part or part.endswith((' ', '.')) or part in ('.', '..') for part in value.split('/'))):
        raise PermissionError
    relative = PurePosixPath(value)
    path = project.root.joinpath(*relative.parts).resolve()
    if (not allowed_path(relative, project) or not path.is_relative_to(project.root)
            or not allowed_path(PurePosixPath(path.relative_to(project.root).as_posix()), project)):
        raise PermissionError
    if not path.is_file():
        raise FileNotFoundError
    return path


def refusal(message, accepted_languages):
    """A page of its own for a visit that gets no dashboard. It has no style: a refused address gets no other file either."""
    language = supported(name.split(';')[0].strip() for name in accepted_languages.split(','))
    return (f'<!doctype html><html lang="{language}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<meta name="color-scheme" content="light dark"><title>GameDevHub</title></head><body><h1>GameDevHub</h1>'
            f'<p>{escape(say(message, language))}</p><p><a href="/">{escape(say(msg("open_home"), language))}</a></p></body></html>').encode('utf-8')


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def page_version():
    """Changes when any file of the page does, so an app that stayed open for days can notice an update."""
    return sha256('|'.join(str(path.stat().st_mtime_ns) for path in sorted(STATIC.rglob('*')) if path.is_file()).encode()).hexdigest()[:16]


def manifest(language):
    """What the installed app says about itself. Its name is the same everywhere."""
    language = language if language in LOCALES else 'en'
    return {**json.loads((STATIC / 'manifest.webmanifest').read_text(encoding='utf-8')),
            'lang': language, 'description': table(language)['app_description']}


def service_worker():
    """It answers while this server cannot, so it carries its words in every language."""
    words = {language: {name: table(language)[f'offline_{name}'] for name in OFFLINE_WORDS} for language in LOCALES}
    return (STATIC / 'sw.js').read_bytes().replace(b'__WORDS__', json_bytes(words))


def problem(error):
    """What to tell the page: a message of ours, or the system's own words."""
    return error.message if isinstance(error, Told) else str(error)


def small_picture(path, width):
    """The picture no wider than asked, or None when the original is the better answer."""
    if Image is None or path.stat().st_size < 60_000:
        return None
    try:
        with Image.open(path) as picture:
            if getattr(picture, 'is_animated', False):
                return None
            picture.draft('RGB', (width, width * 4))
            picture = ImageOps.exif_transpose(picture)
            clear = picture.mode in ('LA', 'PA') or 'transparency' in picture.info or picture.mode == 'RGBA' and picture.getextrema()[3][0] < 255
            picture = picture.convert('RGBA' if clear else 'RGB')
            picture.thumbnail((width, width * 4))
            kind, output = 'webp' if clear else 'jpeg', io.BytesIO()
            picture.save(output, kind, quality=82)
    except (OSError, ValueError, Image.DecompressionBombError):
        return None
    return output.getvalue(), f'image/{kind}'


class Incoming(io.RawIOBase):
    """What the other side sends. The whole request has one deadline, so sending it a little at a time wins nothing."""

    def __init__(self, connection):
        self.connection = connection
        self.until = time.monotonic() + PATIENCE

    def readable(self):
        return True

    def readinto(self, buffer):
        left = self.until - time.monotonic()
        if left <= 0:
            raise TimeoutError
        self.connection.settimeout(left)
        return self.connection.recv_into(buffer)


class MapServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = sys.platform != 'win32'  # On Windows it would let two servers share one port.

    def __init__(self, port=PORT, settings=None):
        self.settings = settings or Settings()
        self.settings_lock = threading.Lock()
        self.hub_lock = threading.Lock()
        self.phone_lock = threading.Lock()
        self.cache_lock = threading.Lock()
        self.picture_lock = threading.Lock()
        self.scans = {}
        self.cache = {}
        self.taste_media = {}
        self.pictures = {}
        self.scanning = threading.BoundedSemaphore(2)
        self.decoding = threading.BoundedSemaphore(2)
        self.room = threading.BoundedSemaphore(MAX_REQUESTS)
        super().__init__((LOOPBACK, port), MapHandler)
        self.door = phone.Door(self.server_port)

    def process_request(self, request, client_address):
        if not self.room.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.room.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.room.release()

    def lets_in(self, headers):
        """Whether a request that was passed on comes from the owner's own device, through a private address of this app."""
        return (self.settings.read()['phone_access'] and phone.from_own_device(headers)
                and self.door.private(f"https://{headers.get('Host', '').lower()}"))

    def snapshot_payload(self, project, refresh=False, since=None):
        """The page's data, or only its time when the reader already has the rest."""
        asked = time.perf_counter()  # monotonic() moves in 16 ms steps on Windows, too coarse to order two reads.
        with self.cache_lock:
            scan = self.scans.setdefault(project.key, threading.Lock())
        with scan:  # Only this project's readers wait for its files.
            payload, unchanged, version, started, until = self.cache.get(project.key, (None, None, None, 0.0, 0.0))
            if payload is None or (started < asked if refresh else time.perf_counter() >= until):
                with self.scanning:
                    started = time.perf_counter()
                    data = snapshot(project)
                read = {'generated_at': data.pop('generated_at')}
                version = sha256(json_bytes(data)).hexdigest()[:16]
                payload, unchanged = json_bytes({**data, **read, 'version': version}), json_bytes({**read, 'version': version, 'unchanged': True})
                self.cache[project.key] = payload, unchanged, version, started, time.perf_counter() + 1.0
            return unchanged if since == version else payload

    def picture(self, path, width):
        """A small copy for a slow connection. The most recent ones stay in memory; whoever asks for one being made waits for it."""
        key = path, path.stat().st_mtime_ns, width
        with self.picture_lock:
            made = self.pictures.get(key)
            mine = made is None
            if mine:
                made = self.pictures[key] = Future()
                if len(self.pictures) > 200:
                    del self.pictures[next(iter(self.pictures))]
        if mine:
            try:
                with self.decoding:
                    made.set_result(small_picture(path, width))
            except BaseException as error:
                with self.picture_lock:
                    self.pictures.pop(key, None)
                made.set_exception(error)
        return made.result()

    def phone_state(self):
        settings = self.settings.read()
        return {**phone.look(self.server_port, settings['phone_port']), 'access': settings['phone_access']}

    def set_phone(self, on):
        with self.phone_lock:
            if on:
                added = phone.turn_on(self.server_port)
                self.keep(phone_access=True, **({} if added is None else {'phone_port': added}))
            else:
                # Other devices are kept out first, whatever Tailscale says about its part.
                self.keep(phone_access=False)
                if added := self.settings.read()['phone_port']:
                    phone.turn_off(self.server_port, added)
                    self.keep(phone_port=None)

    def keep(self, **changes):
        with self.settings_lock:
            self.settings.write(**changes)

    def taste_view(self, project):
        """Everything the taste tool shows. Its pictures and sounds are served by a name made here, never by a path from the page."""
        try:
            view = json.loads(run_taste(project, 'view'))
            items = [item for record in view['records'] for item in record['media']]
            files = {}
            for item in items:
                path = Path(item['path'])
                if path.suffix.lower() in MEDIA_TYPES and path.is_file():
                    item['file'] = sha256(f'{path}|{path.stat().st_mtime_ns}'.encode('utf-8', 'surrogatepass')).hexdigest()[:24]
                    files[item['file']] = path
        except (ValueError, KeyError, TypeError) as error:
            raise ToolError(msg('taste_tool_unclear')) from error
        self.taste_media[project.key] = files
        return view

    def project_list(self):
        rows = []
        for folder in self.settings.read()['projects']:
            row = dict(key=project_key(folder), path=folder, name=Path(folder).name)
            try:
                row['name'] = load_project(folder).name
            except (ConfigError, OSError) as error:
                row['error'] = problem(error)
            rows.append(row)
        return rows


class MapHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Auto-refresh is intentionally quiet.

    def setup(self):
        super().setup()
        self.rfile = io.BufferedReader(Incoming(self.connection))

    def send_body(self, data, content_type, status=HTTPStatus.OK, cache='no-store'):
        media = content_type.startswith(('image/', 'audio/'))
        packed = (not media and len(data) > 1400 and not self.on_this_pc
                  and 'gzip' in self.headers.get('Accept-Encoding', ''))
        if packed:
            data = gzip.compress(data, 5)
        self.send_response(status)
        self.send_header('Content-Type', content_type + ('' if media else '; charset=utf-8'))
        if packed:
            self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', cache)
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; "
                         f"frame-src {' '.join(f'http://{name}:*' for name in THIS_PC)}; "
                         "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.connection.settimeout(PATIENCE)
        try:
            self.end_headers()
            for start in range(0, len(data), 65536):  # A slow phone gets the time for each piece, not for the whole file.
                self.wfile.write(memoryview(data)[start:start + 65536])
        except ConnectionError:  # The page was closed or its connection dropped before the answer was ready.
            self.close_connection = True

    def reply(self, data, status=HTTPStatus.OK):
        self.send_body(json_bytes(data), 'application/json', status)

    def reject(self, status, message):
        if self.command == 'GET' and not urlsplit(self.path).path.startswith('/api/') and 'text/html' in self.headers.get('Accept', ''):
            self.send_body(refusal(message, self.headers.get('Accept-Language', '')), 'text/html', status)
        else:
            self.reply({'error': message}, status)

    @property
    def on_this_pc(self):
        # Tailscale passes on whatever Host another device wrote, but always says for whom it asks.
        return self.headers.get('Host', '').lower().partition(':')[0] in THIS_PC and not phone.forwarded(self.headers)

    def accepted(self, route):
        host = self.headers.get('Host', '')
        origin = self.headers.get('Origin')
        # Following a link from another page is fine; another page reading or changing data is not.
        # An installed app's service worker passes a page visit on as 'empty'; no script can ask for 'navigate' itself.
        followed_link = (self.command == 'GET' and not route.startswith('/api/')
                         and self.headers.get('Sec-Fetch-Mode') == 'navigate' and self.headers.get('Sec-Fetch-Dest') in ('document', 'empty'))
        if (not self.on_this_pc and not self.server.lets_in(self.headers)
                or origin and origin not in (f'http://{host}', f'https://{host}')
                or self.headers.get('Sec-Fetch-Site') == 'cross-site' and not followed_link):
            self.reject(HTTPStatus.FORBIDDEN, msg('address_refused'))
            return False
        return True

    def project(self, params):
        folder = self.server.settings.folder(params.get('project', [None])[0])
        if folder is None:
            self.reject(HTTPStatus.NOT_FOUND, msg('project_not_listed'))
            return None
        try:
            return load_project(folder)
        except ConfigError as error:
            self.reject(HTTPStatus.UNPROCESSABLE_ENTITY, error.message)
        except OSError:
            self.reject(HTTPStatus.SERVICE_UNAVAILABLE, msg('project_unreadable'))
        return None

    def doc(self, project, value):
        try:
            return resolve_doc(project, value)
        except (PermissionError, ValueError, RuntimeError):
            self.reject(HTTPStatus.FORBIDDEN, msg('not_previewable'))
        except FileNotFoundError:
            self.reject(HTTPStatus.NOT_FOUND, msg('file_not_found'))
        except OSError:
            self.reject(HTTPStatus.FORBIDDEN, msg('file_unreadable'))
        return None

    def map_data(self, project, *, refresh=False, since=None):
        try:
            payload = self.server.snapshot_payload(project, refresh=refresh, since=since)
        except OSError:
            self.reject(HTTPStatus.SERVICE_UNAVAILABLE, msg('project_unreadable'))
            return
        self.send_body(payload, 'application/json')

    def do_GET(self):
        request = urlsplit(self.path)
        route, params = request.path, parse_qs(request.query, keep_blank_values=True)
        if not self.accepted(route):
            return
        if route == '/':
            self.send_response(HTTPStatus.FOUND)
            self.send_header('Location', APP_PATH + (f'?{request.query}' if request.query else ''))
            self.send_header('Content-Length', '0')
            self.end_headers()
        elif route in ASSETS:
            filename, content_type = ASSETS[route]
            self.send_body((STATIC / filename).read_bytes(), content_type)
        elif route == '/manifest.webmanifest':
            self.send_body(json_bytes(manifest(params.get('lang', [''])[0])), 'application/manifest+json')
        elif route == '/sw.js':
            self.send_body(service_worker(), 'text/javascript')
        elif route == '/api/health':
            self.reply({'app': APP_ID, 'build': BUILD, 'page': page_version()})
        elif route == '/api/projects':
            self.projects()
        elif route == '/api/phone':
            self.reply({'this_pc': True, **self.server.phone_state()} if self.on_this_pc else {'this_pc': False})
        elif route not in ('/api/snapshot', '/api/tool', '/api/doc', '/api/taste', '/api/taste/media'):
            self.reject(HTTPStatus.NOT_FOUND, msg('address_unknown'))
        elif project := self.project(params):
            if route == '/api/snapshot':
                self.map_data(project, since=params.get('since', [None])[0])
            elif route == '/api/tool':
                self.tool(project, params.get('id', [''])[0])
            elif route == '/api/taste':
                self.taste(project)
            elif route == '/api/taste/media':
                self.taste_file(project, params.get('file', [''])[0], params.get('width', [''])[0])
            else:
                self.preview(project, params.get('path', []))

    def do_POST(self):
        length = self.headers.get('Content-Length', '')
        self.unread = int(length) if length.isdecimal() else 0
        self.change()
        try:  # Windows drops the answer when a connection closes with words still unread.
            self.rfile.read(min(self.unread, MAX_BODY))
        except ConnectionError:
            pass

    def change(self):
        request = urlsplit(self.path)
        route, params = request.path, parse_qs(request.query, keep_blank_values=True)
        if not self.accepted(route):
            return
        if route == '/api/refresh':
            if project := self.project(params):
                self.map_data(project, refresh=True)
        elif not self.on_this_pc:
            self.reject(HTTPStatus.FORBIDDEN, msg('only_on_the_pc'))
        elif route == '/api/open-file':
            if (project := self.project(params)) and (body := self.body('path')):
                self.open_file(project, body['path'])
        elif route == '/api/asset-hub/start':
            if project := self.project(params):
                self.start_hub(project)
        elif route == '/api/taste':
            if (project := self.project(params)) and (body := self.body('change')):
                self.taste(project, body['change'])
        elif route == '/api/projects/add':
            if body := self.body('path'):
                self.add_project(body['path'])
        elif route == '/api/projects/remove':
            if body := self.body('key'):
                with self.server.settings_lock:
                    self.server.settings.remove(body['key'])
                self.projects()
        elif route == '/api/phone':
            if body := self.body('on'):
                self.set_phone(body['on'] is True)
        elif route == '/api/quit':
            self.reply({'ok': True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        else:
            self.reject(HTTPStatus.NOT_FOUND, msg('address_unknown'))

    def body(self, key):
        try:
            if self.headers.get_content_type() != 'application/json' or self.unread > MAX_BODY:
                raise ValueError
            length, self.unread = self.unread, 0
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or set(body) != {key}:
                raise ValueError
            return body
        except ValueError:
            self.reject(HTTPStatus.BAD_REQUEST, msg('bad_request'))
            return None

    def projects(self):
        self.reply(dict(projects=self.server.project_list(), this_pc=self.on_this_pc))

    def set_phone(self, on):
        try:
            self.server.set_phone(on)
        except phone.PhoneError as error:
            self.reply({'this_pc': True, **self.server.phone_state(), 'problem': error.message, 'allow': error.link})
        except OSError as error:
            self.reject(HTTPStatus.BAD_GATEWAY, msg('tailscale_not_run', reason=str(error)))
        else:
            self.reply({'this_pc': True, **self.server.phone_state()})

    def add_project(self, value):
        folder = Path(value.strip().strip('"')) if isinstance(value, str) else Path()
        if not folder.is_absolute():
            self.reject(HTTPStatus.UNPROCESSABLE_ENTITY, msg('full_path_needed'))
            return
        try:
            with self.server.settings_lock:
                project = self.server.settings.add(folder)
        except (ConfigError, OSError) as error:
            self.reject(HTTPStatus.UNPROCESSABLE_ENTITY, problem(error))
        else:
            self.reply({'key': project.key})

    def preview(self, project, values):
        path = self.doc(project, values[0] if len(values) == 1 else None)
        if path is None:
            return
        try:
            with path.open('rb') as handle:
                data = handle.read(MAX_DOC + 1)
        except OSError:
            self.reject(HTTPStatus.NOT_FOUND, msg('file_unreadable'))
            return
        if len(data) > MAX_DOC:
            self.reject(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, msg('file_too_large'))
        else:
            self.reply(dict(path=values[0], text=data.decode('utf-8-sig', errors='replace'),
                            format='markdown' if path.suffix.lower() == '.md' else 'code'))

    def tool(self, project, name):
        if name == 'asset-hub' and project.asset_hub:
            self.reply(asset_hub_state(project, self.headers['Host']) if self.on_this_pc else asset_hub_from_afar(running_asset_hub(project)))
        elif (match := re.fullmatch(r'tool-(\d{1,3})', name)) and int(match[1]) < len(project.tools):
            url = project.tools[int(match[1])]['url']
            running = local_page(url, f"http://{self.headers['Host']}")
            self.reply({'this_pc': True, 'url': url, 'running': running} if self.on_this_pc else tool_from_afar(url if running else None))
        else:
            self.reject(HTTPStatus.NOT_FOUND, msg('tool_not_listed'))

    def taste(self, project, *changes):
        if project.taste is None:
            self.reject(HTTPStatus.NOT_FOUND, msg('taste_not_set'))
        else:
            try:
                for change in changes:
                    run_taste(project, *taste_arguments(change))
                view = self.server.taste_view(project)
            except ValueError:
                self.reject(HTTPStatus.BAD_REQUEST, msg('bad_request'))
            except (ToolError, OSError) as error:
                self.reject(HTTPStatus.BAD_GATEWAY, problem(error))
            else:
                self.reply(view)

    def taste_file(self, project, name, width):
        path = None
        if project.taste:
            try:
                if project.key not in self.server.taste_media:  # The page was open before this server started.
                    self.server.taste_view(project)
                path = self.server.taste_media[project.key].get(name)
                content_type = MEDIA_TYPES[path.suffix.lower()] if path else ''
                small = self.server.picture(path, int(width)) if width in PICTURE_WIDTHS and content_type.startswith('image/') else None
                data, content_type = small or (path.read_bytes() if path else b'', content_type)
            except (ToolError, OSError):
                path = None
        if path is None:
            self.reject(HTTPStatus.NOT_FOUND, msg('taste_file_unknown'))
        else:
            # The name in the address changes with the file, so a kept copy is never an old one.
            self.send_body(data, content_type, cache='private, max-age=86400')

    def start_hub(self, project):
        try:
            with self.server.hub_lock:
                start_asset_hub(project, self.headers['Host'])
        except (ToolError, OSError) as error:
            self.reject(HTTPStatus.BAD_GATEWAY, problem(error))
        else:
            self.reply(asset_hub_state(project, self.headers['Host']))

    def open_file(self, project, value):
        path = self.doc(project, value)
        if path is None:
            return
        executable = shutil.which('tern.com') or shutil.which('tern')
        if executable is None:
            self.reject(HTTPStatus.SERVICE_UNAVAILABLE, msg('tern_missing'))
            return
        try:
            subprocess.run([executable, 'open', '--tab', str(path)], cwd=project.root,
                           stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=8)
        except (OSError, subprocess.SubprocessError):
            self.reject(HTTPStatus.BAD_GATEWAY, msg('tern_failed'))
        else:
            self.reply({'ok': True})


def run_taste(project, *arguments):
    """Ask the project's taste tool, which alone knows and changes its files."""
    if not project.taste.is_file():
        raise ToolError(msg('taste_tool_missing', path=str(project.taste)))
    try:
        done = subprocess.run([sys.executable, '-B', str(project.taste), *arguments], cwd=project.root, stdin=subprocess.DEVNULL,
                              capture_output=True, encoding='utf-8', errors='replace', timeout=30,
                              env={**os.environ, 'PYTHONIOENCODING': 'utf-8'},  # A pipe otherwise gets the code page of this Windows.
                              creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
    except subprocess.TimeoutExpired as error:
        raise ToolError(msg('taste_tool_slow')) from error
    if done.returncode:
        said = done.stderr.strip().splitlines()
        raise ToolError(re.sub(r'^(?:오류|error): ', '', said[-1], flags=re.I) if said else msg('taste_tool_failed'))
    return done.stdout


def taste_arguments(change):
    """One change from the page as the taste tool's own command. The tool checks what the values mean."""
    def word(value):
        if not isinstance(value, str) or not value or value.startswith('-') or '\0' in value:
            raise ValueError
        return value

    match change:
        case {'paused': bool(paused), **rest} if not rest:
            return ['pause' if paused else 'resume']
        case {'rule': key, 'state': state, **rest} if not rest:
            return ['rule', word(key), word(state)]
        case {'record': key, 'state': state, **rest} if not rest:
            return ['edit', word(key), f'--state={word(state)}']
        case {'record': key, 'reading': str(reading), 'domains': None | [*_] as domains, **rest} if not rest and '\0' not in reading:
            return ['edit', word(key), f'--reading={reading}', *([] if domains is None else ['--domains', *map(word, domains)])]
    raise ValueError


def fetch(url, *, timeout, **options):
    return build_opener(ProxyHandler({})).open(Request(url, **options), timeout=timeout)


def local_page(url, origin):
    """Whether the page answers, and whether it lets this dashboard show it in a frame."""
    try:
        # The same request a frame on this dashboard makes: the page decides who may show it.
        with fetch(url, timeout=0.6, headers={'Sec-Fetch-Site': 'same-site', 'Sec-Fetch-Mode': 'navigate',
                                              'Sec-Fetch-Dest': 'iframe'}) as response:
            allowed = re.search(r'frame-ancestors([^;]*)', response.headers.get('Content-Security-Policy', ''))
            embeddable = (bool({'*', origin, origin.rpartition(':')[0] + ':*'} & set(allowed[1].split())) if allowed
                          else 'X-Frame-Options' not in response.headers)
    except HTTPError as error:
        if error.code == 404:
            return None
        embeddable = False
    except (OSError, ValueError):
        return None
    return dict(url=url, embeddable=embeddable)


def tool_from_afar(url):
    """A tool as another device sees it: its private HTTPS address, when Tailscale has one for its port."""
    address = None
    if url:
        try:
            if found := next(iter(phone.addresses(urlsplit(url).port or 80)), None):
                address = found + (urlsplit(url).path or '/')
        except phone.PhoneError:
            pass  # Without an answer there is no address to offer.
    return dict(this_pc=False, running=bool(url), address=address)


def hub_notifications(url, address):
    """How many devices the asset hub tells about new review requests, and where each device turns that on.
    It keeps its list when its key is lost, but then it can tell none of them. None for an older hub without notifications."""
    try:
        with fetch(url + '/api/notifications', timeout=2) as response:
            state = json.loads(response.read(65536))
        told = sum(not device['paused'] for device in state['devices']) if state['available'] and state['key'] else 0
        return dict(devices=told, address=f'{address}#notifications')
    except (OSError, ValueError, LookupError, TypeError):
        return None


def asset_hub_from_afar(url):
    """The asset hub as another device sees it. It lets devices in through one approved address, so only it can name that."""
    address = None
    if url:
        try:
            # The hub asks Tailscale before it answers.
            with fetch(url + '/api/phone', timeout=15) as response:
                access = json.loads(response.read(65536))
            if access['state'] == 'on':  # In any other state the address is only a proposal.
                address = access['address'] + HUB_APP_PATH
        except (OSError, ValueError):
            pass  # An older hub has no phone access.
    return dict(this_pc=False, running=bool(url), address=address, notifications=hub_notifications(url, address) if address else None)


def hub_files(project):
    """The hub's own program and settings file. Either can be missing."""
    hub = project.asset_hub
    script = project.root / hub['server'] if 'server' in hub else None
    # Without a named file the hub looks in the project folder, then beside its program.
    options = [project.root / hub['config']] if 'config' in hub else [project.root / 'hub_config.json',
                                                                    *([script.with_name('hub_config.json')] if script else [])]
    return script if script and script.is_file() else None, next((path for path in options if path.is_file()), None)


def running_asset_hub(project):
    """Find the hub that shows this project, by the name it makes from its settings file and folder.

    A settings file inside the project is enough. One from elsewhere can serve several projects, so the folder counts too.
    An older hub does not say its project, so it is used only at a written address. A written address alone is the
    person's own choice of hub; with a program to start as well, another project's hub there is not the right one.
    """
    root, config = project.root.resolve(), hub_files(project)[1]
    config = config and config.resolve()
    names = [root] if config is None else [config] if config.is_relative_to(root) else [config, root]
    wanted = sha256('\0'.join(map(os.path.normcase, names)).encode('utf-8', 'surrogatepass')).hexdigest()
    address = project.asset_hub.get('url')

    def probe(port):
        url = f'http://{LOOPBACK}:{port}'
        try:
            with fetch(url + '/api/config', timeout=0.6) as response:
                found = json.loads(response.read(65536))
        except (OSError, ValueError):
            return None
        if not isinstance(found, dict) or not {'title', 'markup_prefix'} <= found.keys():
            return None
        shown = found.get('project')
        return url if shown == wanted or address and (shown is None or 'server' not in project.asset_hub) else None

    if address:
        return probe(urlsplit(address).port)
    with ThreadPoolExecutor(len(ASSET_PORTS)) as pool:
        return next(filter(None, pool.map(probe, ASSET_PORTS)), None)


def hub_command(project, host):
    """Arguments that start the hub for exactly this project. Without a known program they still tell a person what to run."""
    script, _ = hub_files(project)
    hub = project.asset_hub
    command = [str(script or 'server.py'), '--repo-root', str(project.root)]
    if 'config' in hub:
        command += ['--config', str(project.root / hub['config'])]
    # Older hubs reject the option that lets this dashboard show them.
    if script is None or b"'--embed-origin'" in script.read_bytes():
        command += ['--embed-origin', f'http://{host}']
    if 'url' in hub:
        command += ['--port', str(urlsplit(hub['url']).port)]
    return [*command, '--no-browser']


def asset_hub_state(project, host):
    url = running_asset_hub(project)
    return dict(this_pc=True, running=local_page(url + '/', f'http://{host}') if url else None, can_start=hub_files(project)[0] is not None,
                command=subprocess.list2cmdline(['python', *hub_command(project, host)]),
                notifications=hub_notifications(url, url + HUB_APP_PATH) if url else None)


def start_asset_hub(project, host):
    if url := running_asset_hub(project):
        return url
    if hub_files(project)[0] is None:
        raise ToolError(msg('hub_no_program'))
    process = subprocess.Popen([sys.executable, *hub_command(project, host)], cwd=project.root, **BACKGROUND)
    for _ in range(60):
        if url := running_asset_hub(project):
            return url
        if process.poll() is not None:
            break
        time.sleep(0.2)
    raise ToolError(msg('hub_not_started'))


def running_build(url):
    try:
        with fetch(url + '/api/health', timeout=0.4) as response:
            state = json.loads(response.read(256))
    except (OSError, ValueError):
        return None
    return state.get('build') if isinstance(state, dict) and state.get('app') == APP_ID else None


def stop_server(url):
    fetch(url + '/api/quit', timeout=2, method='POST').close()
    for _ in range(30):
        if running_build(url) is None:
            break
        time.sleep(0.1)


def ensure_server(port):
    """Return the address of a running dashboard, starting one or replacing one left from an older copy."""
    url = f'http://{LOOPBACK}:{port}'
    build = running_build(url)
    if build == BUILD:
        return url
    if build:
        stop_server(url)
    # A second click may race startup; the bound server's health check decides success.
    subprocess.Popen([sys.executable, str(HERE / 'server.py'), '--no-open', '--port', str(port)], cwd=HERE, **BACKGROUND)
    for _ in range(50):
        if running_build(url) == BUILD:
            return url
        time.sleep(0.1)
    sys.exit(say(msg('cli_not_opened', port=port)))


def open_external_url(url):
    if sys.platform == 'win32':
        # cmd receives only a loopback URL made of a checked port and a hexadecimal key, never a path or UI text.
        subprocess.run(f'cmd.exe /d /c start "" {url}', check=True, timeout=4,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif not webbrowser.open(url):
        sys.exit(say(msg('cli_no_browser')))


def main():
    parser = argparse.ArgumentParser(description=say(msg('app_description')))
    parser.add_argument('--project', type=Path, help=say(msg('cli_project')))
    parser.add_argument('--port', type=int, default=PORT, help=say(msg('cli_port', port=PORT)))
    launch = parser.add_mutually_exclusive_group()
    launch.add_argument('--no-open', action='store_true', help=say(msg('cli_no_open')))
    launch.add_argument('--asset-hub', action='store_true', help=say(msg('cli_asset_hub')))
    launch.add_argument('--stop', action='store_true', help=say(msg('cli_stop')))
    args = parser.parse_args()
    if not (0 if args.no_open else 1) <= args.port <= 65535:
        parser.error(say(msg('cli_bad_port')))
    if args.stop:
        if running_build(url := f'http://{LOOPBACK}:{args.port}'):
            stop_server(url)
        return
    settings = Settings()
    try:
        project = settings.add(args.project) if args.project else None
        if args.asset_hub:
            project = project or load_project(settings.folder() or parser.error(say(msg('cli_which_project'))))
            if not project.asset_hub:
                sys.exit(say(msg('cli_no_asset_hub')))
            open_external_url(start_asset_hub(project, f'{LOOPBACK}:{args.port}'))
            return
    except Told as error:
        sys.exit(str(error))
    if not args.no_open:
        address = ensure_server(args.port)
        print(f'GameDevHub: {address}')
        open_external_url(f'{address}/?project={project.key}' if project else address)
        return
    with MapServer(args.port, settings) as server:
        print(f'GameDevHub: http://{LOOPBACK}:{server.server_port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):  # A console without the letters shows ? for them.
        stream.reconfigure(errors='replace')
    main()
