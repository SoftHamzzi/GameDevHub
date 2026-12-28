"""The Setup page: the project's agent files from GameDevKit, newer releases of GameDevHub and its plugins, and the
optional skill of ArtHarness.

Everything from the network comes from fixed repositories, these three and one of each plugin, and only from their release tags. A release is
downloaded into a new folder of the owner's own and checked there before it takes the old one's place. GameDevKit's
own setup.py and pack.py decide and write what changes in a project. What they wrote is recorded in the owner's folder
too: a record found in a project is only a hint.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit

from hub_i18n import Told, msg
import plugins
from programs import number
from project import json_object, project_key
import trust

HERE = Path(__file__).resolve().parent
OWNER = 'https://github.com/SoftHamzzi/'
SOURCES = {'kit': OWNER + 'GameDevKit.git', 'hub': OWNER + 'GameDevHub.git', 'art': OWNER + 'ArtHarness.git',
           **{name: plugin.repository for name, plugin in plugins.PLUGINS.items()}}
OLDEST_KIT = (1, 1, 0)  # The first one that says what it would change.
PROTOCOL = 1
FRESH = 600  # Seconds an answer about new releases is used again, unless the person asks.
OLD_PLACE = '.hub/vendor'  # Where GameDevKit 1.0.0 put a plugin's program, inside the project. Its next setup leaves that one.
ART_SKILL = 'skills/art-direction'  # The one folder of ArtHarness that goes into a project.
ART = 'art-direction'
# An AI tool's folder in a project, and where that tool looks for skills.
SKILL_HOMES = {'.omp': '.omp/skills', '.claude': '.claude/skills', '.agents': '.agents/skills', '.codex': '.agents/skills'}
SMALL_FILE = 1024 * 1024
QUIET = {'creationflags': subprocess.CREATE_NO_WINDOW} if sys.platform == 'win32' else {}
# What git itself, or a plain clone, writes into a copy's settings. Anything else could name a program to run,
# and a remote named like an address would take that address's place.
PLAIN_SETTING = re.compile(r'(?:core\.(?:repositoryformatversion|filemode|bare|logallrefupdates|symlinks|ignorecase|precomposeunicode|autocrlf|longpaths)'
                           r'|remote\.[^/]+\.(?:url|fetch|tagopt)|branch\..+\.(?:merge|remote)|extensions\.objectformat'
                           # And what a person's own Git tools add.
                           r'|(?:alias|color|gui|pull|push|user)\..+|branch\..+\.(?:rebase|pushremote|description|vscode-merge-base)|remote\.[^/]+\.(?:pushurl|gh-resolved))', re.I)
# The kit's problems that need the person, in this page's words. The rest is shown as the kit said it.
KIT_PROBLEMS = {'no_engine': 'setup.no_engine', 'stale': 'setup.stale', 'no_download': 'setup.no_download', 'nothing_to_undo': 'setup.nothing_to_undo',
                'unsafe_path': 'setup.unsafe_path', 'names_a_tool': 'setup.not_trusted', 'not_set_up': 'setup.with_the_kit'}
KIT_QUESTIONS = {'several_engines': 'engine_project', 'no_harness': 'harness'}


class SetupError(Told, RuntimeError):
    """Nothing was changed, and the message says why."""


def git_env():
    """Git reads no settings of this PC or its user, and no variable meant for another repository."""
    return {**{key: value for key, value in os.environ.items() if not key.upper().startswith('GIT_')},
            'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_ATTR_NOSYSTEM': '1', 'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_NO_LAZY_FETCH': '1',
            'GIT_TERMINAL_PROMPT': '0', 'GIT_ASKPASS': '', 'GCM_INTERACTIVE': 'never', 'GIT_OPTIONAL_LOCKS': '0'}


def git(*args, folder=None, fails=None, timeout=20, local=False):
    """Git's answer. `fails` is the message for a refusal; without one the refusal is an answer too: None.
    `local` is for reading from a folder of our own instead of the fixed addresses."""
    program = shutil.which('git')
    if program is None:
        raise SetupError(msg('setup.no_git'))
    schemes = {'file'} if local else {urlsplit(url).scheme for url in SOURCES.values()}
    settings = {'core.hooksPath': os.devnull, 'core.attributesFile': os.devnull, 'core.fsmonitor': 'false', 'core.autocrlf': 'false', 'core.symlinks': 'false',
                'core.longpaths': 'true', 'submodule.recurse': 'false', 'safe.directory': '*', 'http.followRedirects': 'false',
                'credential.helper': '',  # Public repositories. A missing one must not ask for a password, nor be sent one.
                'protocol.allow': 'never', **{f'protocol.{scheme}.allow': 'always' for scheme in schemes}}
    command = [program, *(part for key, value in settings.items() for part in ('-c', f'{key}={value}')), *(('-C', str(folder)) if folder else ()), *map(str, args)]
    try:
        done = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', errors='replace', timeout=timeout, env=git_env(), **QUIET)
    except (OSError, subprocess.TimeoutExpired) as error:
        if fails:
            raise SetupError(fails) from error
        return None
    if done.returncode:
        if fails:
            raise SetupError(fails)
        return None
    return done.stdout.strip()


def releases(name):
    """The releases of an official repository, each with the commit its tag names. Empty when it cannot be asked."""
    refs = dict(reversed(line.split('\t')) for line in (git('ls-remote', '--tags', '--', SOURCES[name]) or '').splitlines())
    return {match[1]: refs.get(ref + '^{}', commit) for ref, commit in refs.items() if (match := re.fullmatch(r'refs/tags/v(\d{1,6}\.\d{1,6}\.\d{1,6})', ref))}


def stage(name, version, commit, folder, *, among=False, within='.'):
    """Download one release into a new folder: exactly the commit its tag names, checked before anything of it is used.
    `among` brings its history and the other releases too. `within` is where it says its version."""
    tag = f'refs/tags/v{version}'
    git('init', '--quiet', '--template=', '--', folder, fails=msg('setup.no_folder', path=str(folder)))
    git('fetch', '--quiet', '--no-tags', '--no-recurse-submodules', *(() if among else ('--depth', '1')), '--', SOURCES[name], '+refs/tags/v*:refs/tags/v*' if among else f'{tag}:{tag}',
        folder=folder, fails=msg('setup.no_network'), timeout=300)
    git('checkout', '--quiet', '--detach', commit, folder=folder, fails=msg('setup.not_a_release'), timeout=120)
    if (git('rev-parse', 'HEAD', tag + '^{commit}', folder=folder) or '').split() != [commit, commit] or version_of(folder / within) != version:
        raise SetupError(msg('setup.not_a_release'))
    return folder


def small_text(path):
    try:
        return path.read_text(encoding='utf-8-sig', errors='replace') if trust.is_file(path) and path.stat().st_size <= SMALL_FILE else ''
    except OSError:
        return ''


def version_of(folder):
    """The version a tool's folder says it is."""
    named = small_text(folder / 'VERSION').strip()
    heading = re.search(r'^## \[(\d+\.\d+\.\d+)\]', small_text(folder / 'CHANGELOG.md'), re.M)
    return named if number(named) else heading and heading[1]


