"""Find a project's files: gamedevhub.json names them, and anything it leaves out is detected.

What that file names beyond the project's own files counts only after the owner of this computer allowed it (trust.py).
"""

from dataclasses import dataclass, replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from hub_i18n import Told, msg
import trust

CONFIG = 'gamedevhub.json'
MARKERS = (('unreal', '*.uproject'), ('unity', 'ProjectSettings/ProjectVersion.txt'), ('godot', 'project.godot'))
AGENT_FOLDERS = ('.omp/agents', '.claude/agents', '.codex/agents', '.hub/mixdog/agents')
LEAD_FILES = ('.omp/AGENTS.md', 'CLAUDE.md', 'AGENTS.md')
PATH_KEYS = ('docs', 'design', 'plans', 'status', 'roadmap', 'agents', 'lead', 'units', 'reviews', 'build_lock')
KEYS = {'root', 'name', 'engine', 'engine_dir', 'code', 'asset_hub', 'taste', 'tools', *PATH_KEYS}
LINKED = '.linked'  # Stands for a usual folder that is a link in this project: there is nothing to read.
VALUES = '.hub/values.json'  # The names, paths and commands GameDevKit writes into what the AI tool reads and runs.
LOCAL_URL = re.compile(r'http://(?:127\.0\.0\.1|localhost):([1-9]\d{0,4})(/[^\s"\'<>]*)?')


class ConfigError(Told, ValueError):
    """The message is shown to the person who wrote the file."""


@dataclass(frozen=True)
class Project:
    """Every path is relative to `root` and uses forward slashes."""
    folder: Path  # Where gamedevhub.json lives; `root` differs only when the file says so.
    root: Path
    name: str
    engine: str | None
    engine_dir: str
    docs: str
    design: str
    plans: str
    status: str
    roadmap: str
    agents: str
    lead: str
    code: tuple[str, ...]
    units: str
    reviews: str
    build_lock: str
    asset_hub: dict | None
    taste: Path | None  # The program that owns the taste log. It may lie outside the project.
    tools: tuple[dict, ...]
    trusted: bool
    names: dict  # What the project names beyond its own files, each with what marks its content (trust.py), or None for a mere name.
    allowed: dict  # The part of it the owner allowed, each with its mark then. The fields above hold no other.
    own_hub: bool = False  # The asset hub is the owner's own copy, which GameDevKit keeps outside every project.

    @property
    def key(self):
        return project_key(self.folder)

    @property
    def asks(self):
        """Whether the project names something the owner has not allowed."""
        return not self.names.keys() <= self.allowed.keys()

    @property
    def hubs(self):
        """The programs beside the project that hold things waiting for the person, as reviews.py names them."""
        return ('asset-hub',) if self.asset_hub else ()

    def unchanged(self, program):
        """Whether a program, or a file with a mark, is still the one the owner allowed. Asked again each time before it is used."""
        name = str(program)
        if self.own_hub and name == self.asset_hub['server']:
            return True
        try:
            return name in self.allowed and self.allowed[name] == self.names[name](Path(name))
        except (OSError, trust.TrustError):
            return False

    @property
    def settled(self):
        """Whether the owner allowed everything the project names, as it is now."""
        return self.trusted and not self.asks and all(self.unchanged(name) for name, mark in self.names.items() if mark)


def text(path):
    if not trust.is_file(path):
        return ''
    try:
        return path.read_text(encoding='utf-8-sig', errors='replace')
    except FileNotFoundError:  # An active unit may be closed while it is being listed.
        return ''


def json_object(path):
    try:
        if not trust.is_file(path):
            return {}
        data = json.loads(path.read_bytes())
    except (FileNotFoundError, PermissionError, ValueError):
        # Unit records can be replaced and compiler records can be locked while they are published.
        return {}
    return data if isinstance(data, dict) else {}


def project_key(folder):
    return sha256(os.path.normcase(folder).encode('utf-8', 'surrogatepass')).hexdigest()[:16]


def under(folder, name):
    """Join two project paths, where `.` is the project root itself."""
    return name if folder == '.' else f'{folder}/{name}'


