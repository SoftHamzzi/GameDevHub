#!/usr/bin/env python3
"""Check Unreal C++ and Content changes without invoking the engine."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
import fnmatch
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys

HEADERS = {'.h', '.hh', '.hpp', '.hxx', '.inl'}
SOURCES = {'.c', '.cc', '.cpp', '.cxx'}
RULES = ('HUB-COMMENT-ONLY', 'HUB-FRIEND', 'HUB-INCLUDE-FANOUT', 'HUB-UNMEASURED',
         'COOK-RAW-PATH', 'CONTENT-MILESTONE')
DEFAULT_MODES = dict.fromkeys(RULES, 'block') | {'HUB-UNMEASURED': 'warn'}
DEFAULT_CONFIG = {
    'threshold': 200, 'hub_headers': [], 'include_dirs': [], 'friend_allow': ['TProjectTestAccess', 'F{stem}Impl'],
    'test_globs': ['*/Tests/*', '*/Test/*', '*/Editor/*', '*Test.cpp', '*Tests.cpp', '*Editor.cpp'],
    'settings_classes': ['UDeveloperSettings', 'UDeveloperSettingsBackedByCVars'],
    'settings_globs': [], 'milestone_pattern': r'[MFC]\d+[a-z]?(?:[_-].+)?', 'modes': {},
}
TOKENS = re.compile(
    r'(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|'
    r'(?P<literal>(?:u8|u|U|L)?(?:R"(?P<delimiter>[^\s()\\]{0,16})\([\s\S]*?\)(?P=delimiter)"|'
    r'"(?:\\[\s\S]|[^"\\\n])*"|\'(?:\\[\s\S]|[^\'\\\n])*\'))|'
    r'(?P<space>\s+)|(?P<token>\w+|::|&&|\|\||\S)')
INCLUDE = re.compile(r'^[ \t]*#[ \t]*include[ \t]*(["<])([^">\n]+)[">]', re.M)
BRANCH = re.compile(r'^\s*#\s*(ifdef|ifndef|if|elif|else|endif)\b(.*)$')
CLASS = re.compile(r'\b(?:class|struct)\s+(?:\w+_API\s+)?(\w+)(?:\s+final)?\s*(?::\s*([^;{}]*))?\s*\{')
MEMBER = re.compile(r'\b(\w+)\s*::\s*\w+\s*\([^;{}]*\)[\s\w:&*,.\[\]()<>-]*?(?=\{)')
FRIEND = re.compile(r'\bfriend\s+([^;{}]+)(?:;|\{)')
ASSET_LITERAL = re.compile(r'''(?:["'(]|^)(/Game/[^\s"'()]+)''')
FUNCTION_MACRO = re.compile(r'^\s*#\s*define\s+(\w+)\(', re.M)


@dataclass(frozen=True)
class Finding:
    rule: str
    path: str
    line: int
    message: str


class GitDiff:
    def __init__(self, root, staged=False, base=None):
        def git(*args):
            return subprocess.run(['git', '-C', str(root), *args], check=True, stdout=subprocess.PIPE).stdout
        self.git = git
        self.reader = None
        self.root = Path(git('rev-parse', '--show-toplevel').decode('utf-8').strip()).resolve()
        self.staged = staged
        self.base = base
        if base is not None:
            self.base = git('rev-parse', '--verify', '--end-of-options', f'{base}^{{tree}}').decode().strip()
        else:
            try:
                self.base = subprocess.run(['git', '-C', str(self.root), 'rev-parse', '--verify', 'HEAD'],
                                           check=True, capture_output=True, text=True).stdout.strip()
            except subprocess.CalledProcessError:
                self.base = None
        tracked = set(self.paths(git('ls-files', '-z', '--cached')))
        if not staged:
            tracked.update(self.paths(git('ls-files', '-z', '--others', '--exclude-standard')))
        self.after = (tracked if staged else {p for p in tracked if (self.root / p).is_file()
                                               and (self.root / p).resolve().is_relative_to(self.root)})
        self.before = set(self.paths(git('ls-tree', '--name-only', '-rz', self.base))) if self.base else set()
        args = ['diff', '--no-renames', '--name-only', '-z']
        if staged:
            args.append('--cached')
        if self.base:
            args.append(self.base)
        elif not staged:
            # An unborn branch has no baseline tree: all files are new.
            self.changed = self.after
            return
        self.changed = set(self.paths(git(*args, '--'))) | (self.after - self.before)

    @staticmethod
    def paths(data):
        return [p.decode('utf-8', 'surrogateescape') for p in data.split(b'\0') if p]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.reader is not None:
            self.reader.stdin.close()
            self.reader.stdout.close()
            self.reader.wait()

    def git_blob(self, revision):
        if '\n' in revision:
            return self.git('show', revision)
        if self.reader is None:
            self.reader = subprocess.Popen(['git', '-C', str(self.root), 'cat-file', '--batch'],
                                           stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.reader.stdin.write(revision.encode('utf-8', 'surrogateescape') + b'\n')
        self.reader.stdin.flush()
        header = self.reader.stdout.readline().split()
        if len(header) != 3 or header[1] != b'blob':
            raise ValueError(f'cannot read Git blob {revision!r}')
        size = int(header[2])
        data = self.reader.stdout.read(size)
        if len(data) != size or self.reader.stdout.read(1) != b'\n':
            raise ValueError(f'incomplete Git blob {revision!r}')
        return data

    def read(self, path, before):
        if path not in (self.before if before else self.after):
            return ''
        if before or self.staged:
            data = self.git_blob(f'{self.base if before else ""}:{path}')
        else:
            data = (self.root / path).read_bytes()
        return data.decode('utf-8-sig', 'replace').replace('\r\n', '\n')


def blank(value):
    return re.sub(r'[^\n]', ' ', value)


class Cpp:
    def __init__(self, body, details=False):
        self.body = body
        lexical = TOKENS.sub(lambda m: blank(m[0]) if m.lastgroup == 'comment'
                             or (m.lastgroup == 'literal' and '\n' in m[0]) else m[0], body)
        self.includes = [(m[1], m[2], body.count('\n', 0, m.start()) + 1) for m in INCLUDE.finditer(lexical)]
        if not details:
            return
        self.significant = ([m[0] for m in TOKENS.finditer(body) if m.lastgroup not in {'space', 'comment'}],
                            FUNCTION_MACRO.findall(lexical), [(delim, target) for delim, target, _ in self.includes])
        self.code = TOKENS.sub(lambda m: blank(m[0]) if m.lastgroup in {'comment', 'literal'} else m[0], body)
        self.classes = tuple(CLASS.finditer(self.code))
        self.members = tuple(MEMBER.finditer(self.code))
        stack, self.ends = [], {}
        for brace in re.finditer(r'[{}]', self.code):
            if brace[0] == '{':
                stack.append(brace.start())
            elif stack:
                self.ends[stack.pop()] = brace.start()

    def line(self, pos):
        return self.body.count('\n', 0, pos) + 1

    def friends(self):
        for match in FRIEND.finditer(self.code):
            owner = next((m[1] for m in reversed(self.classes) if m.end() <= match.start() < self.ends.get(m.end() - 1, 0)), '')
            target = re.sub(r'\s+', '', match[1])
            yield (owner, target), self.line(match.start())

    def test_only_lines(self):
        conditions = []
        for line, body in enumerate(self.code.splitlines(), 1):
            if match := BRANCH.match(body):
                directive, expression = match.groups()
                tests = bool(re.fullmatch(r'\s*(?:defined\s*\(\s*)?WITH_DEV_AUTOMATION_TESTS\s*\)?\s*', expression))
                if directive in {'if', 'ifdef', 'ifndef'}:
                    conditions.append(tests and directive != 'ifndef')
                elif directive == 'endif' and conditions:
                    conditions.pop()
                elif conditions:
                    conditions[-1] = tests and directive == 'elif'
            if any(conditions):
                yield line

    def asset_paths(self, settings):
        test_lines = set(self.test_only_lines())
        scopes = [(m.end(), self.ends.get(m.end() - 1, 0)) for m in self.classes if m[1] in settings]
        for method in self.members:
            if method[1] in settings:
                start = method.end()
                scopes.append((start, self.ends.get(start, 0)))
        for token in TOKENS.finditer(self.body):
            if token.lastgroup != 'literal' or not (match := ASSET_LITERAL.search(token[0])):
                continue
            offset = token.start()
            line = self.line(offset)
            if line not in test_lines and not any(start <= offset < end for start, end in scopes):
                yield match[1], line


def pattern_match(path, patterns):
    return any(fnmatch.fnmatchcase(path.casefold(), pattern.casefold()) for pattern in patterns)


def is_native(path):
    parts = PurePosixPath(path).parts
    return any(part.casefold() in {'source', 'plugins'} for part in parts[:-1])


def configuration(config_path):
    cfg = DEFAULT_CONFIG.copy()
    if config_path is not None:
        values = json.loads(config_path.read_text(encoding='utf-8-sig'))
        if not isinstance(values, dict) or set(values) - cfg.keys():
            raise ValueError('configuration contains unknown keys or is not an object')
        cfg.update(values)
    for key, default in DEFAULT_CONFIG.items():
        value = cfg[key]
        if type(value) is not type(default) or (isinstance(value, list) and not all(isinstance(p, str) for p in value)):
            raise ValueError(f'invalid configuration field {key}')
    if (cfg['threshold'] < 0 or set(cfg['modes']) - set(RULES)
            or any(v not in ('warn', 'block', 'off') for v in cfg['modes'].values())):
        raise ValueError('invalid threshold or rule mode')
    re.compile(cfg['milestone_pattern'])
    return cfg


def dependencies(path):
    """Load a baseline compiler snapshot normalized to project-relative paths."""
    if path is None:
        return None, set()
    obj = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(obj, dict) or not isinstance(obj.get('translation_units'), dict) or not isinstance(obj.get('shared_pch'), list):
        raise ValueError('dependency snapshot requires translation_units object and shared_pch array')
    rows = obj['translation_units']
    if not rows or any(not isinstance(paths, list) or not all(isinstance(p, str) for p in paths) for paths in rows.values()):
        raise ValueError('dependency snapshot has missing or malformed TU records')
    if not all(isinstance(p, str) for p in obj['shared_pch']):
        raise ValueError('shared_pch must be an array of paths')
    return {tu: set(paths) for tu, paths in rows.items()}, set(obj['shared_pch'])


class IncludeGraph:
    def __init__(self, native, diff, before, config):
        self.paths = native
        self.lookup = defaultdict(list)
        for path in native:
            self.lookup[posixpath.basename(path)].append(path)
        self.directories = config['include_dirs']
        self.parsed = lru_cache(maxsize=None)(lambda p: Cpp(diff.read(p, before), p in diff.changed))
        self.edges = lru_cache(maxsize=None)(self.directives)

    def directives(self, path):
        for_include = []
        for delim, name, line in self.parsed(path).includes:
            name = name.replace('\\', '/')
            roots = ([posixpath.dirname(path)] if delim == '"' else []) + self.directories
            target = next((candidate for directory in roots
                           if (candidate := posixpath.normpath(posixpath.join(directory, name))) in self.paths), None)
            if target is None:
                matches = [p for p in self.lookup[posixpath.basename(name)] if p == name or p.endswith('/' + name)]
                if len(matches) == 1:
                    target = matches[0]
            for_include.append((target, name, line))
        return for_include

    def closure(self, roots, stop):
        todo, seen = list(roots), set()
        while todo:
            path = todo.pop()
            if path in seen:
                continue
            seen.add(path)
            if path not in stop and path in self.paths:
                todo.extend(target for target, _, _ in self.edges(path) if target is not None and target not in seen)
        return seen


def scan(diff, cfg, measured=None, pch=frozenset()):
    old_native = {p for p in diff.before if is_native(p) and PurePosixPath(p).suffix.lower() in HEADERS | SOURCES}
    new_native = {p for p in diff.after if is_native(p) and PurePosixPath(p).suffix.lower() in HEADERS | SOURCES}
    changed = diff.changed & new_native
    changed_headers = {p for p in changed if PurePosixPath(p).suffix.lower() in HEADERS}
    old = IncludeGraph(old_native, diff, True, cfg)
    new = IncludeGraph(new_native, diff, False, cfg)
    threshold = cfg['threshold']
    before_count, after_count = Counter(), Counter()
    gained_by_tu = defaultdict(set)
    readers = defaultdict(set)
    if changed_headers:
        existing_tus = {p for p in old_native if PurePosixPath(p).suffix.lower() in SOURCES}
        stop = pch - diff.changed
        touched_pch = pch & diff.changed
        old_pch = pch | old.closure(touched_pch, stop)
        new_pch = pch | new.closure(touched_pch, stop)
        if measured is not None:
            missing = existing_tus - measured.keys()
            if missing:
                yield Finding('HUB-UNMEASURED', sorted(changed_headers)[0], 1,
                              f'compiler snapshot omits {len(missing)} existing translation units')
        for tu in sorted(existing_tus):
            old_text = old_pch | old.closure([tu], stop)
            baseline = old_text if measured is None else measured.get(tu, set()) | pch
            before_count.update(baseline - {tu})
            if tu not in new_native:
                continue
            implicit = (baseline & diff.changed) - old_text
            if implicit:
                old_text |= old.closure(implicit, stop)
            new_text = new_pch | new.closure([tu, *implicit], stop)
            added = new_text - old_text
            after = (baseline - (old_text - new_text)) | added
            after_count.update(after - {tu})
            for header in changed_headers & after:
                readers[header].add(tu)
            for header in added:
                gained_by_tu[header].add(tu)
        for path in sorted(changed_headers):
            existing = path in old_native
            if existing and (before_count[path] > threshold or pattern_match(path, cfg['hub_headers'])):
                prior, current = old.parsed(path), new.parsed(path)
                if prior.body != current.body and prior.significant == current.significant:
                    yield Finding('HUB-COMMENT-ONLY', path, 1, 'comments or whitespace changed in a high fan-in header')
                seen = Counter(item for item, _ in prior.friends())
                for item, line in current.friends():
                    if seen[item]:
                        seen[item] -= 1
                        continue
                    owner, target = item
                    target = re.sub(r'^(?:class|struct)', '', target)
                    stem = PurePosixPath(path).stem
                    if not pattern_match(target, [p.replace('{stem}', stem).replace('{owner}', owner) for p in cfg['friend_allow']]):
                        yield Finding('HUB-FRIEND', path, line, f'new friend in {owner or stem}: {target}')
            before_edges = {(target, name) for target, name, _ in old.edges(path)} if existing else set()
            reported = set()
            for target, name, line in new.edges(path):
                if (target, name) in before_edges or (target, name) in reported or not readers[path]:
                    continue
                reported.add((target, name))
                if target is None and name not in pch:
                    if before_count[path] > threshold or pattern_match(path, cfg['hub_headers']):
                        yield Finding('HUB-UNMEASURED', path, line, f'could not resolve include {name!r}')
                    continue
                old_reach = old.closure([path], stop) if existing else set()
                targets = new.closure([target], stop) - old_reach - pch if target else set()
                grown = [h for h in targets & old_native if after_count[h] > max(threshold, before_count[h])
                         and gained_by_tu[h] & readers[path]]
                if grown:
                    largest = min(grown, key=lambda h: (before_count[h] - after_count[h], h))
                    yield Finding('HUB-INCLUDE-FANOUT', path, line,
                                  f'{name} increases fan-in of {len(grown)} existing file(s); '
                                  f'{largest}: {before_count[largest]} → {after_count[largest]} TUs '
                                  f'({"compiler baseline" if measured is not None else "include estimate"})')

    runtime = {p for p in changed if not pattern_match(p, cfg['test_globs'] + cfg['settings_globs'])}
    if runtime:
        settings = set(cfg['settings_classes'])
        classes = []
        for path in sorted(new_native):
            if path in runtime:
                definitions = new.parsed(path).classes
            elif PurePosixPath(path).suffix.lower() in HEADERS:
                body = diff.read(path, False)
                if 'Settings' not in body and not any(name in body for name in settings):
                    continue
                definitions = Cpp(body, True).classes
            else:
                continue
            classes.extend((m[1], m[2] or '') for m in definitions)
        while True:
            extended = settings | {name for name, bases in classes if set(re.findall(r'\w+', bases)) & settings}
            if extended == settings:
                break
            settings = extended
        for path in sorted(runtime):
            before_paths = Counter(value for value, _ in old.parsed(path).asset_paths(settings))
            for value, line in new.parsed(path).asset_paths(settings):
                if before_paths[value]:
                    before_paths[value] -= 1
                else:
                    yield Finding('COOK-RAW-PATH', path, line,
                                  f'new runtime package literal {value!r}; register a soft reference in settings or a PrimaryAsset')

    def asset_folder(path):
        pieces = path.split('/')
        index = next((i for i, name in enumerate(pieces[:-2]) if name.casefold() == 'content'), None)
        return '/'.join(pieces[:index + 2]) if index is not None else ''

    numbered = re.compile(cfg['milestone_pattern'], re.I)
    existed = {asset_folder(path).casefold() for path in diff.before}
    for folder in sorted({asset_folder(p) for p in diff.changed & diff.after} - {''}):
        if folder.casefold() not in existed and numbered.fullmatch(folder.rsplit('/', 1)[-1]):
            yield Finding('CONTENT-MILESTONE', folder, 1, 'name the new Content directory for its feature or asset domain')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--staged', action='store_true', help='compare the index rather than the working tree')
    parser.add_argument('--base', help='tree or revision to compare against (default: HEAD)')
    parser.add_argument('--config', type=Path, help='policy JSON (default: project/.hub/arch-gate.json when present)')
    parser.add_argument('--dependencies', type=Path, help='normalized baseline compiler dependency snapshot')
    parser.add_argument('--threshold', type=int, help='override configured translation-unit threshold')
    parser.add_argument('--warn-only', action='store_true', help='report findings without blocking')
    args = parser.parse_args(argv)
    try:
        diff = GitDiff(args.project, args.staged, args.base)
        automatic = diff.root / '.hub/arch-gate.json'
        cfg = configuration(args.config or (automatic if automatic.is_file() else None))
        if args.threshold is not None:
            if args.threshold < 0:
                raise ValueError('threshold must be nonnegative')
            cfg['threshold'] = args.threshold
        rows, shared = dependencies(args.dependencies)
        modes = DEFAULT_MODES | cfg['modes']
        blocked = False
        with diff:
            for result in scan(diff, cfg, rows, shared):
                mode = modes[result.rule]
                if mode == 'off':
                    continue
                blocked |= mode == 'block'
                severity = 'BLOCK' if mode == 'block' and not args.warn_only else 'WARN'
                print(f'{severity} {result.rule} {result.path}:{result.line}: {result.message}')
    except (OSError, ValueError, re.error, subprocess.CalledProcessError) as exc:
        print(f'arch_gate: {exc}', file=sys.stderr)
        return 2
    return int(blocked and not args.warn_only)


if __name__ == '__main__':
    sys.exit(main())