def state_of(version, latest):
    if not version:
        return 'none'
    return 'unknown' if not number(latest) or not number(version) else 'new' if number(version) < number(latest) else 'current'


def why_not(folder):
    """Why the dashboard cannot move its own copy to a new release, or None. Looks only, and only at this computer."""
    if not (folder / '.git').exists():
        return msg('setup.not_a_clone')
    # Every part of it lies in this folder, so an update writes nowhere else and reads no other settings.
    if not (folder / '.git').is_dir() or (folder / '.git/commondir').exists() or any(trust.is_link(Path(parent, name)) for parent, *names in os.walk(folder) for name in sum(names, [])):
        return msg('setup.not_official')
    origin = git('config', '--get', 'remote.origin.url', folder=folder) or ''
    if origin.removesuffix('/').removesuffix('.git').casefold() != SOURCES['hub'].removesuffix('.git').casefold():
        return msg('setup.not_official')
    settings = git('config', '--local', '--includes', '--name-only', '--list', folder=folder)  # They could name a program, or another address.
    if settings is None or not all(map(PLAIN_SETTING.fullmatch, settings.splitlines())):
        return msg('setup.own_settings')
    return msg('setup.changed_copy') if git('status', '--porcelain', '--untracked-files=normal', folder=folder) != '' else None