def has(folder, marker):
    return next(folder.glob(marker), None) if '*' in marker else (path := trust.within(folder, marker)) and trust.is_file(path)


def find_engine(root, wanted=None):
    nested = sorted(path for path in root.iterdir() if not path.name.startswith('.') and not trust.is_link(path) and path.is_dir())
    for directory in (root, *nested):
        for engine, marker in MARKERS:
            if wanted in (None, engine) and has(directory, marker):
                return engine, directory.relative_to(root).as_posix()
    return wanted, '.'


def find_code(root, engine_dir):
    home = root / engine_dir
    folder = next((name for name in ('Source', 'Assets', 'src', 'scripts')
                   if not trust.is_link(path := home / name) and path.is_dir()), None)
    return under(engine_dir, folder) if folder else engine_dir if trust.is_file(home / 'project.godot') else under(engine_dir, 'Source')


def find_name(root, engine_dir):
    home = root / engine_dir
    if project := next(iter(sorted(home.glob('*.uproject'))), None):
        return project.stem
    if match := re.search(r'^config/name\s*=\s*"([^"]+)"\s*$', text(home / 'project.godot'), re.M):
        return match[1]
    if match := re.search(r'^[ \t]*productName:[ \t]*(.+?)\s*$', text(home / 'ProjectSettings/ProjectSettings.asset'), re.M):
        return match[1].strip('\'"') or root.name
    return root.name


def child(root, folder, names):
    """The name as it is written on disk: docs/ and DOCS/ are the same folder only on some systems."""
    home = trust.within(root, folder)
    present = {path.name.casefold(): path.name for path in home.iterdir()} if home and home.is_dir() else {}
    return under(folder, next((present[name.casefold()] for name in names if name.casefold() in present), names[0]))


def inside(root, key, value):
    if isinstance(value, str) and value.strip() and not re.search(r'[\x00-\x1f]', value) and not Path(value).anchor:
        if path := trust.within(root, value):
            return path.relative_to(root).as_posix()
    raise ConfigError(msg('config_outside', key=key, value=repr(value)))


def elsewhere(root, key, value):
    """A place the settings may name outside the project. It is not looked at here."""
    if isinstance(value, str) and value.strip() and '\0' not in value and (path := trust.on_this_pc(root, value)):
        return path
    raise ConfigError(msg('config_elsewhere', key=key, value=repr(value)))


def local_url(key, value, *, path=True):
    match = LOCAL_URL.fullmatch(value) if isinstance(value, str) else None
    if not match or int(match[1]) > 65535 or match[2] and not path:
        raise ConfigError(msg('config_local_url', key=key, value=repr(value)))
    return value


def read_config(folder):
    path = folder / CONFIG
    if not trust.is_file(path):
        return {}
    try:
        config = json.loads(path.read_text(encoding='utf-8-sig'))
    except ValueError as error:
        raise ConfigError(msg('config_bad_json', file=CONFIG, reason=str(error))) from error
    if not isinstance(config, dict):
        raise ConfigError(msg('config_not_object', file=CONFIG))
    if unknown := sorted(config.keys() - KEYS):
        raise ConfigError(msg('config_unknown_keys', file=CONFIG, keys=', '.join(unknown)))
    return config


def read_root(folder, config):
    """Where the project's files are. Every other name in the settings starts there, so this is settled before one is read."""
    if 'root' not in config:
        return folder
    root = elsewhere(folder, 'root', config['root'])
    if trust.leads_through_link(root):
        raise ConfigError(msg('config_elsewhere', key='root', value=repr(config['root'])))
    return root


def read_asset_hub(root, value):
    if value is None:
        # GameAssetHub reads this file when it starts in the project folder.
        return {'config': str(root / 'hub_config.json')} if trust.is_file(root / 'hub_config.json') else None
    if value is False:
        return None
    if not isinstance(value, dict) or not value or value.keys() - {'url', 'server', 'config'}:
        raise ConfigError(msg('config_asset_hub_keys'))
    if 'url' in value:
        local_url('asset_hub.url', value['url'], path=False)
    hub = dict(value)
    for key in ('server', 'config'):
        if key in hub:
            if not isinstance(hub[key], str) or not hub[key].strip():
                raise ConfigError(msg('config_file_path', key=f'asset_hub.{key}'))
            hub[key] = str(elsewhere(root, f'asset_hub.{key}', hub[key]))
    return hub


