"""The hubs this dashboard can hold beside its own pages.

Each is a folder here with one PLUGIN in its __init__.py, and nothing outside that folder names it. docs/plugins.md says
what a hub has to offer. A project names the ones it uses under "plugins" in gamedevhub.json.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.parse import urlsplit

from hub_i18n import msg
from programs import LOOPBACK, ToolError, fetch, free_port, local_page, number, private_page, start
import trust


@dataclass(frozen=True)
class Plugin:
    """What the dashboard knows about one hub. The texts are in every language of the interface."""
    id: str  # Its name in the settings, in addresses and in GameDevKit.
    name: dict
    about: dict  # One line for the Setup page.
    icon: str  # The path of a drawing, 24 by 24.
    repository: str  # Where its releases are, on GitHub.
    oldest: str  # The first version that works here.
    ports: range  # Where it listens: the first one, or the one the dashboard gives it when that is taken.
    page: str = '/'  # Where its own page is.
    settings_file: str | None = None  # Its settings in a project's folder. A project that has this file uses the hub.
    inbox: bool = False  # Whether things wait in it for the person. They get a section of their own on the first page.
    questions: str | None = None  # The part of its page with the dashboard's own questions, when they are kept there.
    kit_folder: str | None = None  # What GameDevKit calls the copy it keeps in the owner's folder.
    keeps: str | None = None  # The folder it writes in beside its program while it runs. It is no part of the program.
    old_key: str | None = None  # Where gamedevhub.json named it before there were plugins.

    def files(self, project):
        """The hub's own program and settings file. Either can be missing."""
        named = project.plugins[self.id]
        script = project.root / named['server'] if 'server' in named else None
        # Without a named file the hub looks in the project folder, then beside its program.
        options = [Path(named['config'])] if 'config' in named else self.settings_file and [
            trust.within(project.root, self.settings_file), script and script.with_name(self.settings_file)] or []
        return script if script and trust.is_file(script) else None, next((path for path in options if path and path.is_file()), None)

    def mark(self, program):
        """What the program is now, for the owner's yes (trust.py)."""
        return trust.mark(program, self.keeps)

    def running(self, project):
        """Find the hub that shows this project, by the name it makes from its settings file and folder.

        A settings file inside the project is enough. One from elsewhere can serve several projects, so the folder counts too.
        One that does not say its project is used only at a written address. A written address alone is the person's own
        choice of hub; with a program to start as well, another project's hub there is not the right one.
        """
        named, root, config = project.plugins[self.id], project.root.resolve(), self.files(project)[1]
        config = config and config.resolve()
        names = [root] if config is None else [config] if config.is_relative_to(root) else [config, root]
        wanted = sha256('\0'.join(map(os.path.normcase, names)).encode('utf-8', 'surrogatepass')).hexdigest()
        address = named.get('url')

        def probe(port):
            url = f'http://{LOOPBACK}:{port}'
            try:
                with fetch(url + '/api/config', timeout=0.6) as response:
                    found = json.loads(response.read(65536))
            except (OSError, ValueError):
                return None
            shown = found.get('project') if isinstance(found, dict) else None
            return url if shown == wanted or address and (shown is None or 'server' not in named) else None

        if address:
            return probe(urlsplit(address).port)
        with ThreadPoolExecutor(len(self.ports)) as pool:
            return next(filter(None, pool.map(probe, self.ports)), None)

    def version(self, url):
        """Which version the running hub says it is."""
        try:
            with fetch(f'{url}/api/update', timeout=2) as response:
                version = json.loads(response.read(65536))['version']
        except (OSError, ValueError, LookupError, TypeError):
            return None
        return version if number(version) else None

    def works(self, version):
        return (number(version) or ()) >= number(self.oldest)

    def notifications(self, url, address):
        """How many devices the hub tells about what waits, and where each device turns that on. It keeps its list when
        its key is lost, but then it can tell none of them. None for a hub without notifications."""
        try:
            with fetch(url + '/api/notifications', timeout=2) as response:
                state = json.loads(response.read(65536))
            told = sum(not device['paused'] for device in state['devices']) if state['available'] and state['key'] else 0
            return dict(devices=told, address=f'{address}#notifications')
        except (OSError, ValueError, LookupError, TypeError):
            return None

    def state(self, project, host):
        """The hub as this PC sees it."""
        url = self.running(project)
        version, page = (self.version(url), local_page(url + self.page, f'http://{host}')) if url else (None, None)
        return dict(this_pc=True, running=page, version=version, too_old=bool(url) and not self.works(version),
                    oldest=self.oldest, can_start=self.files(project)[0] is not None, command=subprocess.list2cmdline(['python', *self.command(project, host)]),
                    notifications=self.notifications(url, page['url']) if page and page['url'] else None)

    def from_afar(self, project, door):
        """The hub as another device sees it. It lets devices in through one approved address, so only it can name that.
        It counts at a private name of this PC, as the dashboard's own `door` (phone.py) knows it. `frames` says whether
        the hub lets the dashboard behind that door show its page there."""
        url, address, frames = self.running(project), None, False
        version = self.version(url) if url else None
        if url and self.works(version):
            try:
                # The hub asks Tailscale before it answers.
                with fetch(url + '/api/phone', timeout=15) as response:
                    access = json.loads(response.read(65536))
                if access['state'] == 'on':  # In any other state the address is only a proposal.
                    page = local_page(url + self.page, f'http://{LOOPBACK}:{door.port}')
                    if not page or page['url']:
                        address = private_page(access['address'], self.page, door.names)
                        frames = bool(address and page and page['embeddable'])
            except (OSError, ValueError, LookupError, TypeError):
                pass  # It has no phone access.
        return dict(this_pc=False, running=bool(url), version=version, too_old=bool(url) and not self.works(version), oldest=self.oldest,
                    address=address, frames=frames, notifications=self.notifications(url, address) if address else None)

    def waiting(self, url):
        """Its own list, newest first: what waits, and what was answered but never delivered."""
        with fetch(url + '/api/review-queue?of=all', timeout=10) as response:
            return [item for item in json.loads(response.read())['items'] if isinstance(item.get('asset_id'), str)]

    def command(self, project, host):
        """Arguments that start the hub for exactly this project. Without a known program they still tell a person what to run."""
        named = project.plugins[self.id]
        port = urlsplit(named['url']).port if 'url' in named else free_port(self.ports)
        return [str(self.files(project)[0] or 'server.py'), '--repo-root', str(project.root),
                *(['--config', str(project.root / named['config'])] if 'config' in named else []), '--embed-origin', f'http://{host}',
                *(['--port', str(port)] if 'url' in named or port not in (None, self.ports[0]) else []), '--no-browser']

    def start(self, project, host):
        if url := self.running(project):
            return url
        if (script := self.files(project)[0]) is None:
            raise ToolError(msg('plugin_no_program', name=self.name))
        if not project.unchanged(script):
            raise ToolError(msg('program_changed'))
        process = start(*self.command(project, host), folder=project.root)
        for _ in range(60):
            if url := self.running(project):
                return url
            if process.poll() is not None:
                break
            time.sleep(0.2)
        raise ToolError(msg('plugin_not_started', name=self.name))


