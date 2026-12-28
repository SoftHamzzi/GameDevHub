"""Ask, start and compare the programs on this computer that the dashboard works with."""
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from hub_i18n import Told

LOOPBACK = '127.0.0.1'
THIS_PC = (LOOPBACK, 'localhost')
# A project's program runs from its approved files. Prepared code that lies beside them is not used, and none is written.
CLEAN = {'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPYCACHEPREFIX': str(Path(__file__).resolve().parent / '__pycache__/projects')}
BACKGROUND = {'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL,
              **({'creationflags': subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
                 if sys.platform == 'win32' else {'start_new_session': True})}


class ToolError(Told, RuntimeError):
    """A program this dashboard starts did not do its part."""


class Stay(HTTPRedirectHandler):
    """An answer that sends the request somewhere else is not followed."""
    def redirect_request(self, *_):
        return None


def fetch(url, *, timeout, **options):
    """Ask a program on this PC. No other computer is ever asked, not through an answer either."""
    if urlsplit(url).hostname not in THIS_PC:
        raise ValueError
    return build_opener(ProxyHandler({}), Stay).open(Request(url, **options), timeout=timeout)


def local_page(url, origin):
    """Whether the page answers, and whether it lets this dashboard show it in a frame."""
    try:
        # The same request a frame on this dashboard makes: the page decides who may show it.
        answer = fetch(url, timeout=0.6, headers={'Sec-Fetch-Site': 'same-site', 'Sec-Fetch-Mode': 'navigate', 'Sec-Fetch-Dest': 'iframe'})
    except HTTPError as error:
        answer = error
    except (OSError, ValueError):
        return None
    with answer:
        if answer.code == 404:
            return None
        # Where the page really is, so a frame can move inside it without loading it again.
        page = urljoin(url, answer.headers.get('Location', '')) if 300 <= answer.code < 400 else url
        if urlsplit(page)[:2] != urlsplit(url)[:2]:
            # It sends the browser to another program. The dashboard does not go there, and offers no link that would.
            return dict(url=None, page=None, embeddable=False)
        allowed = re.search(r'frame-ancestors([^;]*)', answer.headers.get('Content-Security-Policy', ''))
        embeddable = answer.code < 400 and (
            bool({'*', origin, origin.rpartition(':')[0] + ':*'} & set(allowed[1].split())) if allowed else 'X-Frame-Options' not in answer.headers)
    return dict(url=url, page=page if embeddable else url, embeddable=embeddable)


def private_page(address, page, names):
    """The page at the address a program gives to other devices. None unless that is HTTPS at one of this PC's `names`."""
    found = urlsplit(address if isinstance(address, str) else '')
    if found.scheme != 'https' or found.hostname not in names:
        return None
    return f"https://{found.hostname}{f':{found.port}' if found.port not in (None, 443) else ''}{page}"


def free_port(ports):
    """The first of these ports that nothing listens at, or None."""
    for port in ports:
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE if sys.platform == 'win32' else socket.SO_REUSEADDR, 1)
            try:
                probe.bind((LOOPBACK, port))
            except OSError:
                continue
            return port
    return None


def start(program, *arguments, folder):
    """Run a Python program that stays when the dashboard closes."""
    return subprocess.Popen([sys.executable, str(program), *arguments], cwd=folder, env={**os.environ, **CLEAN}, **BACKGROUND)


def number(version):
    """'1.10.0' as something to compare, or None."""
    return tuple(map(int, version.split('.'))) if isinstance(version, str) and re.fullmatch(r'\d{1,6}\.\d{1,6}\.\d{1,6}', version) else None