def read_taste(root, value):
    if value is None:
        return None
    if not isinstance(value, dict) or value.keys() != {'tool'} or not isinstance(value['tool'], str) or not value['tool'].strip():
        raise ConfigError(msg('config_taste'))
    return elsewhere(root, 'taste.tool', value['tool'])


def read_tools(value):
    if not isinstance(value, list) or not all(isinstance(tool, dict) and tool.keys() == {'name', 'url'}
                                              and isinstance(tool['name'], str) and tool['name'].strip() for tool in value):
        raise ConfigError(msg('config_tools'))
    return tuple({'name': tool['name'].strip(), 'url': local_url('tools.url', tool['url'])} for tool in value)


def load_project(folder, allowed=None):
    """Read a project. `allowed` is what its owner allowed (Settings.allowed); without it only its own files count."""
    folder = Path(folder).resolve()
    if not folder.is_dir():
        raise ConfigError(msg('project_folder_missing', path=str(folder)))
    config, trusted, allowed = read_config(folder), allowed is not None, allowed or {}
    root = read_root(folder, config)
    hub, taste, tools = read_asset_hub(root, config.get('asset_hub')), read_taste(root, config.get('taste')), read_tools(config.get('tools', []))
    names = {**({} if root.is_relative_to(folder) else {str(root): None}), **({str(taste): trust.mark} if taste else {}),
             **{value: trust.mark if key == 'server' else None for key, value in (hub or {}).items()}, **{tool['url']: None for tool in tools}}
    if str(root) in names and str(root) not in allowed:  # Its files are as unknown as the rest, so this folder is shown as it is.
        root, config, trusted = folder, {key: value for key, value in config.items() if key == 'name'}, False
    elif not root.is_dir():
        raise ConfigError(msg('config_folder_missing', key='root', path=repr(config['root'])))
    if root.is_relative_to(folder) and trust.is_file(root / VALUES):
        names[str(root / VALUES)] = trust.mark_file
    engine = config.get('engine')
    if engine not in (None, *(name for name, _ in MARKERS)):
        raise ConfigError(msg('config_engine'))
    if 'engine_dir' in config:
        engine_dir = inside(root, 'engine_dir', config['engine_dir'])
        if not (root / engine_dir).is_dir():
            raise ConfigError(msg('config_folder_missing', key='engine_dir', path=engine_dir))
        engine = engine or find_engine(root / engine_dir)[0]
    else:
        engine, engine_dir = find_engine(root, engine)
    paths = {key: inside(root, key, config[key]) for key in PATH_KEYS if key in config}
    docs = paths.setdefault('docs', child(root, '.', ('DOCS',)))
    for key, usual in (('design', ('design', 'gdd')), ('plans', ('plan', 'plans')), ('status', ('STATUS.md',)), ('roadmap', ('ROADMAP.md',))):
        if key not in paths:
            paths[key] = child(root, docs, usual)
    paths.setdefault('agents', next((name for name in AGENT_FOLDERS if (path := trust.within(root, name)) and path.is_dir()), AGENT_FOLDERS[0]))
    paths.setdefault('lead', next((name for name in LEAD_FILES if trust.is_file(root / name)), ''))
    for key, name in (('units', 'Saved/Units'), ('reviews', 'Saved/QA/reviews'), ('build_lock', 'Saved/QA/build.lock')):
        paths.setdefault(key, under(engine_dir, name))
    paths = {key: name if trust.within(root, name) else LINKED for key, name in paths.items()}
    code = config.get('code')
    if code is not None and not (isinstance(code, list) and code):
        raise ConfigError(msg('config_code'))
    name = config.get('name')
    if name is not None and not (isinstance(name, str) and name.strip()):
        raise ConfigError(msg('config_name'))
    return Project(folder=folder, root=root, name=name.strip() if name else find_name(root, engine_dir), engine=engine, engine_dir=engine_dir,
                   code=tuple(dict.fromkeys(inside(root, 'code', value) for value in code)) if code else (find_code(root, engine_dir),),
                   asset_hub=hub if trusted and hub and {*hub.values()} <= allowed.keys() else None, taste=taste if trusted and str(taste) in allowed else None,
                   tools=tuple(tool for tool in tools if trusted and tool['url'] in allowed), trusted=trusted, names=names, allowed=allowed, **paths)