def move_forward(folder, version, commit, staged):
    """Move the dashboard's unchanged copy to a release that lies checked in `staged`, if that contains everything the copy has."""
    if reason := why_not(folder):
        raise SetupError(reason)
    before = git('rev-parse', 'HEAD', folder=folder, fails=msg('setup.not_a_clone'))
    if git('merge-base', '--is-ancestor', before, commit, folder=staged) is None:
        raise SetupError(msg('setup.own_commits'))
    fails, on_branch = msg('setup.not_moved'), git('symbolic-ref', '--quiet', 'HEAD', folder=folder) is not None
    git('fetch', '--quiet', '--no-tags', '--no-write-fetch-head', '--no-recurse-submodules', '--', staged, f'refs/tags/v{version}', folder=folder, fails=fails, timeout=120, local=True)
    # Git would otherwise replace a file it was told to ignore without a word.
    git(*(('merge', '--quiet', '--ff-only') if on_branch else ('checkout', '--quiet', '--detach')), '--no-overwrite-ignore', commit, folder=folder, fails=fails, timeout=120)
    if not same_files(staged, folder):
        git(*(('reset', '--quiet', '--keep') if on_branch else ('checkout', '--quiet', '--detach')), before, folder=folder, fails=fails, timeout=120)
        raise SetupError(fails)


def same_files(staged, folder):
    """Whether every file of the release is in the folder as it was released, but for line ends."""
    names = (git('ls-files', '-z', folder=staged) or '').split('\0')
    return any(names) and all(trust.is_file(folder / name) and (folder / name).read_bytes().replace(b'\r\n', b'\n') == (staged / name).read_bytes().replace(b'\r\n', b'\n') for name in names if name)


def starts(folder):
    """Whether this copy of the dashboard can start on this computer's Python. Only it is on the path, not the running one."""
    try:
        return subprocess.run([sys.executable, '-I', '-B', '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import server', str(folder)],
                              cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=60, **QUIET).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def art_folders(root):
    """Where the skill goes, with the version there now: the skill folders the project has, or else those its AI tools look in."""
    def there(name):
        return (path := trust.within(root, name)) and path.is_dir()
    homes = [home for home in SKILL_HOMES.values() if there(home)] or [home for tool, home in SKILL_HOMES.items() if there(tool)]
    return {f'{home}/{ART}': version if number(version := small_text(root / home / ART / 'VERSION').strip()) else None for home in homes}


def words(value, many=False):
    """A value from the page that becomes one argument. Paths and names never start an option: they follow a '='."""
    if many:
        return ','.join(words(item) for item in value) if isinstance(value, list) and len(value) <= 20 else words(None)
    if not isinstance(value, str) or not value or len(value) > 400 or re.search(r'[\0\r\n]', value):
        raise ValueError
    return value


def choices(change):
    """The page's choices as the kit's options."""
    options = {'harness': False, 'engine_project': False, 'on': True, 'off': True}
    return [f"--{key.replace('_', '-')}={words(change[key], many)}" for key, many in options.items() if change.get(key)]


