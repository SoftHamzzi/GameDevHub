"""Find a project's files: gamedevhub.json names them, and anything it leaves out is detected."""

from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from hub_i18n import Told, msg

CONFIG = 'gamedevhub.json'
MARKERS = (('unreal', '*.uproject'), ('unity', 'ProjectSettings/ProjectVersion.txt'), ('godot', 'project.godot'))
AGENT_FOLDERS = ('.omp/agents', '.claude/agents', '.codex/agents', '.hub/mixdog/agents')
LEAD_FILES = ('.omp/AGENTS.md', 'CLAUDE.md', 'AGENTS.md')
PATH_KEYS = ('docs', 'design', 'plans', 'status', 'roadmap', 'agents', 'lead', 'units', 'reviews', 'build_lock')
KEYS = {'root', 'name', 'engine', 'engine_dir', 'code', 'asset_hub', 'taste', 'tools', *PATH_KEYS}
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

    @property
    def key(self):
        return project_key(self.folder)


def text(path):
    if not path.is_file() or path.resolve() != path:
        return ''
    try:
        return path.read_text(encoding='utf-8-sig', errors='replace')
    except FileNotFoundError:  # An active unit may be closed while it is being listed.
        return ''


def json_object(path):
    try:
        if not path.is_file() or path.resolve() != path:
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


def find_engine(root, wanted=None):
    nested = sorted(path for path in root.iterdir() if path.is_dir() and not path.name.startswith('.') and path.resolve() == path)
    for directory in (root, *nested):
        for engine, marker in MARKERS:
            if wanted in (None, engine) and next(directory.glob(marker), None):
                return engine, directory.relative_to(root).as_posix()
    return wanted, '.'


def find_code(root, engine_dir):
    home = root / engine_dir
    folder = next((name for name in ('Source', 'Assets', 'src', 'scripts')
                   if (path := home / name).is_dir() and path.resolve() == path), None)
    return under(engine_dir, folder) if folder else engine_dir if (home / 'project.godot').is_file() else under(engine_dir, 'Source')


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
    present = {path.name.casefold(): path.name for path in (root / folder).iterdir()} if (root / folder).is_dir() else {}
    return under(folder, next((present[name.casefold()] for name in names if name.casefold() in present), names[0]))


def inside(root, key, value):
    if isinstance(value, str) and value.strip() and not re.search(r'[\x00-\x1f]', value) and not Path(value).anchor:
        path = (root / value).resolve()
        if path.is_relative_to(root):
            return path.relative_to(root).as_posix()
    raise ConfigError(msg('config_outside', key=key, value=repr(value)))


def local_url(key, value, *, path=True):
    match = LOCAL_URL.fullmatch(value) if isinstance(value, str) else None
    if not match or int(match[1]) > 65535 or match[2] and not path:
        raise ConfigError(msg('config_local_url', key=key, value=repr(value)))
    return value


def read_config(folder):
    path = folder / CONFIG
    if not path.is_file():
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


def read_asset_hub(root, value):
    if value is None:
        # GameAssetHub reads this file when it starts in the project folder.
        return {'config': 'hub_config.json'} if (root / 'hub_config.json').is_file() else None
    if value is False:
        return None
    if not isinstance(value, dict) or not value or value.keys() - {'url', 'server', 'config'}:
        raise ConfigError(msg('config_asset_hub_keys'))
    if 'url' in value:
        local_url('asset_hub.url', value['url'], path=False)
    for key in ('server', 'config'):
        if key in value and (not isinstance(value[key], str) or not value[key].strip()):
            raise ConfigError(msg('config_file_path', key=f'asset_hub.{key}'))
    return value


def read_taste(root, value):
    if value is None:
        return None
    if not isinstance(value, dict) or value.keys() != {'tool'} or not isinstance(value['tool'], str) or not value['tool'].strip():
        raise ConfigError(msg('config_taste'))
    return (root / value['tool']).resolve()


def read_tools(value):
    if not isinstance(value, list) or not all(isinstance(tool, dict) and tool.keys() == {'name', 'url'}
                                              and isinstance(tool['name'], str) and tool['name'].strip() for tool in value):
        raise ConfigError(msg('config_tools'))
    return tuple({'name': tool['name'].strip(), 'url': local_url('tools.url', tool['url'])} for tool in value)


def load_project(folder):
    folder = Path(folder).resolve()
    if not folder.is_dir():
        raise ConfigError(msg('project_folder_missing', path=str(folder)))
    config = read_config(folder)
    root = folder
    if 'root' in config:
        if not isinstance(config['root'], str) or not (root := (folder / config['root']).resolve()).is_dir():
            raise ConfigError(msg('config_folder_missing', key='root', path=repr(config['root'])))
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
    for key, names in (('design', ('design', 'gdd')), ('plans', ('plan', 'plans')), ('status', ('STATUS.md',)), ('roadmap', ('ROADMAP.md',))):
        if key not in paths:
            paths[key] = child(root, docs, names)
    paths.setdefault('agents', next((name for name in AGENT_FOLDERS if (root / name).is_dir()), AGENT_FOLDERS[0]))
    paths.setdefault('lead', next((name for name in LEAD_FILES if (root / name).is_file()), ''))
    for key, name in (('units', 'Saved/Units'), ('reviews', 'Saved/QA/reviews'), ('build_lock', 'Saved/QA/build.lock')):
        paths.setdefault(key, under(engine_dir, name))
    code = config.get('code')
    if code is not None and not (isinstance(code, list) and code):
        raise ConfigError(msg('config_code'))
    name = config.get('name')
    if name is not None and not (isinstance(name, str) and name.strip()):
        raise ConfigError(msg('config_name'))
    return Project(folder=folder, root=root, name=name.strip() if name else find_name(root, engine_dir), engine=engine, engine_dir=engine_dir,
                   code=tuple(dict.fromkeys(inside(root, 'code', value) for value in code)) if code else (find_code(root, engine_dir),),
                   asset_hub=read_asset_hub(root, config.get('asset_hub')), taste=read_taste(root, config.get('taste')),
                   tools=read_tools(config.get('tools', [])), **paths)


class Settings:
    """This person's project list and choices. The file is read again whenever another process has changed it."""

    def __init__(self, home=None):
        self.path = Path(home or os.environ.get('GAMEDEVHUB_HOME') or Path.home() / '.gamedevhub').resolve() / 'settings.json'

    def read(self):
        data = json_object(self.path)
        projects = data.get('projects')
        return {'projects': [item for item in projects if isinstance(item, str)] if isinstance(projects, list) else [],
                'phone_access': data.get('phone_access') is True,
                'phone_port': data.get('phone_port') if isinstance(data.get('phone_port'), int) else None}

    def write(self, **changes):
        data = json.dumps({**self.read(), **changes}, ensure_ascii=False, indent=2) + '\n'
        self.path.parent.mkdir(parents=True, exist_ok=True)
        draft = self.path.with_name(f'{self.path.name}.{os.getpid()}.tmp')
        draft.write_text(data, encoding='utf-8')
        os.replace(draft, self.path)

    def add(self, folder):
        """Check that the project can be read, then list it once."""
        project = load_project(folder)
        projects = self.read()['projects']
        if project.key not in map(project_key, projects):
            self.write(projects=[*projects, project.folder.as_posix()])
        return project

    def remove(self, key):
        self.write(projects=[item for item in self.read()['projects'] if project_key(item) != key])

    def folder(self, key=None):
        projects = self.read()['projects']
        return next((item for item in projects if key is None or project_key(item) == key), None)