class Settings:
    """This person's project list and choices. The file is read again whenever another process has changed it."""

    def __init__(self, home=None):
        self.path = Path(home or os.environ.get('GAMEDEVHUB_HOME') or Path.home() / '.gamedevhub').resolve() / 'settings.json'

    def read(self):
        data = json_object(self.path)
        projects = data.get('projects')
        return {'projects': [item for item in projects if isinstance(item, str)] if isinstance(projects, list) else [],
                'phone_access': data.get('phone_access') is True,
                'phone_port': data.get('phone_port') if isinstance(data.get('phone_port'), int) else None,
                'auto_update': data.get('auto_update') is not False,
                # When the dashboard last asked for a newer release by itself, and the newest one it has heard of.
                'update_checked': data.get('update_checked') if isinstance(data.get('update_checked'), (int, float)) else 0,
                'update_latest': data.get('update_latest') if isinstance(data.get('update_latest'), str) else None}

    def write(self, **changes):
        self.replace(self.path, {**self.read(), **changes})

    def record(self, folder):
        return self.path.parent / 'projects' / project_key(folder) / 'trust.json'

    def load(self, folder):
        """Read a listed project with what this person allowed it to name. The list holds real paths, so a link on the way was put there since."""
        folder = Path(folder)
        if trust.leads_through_link(folder):
            raise ConfigError(msg('project_folder_missing', path=str(folder)))
        folder = folder.resolve()
        record = json_object(self.record(folder))
        names = record.get('names')
        project = load_project(folder, names if record.get('folder') == str(folder) and isinstance(names, dict) else None)
        hub = project.asset_hub or {}
        if 'config' in hub and 'server' not in hub and (program := self.kept_hub(project.root)):
            return replace(project, asset_hub={**hub, 'server': str(program)}, own_hub=True)
        return project

    def kept_hub(self, root):
        """The copy of GameAssetHub GameDevKit keeps in this person's folder, when it connected this project to it."""
        record = json_object(self.path.parent / 'projects' / project_key(root) / 'setup/installed.json')
        program = self.path.parent / 'tools/GameAssetHub/server.py'
        return program if record and 'asset-hub' not in record.get('off', ()) and not record.get('folders', {}).get('asset-hub') and trust.is_file(program) else None

    def allow(self, project, names):
        """Remember that the person trusts this project with these of the things it names now, beside what it was trusted with before."""
        new = {name: mark and mark(Path(name)) for name, mark in project.names.items() if name in names}
        self.replace(self.record(project.folder), dict(folder=str(project.folder), names={name: known for name, known in {**project.allowed, **new}.items() if name in project.names}))

    def replace(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        draft = path.with_name(f'{path.name}.{os.getpid()}.tmp')
        draft.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        os.replace(draft, path)

    def add(self, folder):
        """Check that the project can be read, then list it once."""
        project = self.load(Path(folder).resolve())
        projects = self.read()['projects']
        if project.key not in map(project_key, projects):
            self.write(projects=[*projects, project.folder.as_posix()])
        return project

    def remove(self, key):
        """Take a project off the list. What it was allowed goes with it."""
        for item in self.read()['projects']:
            if project_key(item) == key:
                self.record(item).unlink(missing_ok=True)
        self.write(projects=[item for item in self.read()['projects'] if project_key(item) != key])

    def folder(self, key=None):
        projects = self.read()['projects']
        return next((item for item in projects if key is None or project_key(item) == key), None)
