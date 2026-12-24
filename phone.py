"""Reach this app from a phone: read what Tailscale on this PC says, and add or remove one private HTTPS address."""

import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

from hub_i18n import Told, msg

LOOPBACK = ('127.0.0.1', 'localhost')
# The addresses Tailscale gives to the devices of a private network.
TAILNET = tuple(map(ipaddress.ip_network, ('100.64.0.0/10', 'fd7a:115c:a1e0::/48')))
HTTPS_PORTS = (443, *range(8443, 8463))
# Places the installers use without adding them to PATH.
PLACES = {'win32': ('Tailscale/tailscale.exe',), 'darwin': ('/Applications/Tailscale.app/Contents/MacOS/Tailscale',)}
STATES = {'NeedsLogin': 'signed_out', 'NoState': 'signed_out', 'NeedsMachineAuth': 'approval', 'Running': 'ready', 'Starting': 'starting'}


class PhoneError(Told, RuntimeError):
    """What Tailscale said. `link` is the page where the tailnet's owner allows HTTPS addresses."""

    def __init__(self, message, link=None):
        super().__init__(message)
        self.link = link


def executable():
    found = shutil.which('tailscale')
    for place in PLACES.get(sys.platform, ()):
        if not found and (path := Path(os.environ.get('ProgramFiles', '/'), place)).is_file():
            found = str(path)
    return found


def start(command):
    return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding='utf-8', errors='replace', creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)


def ask(*arguments, timeout=10):
    """One question to Tailscale, answered in JSON. None when its service does not answer."""
    program = executable()
    if program is None:
        return None
    process = start([program, *arguments])
    try:
        text, _ = process.communicate(timeout=timeout)
        # Warnings come before the answer in the same stream.
        return json.loads(text[text.index('{'):]) if process.returncode == 0 and '{' in text else {} if process.returncode == 0 else None
    except (subprocess.TimeoutExpired, ValueError):
        return None
    finally:
        process.kill()
        process.wait()


def served():
    """Every web address Tailscale passes to this PC: (name, port, https, public, mount, target).

    A list that could not be read is an error, never an empty list: a port that looks free could be somebody else's.
    """
    config = ask('serve', 'status', '--json')
    if config is None:
        raise PhoneError(msg('phone_no_answer'))
    rows = []
    for part in (config, *(config.get('Foreground') or {}).values()):
        for address, site in (part.get('Web') or {}).items():
            name, _, port = address.rpartition(':')
            secure = bool(((part.get('TCP') or {}).get(port) or {}).get('HTTPS'))
            public = bool((part.get('AllowFunnel') or {}).get(address))
            rows += [(name, int(port), secure, public, mount, handler.get('Proxy') or '') for mount, handler in (site.get('Handlers') or {}).items()]
    taken = {int(port) for part in (config, *(config.get('Foreground') or {}).values()) for port in part.get('TCP') or {}}
    return rows, taken


def leads_here(target, port):
    try:
        found = urlsplit(target if '//' in target else f'http://{target}')
        return found.hostname in LOOPBACK and (found.port or 80) == port and found.path in ('', '/')
    except ValueError:
        return False


def leading_here(port):
    """Every HTTPS address that ends at a server on this PC: (https port, public, address), the shortest first."""
    return sorted(((https, public, f'https://{name}' + ('' if https == 443 else f':{https}'))
                   for name, https, secure, public, mount, target in served()[0] if secure and mount == '/' and leads_here(target, port)),
                  key=lambda row: len(row[2]))


def addresses(port):
    """The ones only the owner's own devices can open. An address that Funnel opened to the internet never counts."""
    return {address: https for https, public, address in leading_here(port) if not public}


def forwarded(headers):
    """Whether another program passed this request on. Tailscale always says for whom it asks."""
    return any(name.lower() == 'forwarded' or name.lower().startswith(('x-forwarded-', 'tailscale-')) for name in headers.keys())


def from_own_device(headers):
    """Whether Tailscale names a device of the private network, not a visitor from the internet.

    Older versions do not mark what comes through Funnel, but every version puts the visitor's address here itself.
    """
    if 'Tailscale-Funnel-Request' in headers:
        return False
    try:
        device = ipaddress.ip_address(', '.join(headers.get_all('X-Forwarded-For', [])))
    except ValueError:
        return False
    return any(device in network for network in TAILNET)