def load(folder):
    """Every plugin in a folder, by its id."""
    found = {}
    for path in sorted(folder.glob('*/__init__.py')):
        spec = spec_from_file_location(f'{__name__}.{path.parent.name}', path)
        spec.loader.exec_module(module := module_from_spec(spec))
        found[module.PLUGIN.id] = module.PLUGIN
    return found


PLUGINS = load(Path(__file__).resolve().parent)


def of(project):
    """The plugins this project uses."""
    return [plugin for name, plugin in PLUGINS.items() if name in project.plugins]


def inboxes(project):
    """What the first page keeps apart, by view: the dashboard's own questions, then what each plugin holds.
    A hub that keeps the questions has them in the same list as its own things, marked as questions."""
    keeper = next((plugin for plugin in of(project) if plugin.questions), None)
    return [*([('questions', keeper, True)] if keeper else []), *((plugin.id, plugin, False) for plugin in of(project) if plugin.inbox)]


def views(project):
    """The pages the menu gets, as the page reads them. `program` is whose state says how a view is."""
    kept = {view: plugin for view, plugin, _ in inboxes(project)}
    return [*([dict(id='questions', name=msg('inbox_questions'), icon='help', program=keeper.id, of=keeper.questions, inbox=True, own=True)] if (keeper := kept.get('questions')) else []),
            *(dict(id=f'tool-{index}', name=tool['name'], program=f'tool-{index}') for index, tool in enumerate(project.tools)),
            *(dict(id=plugin.id, name=plugin.name, icon=plugin.icon, program=plugin.id, inbox=plugin.inbox, plugin=True) for plugin in of(project))]