class Setup:
    """One for each running dashboard. Changes wait for each other."""

    def __init__(self, folder):
        self.folder, self.kit, self.art = folder, folder / 'kit', folder / 'art'
        self.lock = threading.Lock()
        self.found, self.latest = {}, {}
        self.no_skill = set()  # Releases of ArtHarness that turned out not to have the skill count as none.
        self.why = None  # Why the dashboard's own copy cannot be updated here.
        self.checked = float('-inf')

    def store(self, root, name='setup'):
        """Where GameDevKit keeps what it wrote into a project."""
        return self.folder / 'projects' / project_key(root) / name

    def can_undo(self, root, name='setup'):
        return any((self.store(root, name) / step / 'undo.json').is_file() for step in ('undo', 'next'))

    def kit_version(self, root):
        """The version of GameDevKit this project was set up with. A project set up on another PC, or with the first release, has only its values."""
        version = json_object(self.store(root) / 'installed.json').get('kit')
        return version if number(version) else '1.0.0' if json_object(root / '.hub/values.json') else None

    def new_folder(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        return tempfile.TemporaryDirectory(prefix='new-', dir=self.folder, ignore_cleanup_errors=True)

    def check(self, again=False):
        """Ask for the newest releases, when a person opens the page or presses the button."""
        if again or time.monotonic() > self.checked + FRESH:
            with ThreadPoolExecutor(len(SOURCES)) as pool:
                self.found = dict(zip(SOURCES, pool.map(releases, SOURCES)))
            latest = {name: max(found, key=number, default=None) for name, found in self.found.items()}
            try:  # A tag alone does not say that the skill is in it.
                if latest['art'] and not self.art_release(latest['art']):
                    latest['art'] = None
            except SetupError:
                latest['art'] = None
            self.latest, self.why = latest, why_not(HERE) if state_of(version_of(HERE), latest['hub']) == 'new' else None
            if latest['kit'] and latest['hub']:  # The others may have no release yet.
                self.checked = time.monotonic()

    def view(self, project, running=None):
        """The tiles, from files of this computer and what the last check found. `running` holds the versions plugins say they are."""
        root, installed = project.root, self.kit_version(project.root)
        latest = {name: self.latest.get(name) for name in SOURCES}
        own = version_of(HERE)
        hub = dict(version=own, latest=latest['hub'], state=state_of(own, latest['hub']))
        if hub['state'] == 'new':
            hub['why'] = self.why
        offline = bool(self.latest) and not any(self.latest.values())
        folders = art_folders(root)
        version = min(filter(None, folders.values()), key=number, default=None)
        art = dict(version=version, latest=latest['art'], state=state_of(version, latest['art']), undo=self.can_undo(root, ART))
        if not version and not folders:
            art['why'] = msg('setup.art_no_tool')
        elif not version and self.latest and not latest['art'] and not offline:
            art['why'] = msg('setup.art_no_release')
        return dict(kit=dict(version=installed, latest=latest['kit'], state=state_of(installed, latest['kit']), undo=self.can_undo(root)),
                    hub=hub, art=art, plugins=[self.plugin_view(project, plugin, latest[plugin.id], running or {}) for plugin in plugins.PLUGINS.values()], offline=offline)

    def plugin_view(self, project, plugin, latest, running):
        used, folder = plugin.id in project.plugins, self.plugin_folder(project, plugin)
        version = (version_of(folder) if folder else None) or (running.get(plugin.id) if used else None)
        view = dict(id=plugin.id, name=plugin.name, about=plugin.about, icon=plugin.icon, releases=plugin.repository.removesuffix('.git') + '/releases',
                    connects=bool(plugin.kit_folder), version=version, latest=latest, state=state_of(version, latest))
        if view['state'] == 'new':
            view['why'] = None if plugin.id in project.kept else msg('setup.with_the_kit') if folder == self.old_place(project, plugin) else msg('setup.elsewhere', name=plugin.name)
        elif used and not version:
            view['state'] = 'unknown'  # It is set up, but it is not running and does not say which one it is.
        return view

    def old_place(self, project, plugin):
        return plugin.kit_folder and project.root / OLD_PLACE / plugin.kit_folder

    def plugin_folder(self, project, plugin):
        named = project.plugins.get(plugin.id, {}).get('server')
        folder = named and Path(named).parent
        return folder if folder and trust.is_file(folder / 'server.py') else None

    def change(self, project, change):
        """One request of the page. Returns what the page shows about it."""
        if not isinstance(change, dict):
            raise ValueError
        do, tool = change.get('do'), change.get('tool', 'kit')
        options = {'harness', 'engine_project', 'on', 'off'} if tool == 'kit' else set()
        allowed = {'check': {'again'}, 'plan': {'tool', *options}, 'undo': {'tool'}, 'update': {'tool'}, 'apply': {'tool', 'id', 'take', *options}}
        if not isinstance(do, str) or do not in allowed or set(change) - {'do'} - allowed[do] or tool not in (('hub', *plugins.PLUGINS) if do == 'update' else ('kit', 'art')):
            raise ValueError
        if do != 'check' and tool != 'hub':
            if not project.settled:
                raise SetupError(msg('setup.not_trusted'))
            if not project.root.is_relative_to(project.folder):
                raise SetupError(msg('setup.other_folder', path=str(project.root)))  # Its settings name another folder. Only the person can add that one.
        run = self.run_setup if tool == 'kit' else self.run_pack
        with self.lock:
            if do == 'check':
                self.check(change.get('again') is True)
                return {}
            if do == 'plan':
                self.get_kit()
                if tool == 'kit':
                    return {'plan': run(project, '--plan', *choices(change))}
                plan = run(project, '--plan', *self.art_options(project.root))
                return {'plan': {'installed': min(filter(None, art_folders(project.root).values()), key=number, default=None), 'kit': self.latest['art'], 'downloads': [], **plan}}
            if do == 'apply':
                take = change.get('take', [])
                if not re.fullmatch('[0-9a-f]{64}', str(change.get('id'))) or not isinstance(take, list) or len(take) > 1000:
                    raise ValueError
                done = run(project, f"--apply={change['id']}", *(f'--take={words(path)}' for path in take), *(choices(change) if tool == 'kit' else self.art_options(project.root)))
                return {'written': len(done['written'])}
            if do == 'undo':
                if not self.can_undo(project.root, 'setup' if tool == 'kit' else ART):
                    raise SetupError(msg('setup.nothing_to_undo'))
                if not (self.kit / 'setup.py').is_file():
                    self.get_kit()
                done = run(project, '--undo')
                return {'restored': len(done['restored']), 'kept': done['kept'], 'left': done.get('left', []), 'withheld': done.get('withheld', [])}
            return self.update(project, tool)

    def know(self):
        """The releases the page has shown. Only after a restart there has been no check, not even one without an answer."""
        if not self.latest:
            self.check()

    def update(self, project, tool):
        self.know()
        plugin = plugins.PLUGINS.get(tool)
        folder = self.plugin_folder(project, plugin) if plugin else HERE
        version = self.latest.get(tool)
        if not version:
            raise SetupError(msg('setup.no_network'))
        if plugin and tool not in project.kept:
            raise SetupError(msg('setup.elsewhere', name=plugin.name))
        if state_of(version_of(folder), version) != 'new':
            pass
        elif plugin:
            self.get_kit()
            self.run_setup(project, '--update-tools')
        else:
            self.move_hub(version, self.found['hub'][version])
        return {'updated': tool, 'version': version}

    def move_hub(self, version, commit):
        """Put a release in the place of the dashboard's own copy. The button and the automatic update both do exactly this."""
        if reason := why_not(HERE):  # Known before anything is downloaded.
            raise SetupError(reason)
        with self.new_folder() as new:
            staged = stage('hub', version, commit, Path(new, 'hub'), among=True)
            if not starts(staged):
                raise SetupError(msg('setup.does_not_start'))
            move_forward(HERE, version, commit, staged)

    def newest_hub(self):
        """The newest release of the dashboard and its commit, asked from its repository alone. (None, None) without an answer."""
        found = releases('hub')
        latest = max(found, key=number, default=None)
        return latest, found.get(latest)

    def update_by_itself(self, version, commit):
        """The Update button without a person. True when the copy was moved.

        The lock then stays taken: this server is about to stop, so nothing else may start writing.
        """
        self.lock.acquire()
        moved = False
        try:
            if state_of(version_of(HERE), version) == 'new':
                self.move_hub(version, commit)
                moved = True
        except (SetupError, OSError):
            pass  # The old version stays. The Setup page says why when it is asked.
        finally:
            if not moved:
                self.lock.release()
        return moved

    def get_kit(self):
        """Bring the hub's own copy of GameDevKit to the newest release. Without a network the one already here is used."""
        self.know()
        version = self.latest.get('kit')
        if version and version_of(self.kit) != version:
            if number(version) < OLDEST_KIT:
                raise SetupError(msg('setup.old_kit'))
            with self.new_folder() as new:
                # With every release: the first one is what a project without a record is compared with.
                staged, old = stage('kit', version, self.found['kit'][version], Path(new, 'kit'), among=True), Path(new, 'old')
                try:
                    if self.kit.exists():
                        os.replace(self.kit, old)
                    os.replace(staged, self.kit)
                except OSError as error:
                    if old.exists():
                        os.replace(old, self.kit)
                    raise SetupError(msg('setup.no_folder', path=str(self.kit))) from error
        elif not version and not (self.kit / 'setup.py').is_file():
            raise SetupError(msg('setup.no_network'))

    def art_options(self, root):
        """The new release for pack.py, and beside each folder the release that is in it now."""
        folders = art_folders(root)
        if not folders:
            raise SetupError(msg('setup.art_no_tool'))
        self.know()
        if not (version := self.latest.get('art')):
            raise SetupError(msg('setup.art_no_release' if any(self.latest.values()) else 'setup.no_network'))
        new = self.art_release(version)
        return [f'--new={new}', *(part for folder, had in folders.items() for part in ('--into', folder, str(had and self.art_release(had) or '-')))]

    def art_release(self, version):
        """The skill's folder as it was released, in a zip. None when there is no such release."""
        packed, commit = self.art / f'{version}.zip', self.found['art'].get(version)
        if not packed.is_file():
            if commit is None or commit in self.no_skill:
                return None
            with self.new_folder() as new:
                try:
                    staged = stage('art', version, commit, Path(new, 'art'), within=ART_SKILL)
                except SetupError as error:
                    if error.message == msg('setup.not_a_release'):
                        self.no_skill.add(commit)
                        return None
                    raise
                fails, draft = msg('setup.no_folder', path=str(self.art)), Path(new, packed.name)
                git('archive', '--format=zip', f'--output={draft}', f'{commit}:{ART_SKILL}', folder=staged, fails=fails, timeout=120)
                self.art.mkdir(parents=True, exist_ok=True)
                os.replace(draft, packed)
        return packed

    def run_setup(self, project, *options):
        named, chosen = [], json_object(self.store(project.root) / 'installed.json').get('folders', {})
        for plugin in plugins.PLUGINS.values():
            if plugin.kit_folder:
                own = self.folder / 'tools' / plugin.kit_folder  # The only copy the kit connects to the AI tool.
                if project.moved and chosen.get(plugin.id):
                    continue  # The project still names it the old way. GameDevKit knows the copy the person chose, and checks it.
                folder = self.plugin_folder(project, plugin) if 'server' in project.plugins.get(plugin.id, {}) else own
                if folder:
                    named.append(f'--{plugin.id}-dir={own if folder == self.old_place(project, plugin) else folder}')
        # The owner allowed this project to name that folder, and the values it brings.
        return self.run_kit('setup.py', project, f'--dashboard-dir={HERE}', *named, '--own-values', '--fetch=missing', '--json', *options)

    def run_pack(self, project, *options):
        return self.run_kit('tools/pack.py', project, f'--name={ART}', *options)

    def run_kit(self, script, project, *options):
        command = [sys.executable, '-B', str(self.kit / script), f'--project={project.root}', f'--state={self.folder}', *options]
        try:
            done = subprocess.run(command, cwd=self.kit, env=git_env(), stdin=subprocess.DEVNULL, capture_output=True, encoding='utf-8', errors='replace', timeout=900, **QUIET)
            answer = json.loads(done.stdout)
            failed = answer.get('problem')
        except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired) as error:
            raise SetupError(msg('setup.kit_failed')) from error
        if failed:
            if '--plan' in options and (question := KIT_QUESTIONS.get(failed['code'])):
                return {'ask': question, 'choices': failed['choices']}
            if failed['code'] == 'changed_tool':
                raise SetupError(msg('setup.changed_tool', path=failed['folder']))
            raise SetupError(msg(KIT_PROBLEMS[failed['code']]) if failed['code'] in KIT_PROBLEMS else failed['text'])
        if '--plan' in options and answer.get('protocol') != PROTOCOL:
            raise SetupError(msg('setup.newer_kit'))
        return answer