class Door:
    """Whether an address is one of this app's private ones.

    Asking starts a program, which can take seconds on a busy PC. So nobody waits once the answer was yes: it counts on while
    it is asked again beside the requests. A clear no ends it at once, and silence from Tailscale does after TRUST seconds.
    """
    FRESH, TRUST, DENIED = 10, 300, 2

    def __init__(self, port):
        self.port = port
        self.lock = threading.Condition()
        self.found, self.read_at, self.confirmed_at = {}, None, 0
        self.asking = False

    def private(self, address):
        with self.lock:
            while True:
                now = time.monotonic()
                if self.read_at is not None and address in self.found and now - self.confirmed_at < self.TRUST:
                    if now - self.read_at >= self.FRESH and not self.asking:
                        self.asking = True
                        threading.Thread(target=self.ask, daemon=True).start()
                    return True
                if self.read_at is not None and address not in self.found and now - self.read_at < self.DENIED:
                    return False
                if not self.asking:
                    self.asking = True
                    break
                self.lock.wait()  # One question at a time: its answer is for everyone.
        self.ask()
        with self.lock:
            return address in self.found

    def ask(self):
        """Ask Tailscale once. One missing answer does not end what it confirmed a moment ago."""
        found = None
        try:
            found = addresses(self.port)
        except PhoneError:
            pass
        finally:
            with self.lock:
                now = time.monotonic()
                if found is not None:
                    self.found, self.confirmed_at = found, now
                elif self.read_at is None or now - self.confirmed_at >= self.TRUST:
                    self.found = {}
                self.read_at, self.asking = now, False
                self.lock.notify_all()


def look(port, added=None):
    """What stands between this app and a phone. `added` is the HTTPS port this app turned on earlier."""
    if executable() is None:
        return {'state': 'missing'}
    status = ask('status', '--json', '--peers=false')
    if status is None:
        return {'state': 'stopped'}
    state = STATES.get(status.get('BackendState'), 'stopped')
    name = ((status.get('Self') or {}).get('DNSName') or '').rstrip('.')
    if state != 'ready':
        return {'state': state, 'login': status.get('AuthURL') or None}
    if not name:
        return {'state': 'no_name'}
    try:
        if found := addresses(port):
            return {'state': 'on', 'address': next(iter(found)), 'added': added in found.values()}
        taken = served()[1]
    except PhoneError:
        return {'state': 'no_answer'}
    https = next((number for number in HTTPS_PORTS if number not in taken), None)
    if https is None:
        return {'state': 'full'}
    return {'state': 'ready', 'https_port': https, 'address': f'https://{name}' + ('' if https == 443 else f':{https}'),
            'command': ' '.join(['tailscale', *turn_on_arguments(port, https)]), 'certificates': bool(status.get('CertDomains'))}


def turn_on_arguments(port, https):
    return ['serve', '--bg', f'--https={https}', f'http://127.0.0.1:{port}']


def change(arguments, timeout):
    """Run one change. Tailscale waits while its owner has not allowed HTTPS yet, so its link is passed on instead."""
    lines, process = [], start([executable(), *arguments])
    reader = threading.Thread(target=lambda: lines.extend(iter(process.stdout.readline, '')), daemon=True)
    reader.start()
    until, link = time.monotonic() + timeout, None
    while reader.is_alive() and time.monotonic() < until and link is None:
        reader.join(0.1)
        link = consent_link(lines)
    try:
        # It closes its output a moment before it ends.
        process.wait(0 if reader.is_alive() else 5)
        running = False
    except subprocess.TimeoutExpired:
        running = True
        process.kill()
        process.wait()
    reader.join(1)
    if not reader.is_alive():
        process.stdout.close()
    link = link or consent_link(lines)
    said = '\n'.join(line.strip() for line in lines if line.strip())
    if link:
        raise PhoneError(said, link)
    if running or process.returncode:
        raise PhoneError(said or msg('phone_no_answer'))


def consent_link(lines):
    # The line can still be arriving, so only a finished one counts.
    return next((match[0] for line in list(lines) if line.endswith('\n') and (match := re.search(r'https://\S+/f/\S+', line))), None)


def turn_on(port):
    """Add one private HTTPS address and return its port, or None when there already was one."""
    now = look(port)
    if now['state'] == 'on':
        return None
    if now['state'] != 'ready':
        raise PhoneError(msg('phone_not_ready'))
    change(turn_on_arguments(port, now['https_port']), 60)
    if now['address'] not in addresses(port):
        raise PhoneError(msg('phone_no_answer'))
    return now['https_port']


def turn_off(port, https):
    """Remove the address this app added, unless someone has pointed it elsewhere since."""
    if any(row[0] == https for row in leading_here(port)):
        change(['serve', f'--https={https}', '--set-path=/', 'off'], 20)
