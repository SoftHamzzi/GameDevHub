"""Read a project map from on-disk sources (stdlib only)."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys

def project_root():
    location = Path(__file__).resolve().parent
    return next((p for p in location.parents if (p / '.hub/project-map.json').is_file()),
                Path.cwd().resolve())


def engine_home(root):
    values = json_object(root / '.hub/values.json')
    marker = values.get('ENGINE_PROJECT_FILE')
    if isinstance(marker, str):
        path = (root / marker).resolve()
        if path.is_relative_to(root) and path.is_file():
            return path.parent.parent if path.name == 'ProjectVersion.txt' else path.parent
    for directory in [root, *sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith('.')
                                    and p.resolve() == p)]:
        if (any(directory.glob('*.uproject')) or (directory / 'project.godot').is_file()
                or (directory / 'ProjectSettings/ProjectVersion.txt').is_file()):
            return directory
    return root


def source_directory(root):
    home = engine_home(root)
    return next((path for name in ('Source', 'Assets', 'src', 'scripts')
                 if (path := home / name).is_dir() and path.resolve() == path),
                home if (home / 'project.godot').is_file() else home / 'Source')


def project_name(root):
    config = json_object(root / '.hub/project-map.json')
    if isinstance(config.get('title'), str) and config['title'].strip():
        return config['title']
    home = engine_home(root)
    if project := next(iter(sorted(home.glob('*.uproject'))), None):
        return project.stem
    if match := re.search(r'^config/name\s*=\s*"([^"]+)"\s*$', text(home / 'project.godot'), re.M):
        return match[1]
    if match := re.search(r'^[ \t]*productName:[ \t]*(.+?)\s*$',
                          text(home / 'ProjectSettings/ProjectSettings.asset'), re.M):
        return match[1].strip("'\"") or home.name
    return home.name


ROOT = project_root()
PIPELINE = (
    ('기획', 'designer', '사용자가 정한 규칙을 기획 문서에 기록합니다.'),
    ('계획', 'lead', '바꿀 범위와 확인 방법을 정합니다.'),
    ('구현', 'ue-worker', '나눈 작업 단위별로 코드와 자료를 만듭니다.'),
    ('독립 검토', 'ue-reviewer', '구현한 사람과 다른 역할이 변경을 검토합니다.'),
    ('빌드', 'lead', '리드가 변경을 합쳐 에디터를 빌드합니다.'),
    ('헤드리스 QA', 'ue-qa', '화면 없이 자동 시험을 돌려 결과를 남깁니다.'),
)
ROLE_SUMMARIES = {
    'blender-modeler': '블렌더에서 3D 모델과 재질을 만들고 내보냅니다.',
    'designer': '기획 선택지를 정리하고 사용자의 결정을 리드에게 전합니다.',
    'heavy-worker': '도구와 스크립트의 복잡한 문제를 해결합니다.',
    'setup-reviewer': '작업 방식과 에이전트 설정 변경을 검토합니다.',
    'ue-explorer': '언리얼 코드와 에셋을 읽고 구조를 설명합니다.',
    'ue-qa': '자동 시험과 에디터 확인을 하고 증거를 남깁니다.',
    'ue-reviewer': '계획과 변경 내용에 문제가 없는지 독립적으로 검토합니다.',
    'ue-worker': '언리얼 기능을 작업 단위별로 구현합니다.',
    'web-researcher': '공식 자료를 찾아 새로운 방식의 근거를 정리합니다.',
    'writer': '기획 결정을 바꾸지 않고 문서를 다듬습니다.',
}
DESIGN_STATES = ('확정', '초안', '미정')
RESULTS = ('pass', 'fail', 'unverified', 'human', 'blank', 'other')
DOC_REF = re.compile(r'[\w.-]+\.md(?=$|[^\w.-])', re.I)
HEADING = re.compile(r'^\s*(#{1,6})\s+(.+?)\s*$')
CHECKBOX = re.compile(r'^[-*+]\s+\[([ xX])\]\s+(.*)')
LIST_ITEM = re.compile(r'^(?:\d+[.)]|[-*+])\s+(.*)')
INCLUDE = re.compile(r'^\s*#\s*include\s*(["<])([^">]+)[">]', re.M)
HEADERS = {'.h', '.hh', '.hpp', '.hxx'}
TRANSLATION_UNITS = {'.c', '.cc', '.cpp', '.cxx'}
CODE_SUFFIXES = HEADERS | TRANSLATION_UNITS | {'.cs', '.gd', '.gdshader'}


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


def plain(value):
    return re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', value).replace('**', '').replace('`', '').strip()


def title(body, fallback):
    return next((plain(line[2:]) for line in body.splitlines() if line.startswith('# ')), fallback)


def field(body, key):
    for line in body.splitlines()[:10]:
        match = re.match(rf'^{re.escape(key)}\s*:\s*(.*)', line.replace('**', '').strip())
        if match:
            return match[1].strip()
    return ''


def scalar(value):
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        return json.loads(value)
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def uncomment(value):
    quote, escaped = '', False
    for i, ch in enumerate(value):
        if escaped:
            escaped = False
        elif ch == '\\' and quote == '"':
            escaped = True
        elif quote and ch == quote:
            quote = ''
        elif not quote and ch in "\"'" and (i == 0 or value[i - 1] in ' ,[='):
            quote = ch
        elif not quote and ch == '#' and (i == 0 or value[i - 1].isspace()):
            return value[:i].rstrip()
    return value.rstrip()


def list_value(value):
    if not value or value in ('[]', 'false', 'null'):
        return []
    value = value[1:-1] if value.startswith('[') and value.endswith(']') else value
    return [scalar(item) for item in next(csv.reader([value], skipinitialspace=True)) if item.strip()]


def frontmatter(body):
    match = re.match(r'^---\n(.*?)\n---(?:\n|$)', body, re.S)
    if not match:
        return {}, body
    fields, key = {}, ''
    for line in match[1].splitlines():
        if line.startswith((' ', '\t')) and key and line.lstrip().startswith('- '):
            fields[key] = ', '.join(filter(None, (fields[key], uncomment(line.lstrip()[2:]))))
        elif m := re.match(r'^(\w+):\s*(.*)$', line):
            key = m[1]
            fields[key] = uncomment(m[2])
    return fields, body[match.end():].lstrip()


def model_roles(config):
    roles = {}
    indent = None
    in_roles = False
    for line in config.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if not line[0].isspace():
            in_roles = line.strip() == 'modelRoles:'
            if inline := re.match(r'^(default|defaultModel):\s+(.+)', line):
                roles.setdefault('default', scalar(uncomment(inline[2])))
        elif in_roles and (match := re.match(r'^(\s+)([\w-]+):\s+(.+)$', line)):
            if indent is None:
                indent = len(match[1])
            if len(match[1]) == indent:
                roles[match[2]] = scalar(uncomment(match[3]))
    return roles


def resolve_model(model, roles):
    seen = set()
    while model.startswith('@'):
        role = model[1:]
        if role in seen or role not in roles:
            return None
        seen.add(role)
        model = roles[role]
    return model or None


def read_agents(root):
    config = text(root / '.omp/config.yml')
    roles = model_roles(config)
    default_source = '프로젝트 설정'
    if 'default' not in roles:
        # The repo config explicitly records the Lead default when it delegates that setting to the user layer.
        recorded = re.search(r'Lead runs on global `default` \(([^;,)\s]+)', config)
        if recorded:
            roles['default'] = recorded[1]
            default_source = '저장소 설정에 기록된 기본값'
    agents = []
    role_dirs = ('.omp/agents', '.claude/agents', '.codex/agents', '.hub/mixdog/agents')
    role_dir = next((root / folder for folder in role_dirs if (root / folder).is_dir()), root / role_dirs[0])
    for path in sorted(role_dir.iterdir()) if role_dir.is_dir() else ():
        if not path.is_file() or path.resolve() != path:
            continue
        if path.suffix == '.toml':
            import tomllib
            try:
                definition = tomllib.loads(text(path))
            except ValueError:
                continue
            meta = {key: definition[key] for key in ('name', 'description', 'model')
                    if isinstance(definition.get(key), str)}
            prompt = definition.get('developer_instructions', '')
            if not isinstance(prompt, str):
                prompt = ''
        elif path.suffix == '.md':
            meta, prompt = frontmatter(text(path))
            if 'id' in meta:
                meta.setdefault('name', meta['id'])
        else:
            continue
        if not meta.get('name'):
            continue
        name = scalar(meta['name'])
        model = scalar(meta.get('model', '@default'))
        lists = {key: list_value(meta.get(key, '')) for key in ('tools', 'mcp', 'skills', 'spawns')}
        agents.append(dict(id=name, path=path.relative_to(root).as_posix(), model=model,
                           resolved_model=resolve_model(model, roles), model_source='프로젝트 설정',
                           description=scalar(meta.get('description', '')), memory=meta.get('memory') == 'true',
                           tools_count=len(lists['tools']), summary=ROLE_SUMMARIES.get(name, '세부 역할은 지침에서 볼 수 있습니다.'),
                           prompt=prompt[:5500], prompt_truncated=len(prompt) > 5500, **lists))
    lead_path = next((path for path in ('.omp/AGENTS.md', 'CLAUDE.md', 'AGENTS.md') if (root / path).is_file()), '')
    lead = text(root / lead_path) if lead_path else ''
    # The Lead's tool set depends on the live omp session; the repository does not enumerate its grants.
    agents.insert(0, dict(id='lead', path=lead_path, model='@default', resolved_model=resolve_model('@default', roles),
                          model_source=default_source, description='', summary='기획을 기록하고 일을 나누며 빌드와 검증을 맡습니다.',
                          tools=None, tools_count=None, mcp=None, skills=[], memory=None,
                          spawns=[agent['id'] for agent in agents], prompt=lead[:5500], prompt_truncated=len(lead) > 5500))
    return {'root': 'lead', 'nodes': agents, 'model_roles': roles,
            'edges': [{'source': agent['id'], 'target': target} for agent in agents for target in agent['spawns']],
            'pipeline': [{'title': label, 'agent': pipeline_role(agents, agent), 'summary': summary}
                         for label, agent, summary in PIPELINE]}
 
 
def pipeline_role(agents, role):
    suffix = role.removeprefix('ue-')
    return next((a['id'] for a in agents if a['id'] == suffix or a['id'].endswith('-' + suffix)), role)


def cells(line):
    line = line.strip()
    if not line.startswith('|'):
        return []
    return [value.strip() for value in re.split(r'(?<!\\)\|', line.removeprefix('|').removesuffix('|'))]


def divider(row):
    return all(re.fullmatch(r':?-{2,}:?', cell) for cell in row)


def checklist(body):
    counts = dict.fromkeys(RESULTS, 0)
    result_column = None
    fence = ''
    for line in body.splitlines():
        if boundary := re.match(r'^\s{0,3}(`{3,}|~{3,})', line):
            if not fence:
                fence = boundary[1]
                result_column = None
            elif boundary[1].startswith(fence):
                fence = ''
            continue
        if fence:
            continue
        row = cells(line)
        headings = [column.casefold() for column in row]
        result_header = next((label for label in ('결과', 'result') if label in headings), None)
        if result_header and any(cell == '항목' or cell.startswith(('id', '확인', '검증')) for cell in headings):
            result_column = headings.index(result_header)
        elif not row:
            result_column = None
        elif result_column is not None and len(row) > result_column and not divider(row):
            result = plain(row[result_column]).casefold()
            label = next((name for word, name in (('사람 확인', 'human'), ('통과', 'pass'), ('실패', 'fail'),
                                                  ('미확인', 'unverified'), ('human review', 'human'),
                                                  ('pass', 'pass'), ('fail', 'fail'), ('unverified', 'unverified'))
                          if re.match(re.escape(word) + r'(?=$|[\s(·:.,/])', result)),
                         'blank' if not result else 'other')
            counts[label] += 1
    return counts


def design_questions(body):
    depth = 0
    for line in body.splitlines():
        if heading := HEADING.match(line):
            if depth and len(heading[1]) <= depth:
                depth = 0
            if re.match(r'^(?:\d+\.\s*)?(?:남은 |열린 )?(?:질문|물음)(?:\s*[(（].*)?$', heading[2]):
                depth = len(heading[1])
        elif depth and not line.startswith((' ', '\t')):
            checkbox = CHECKBOX.match(line)
            item = LIST_ITEM.match(line)
            if checkbox:
                if checkbox[1] == ' ':
                    yield plain(checkbox[2])
            elif item and not re.match(r'^(?:없음|모두 답함|답함|닫힘)', item[1]):
                if '?' in item[1] and not re.search(r'답함|답변 완료|확정됨', item[1]):
                    yield plain(item[1])
                elif '미정' in item[1] and not re.search(r'아닌 미정|미정 아님', item[1]):
                    yield plain(item[1])


def plan_phase(status):
    if not status:
        return '표시 없음'
    first = plain(status).split('). ', 1)[0].split('. ', 1)[0]
    if re.search(r'보류|중단|폐기|대체|보관', first) and '진행 중' not in first:
        return '보류·보관'
    if re.search(r'진행 중|구현 중|작업 중|검토 중|검토 대기|빌드 대기', first):
        return '진행 중'
    if re.search(r'완료|구현됨|커밋|종료|닫힘', first):
        return '완료 기록'
    if re.search(r'승인|빌드|구현|양산', first) and not re.search(r'초안|승인 (?:대기|전)', first):
        return '승인·실행'
    return '계획·검토'


def status_board(body, refs):
    keys = {'답을 기다리는 질문': 'questions', '사람 확인': 'human', '진행 중과 다음 빌드': 'in_progress'}
    sections = {key: {'count': 0, 'items': []} for key in keys.values()}
    section, current = None, None
    for line in body.splitlines():
        if line.startswith('## '):
            section = next((key for label, key in keys.items() if line[3:].startswith(label)), None)
            current = None
        elif section:
            if item := CHECKBOX.match(line):
                current = None
                if item[1] == ' ':
                    current = {'title': plain(item[2]), 'detail': [], 'links': refs(item[2])}
                    sections[section]['items'].append(current)
            elif current and line[:1].isspace() and line.strip():
                current['detail'].append(plain(line))
                current['links'] = sorted(set(current['links']).union(refs(line)))
    for section_data in sections.values():
        section_data['count'] = len(section_data['items'])
    return sections


def read_docs(root):
    index = 'DOCS/design/README.md'
    index_body = text(root / index)
    design, plans, bodies = [], [], {}
    index_rows = {}
    for line in index_body.splitlines():
        row = cells(line)
        if len(row) == 3 and (name := DOC_REF.search(row[0])):
            index_rows[name[0]] = (plain(row[1]), plain(row[2]))
    for kind, output in (('design', design), ('plan', plans)):
        for path in sorted((root / 'DOCS' / kind).glob('*.md')):
            if path.name.startswith('_') or path.name == 'README.md' or path.resolve() != path:
                continue
            key = path.relative_to(root).as_posix()
            body = bodies[key] = text(path)
            status = plain(field(body, '상태') or field(body, 'Status'))
            record = dict(path=key, title=title(body, path.stem), id=path.stem.split('_')[0], status=status, links=[])
            if kind == 'design':
                summary, indexed = index_rows.get(path.name, ('', ''))
                category = next((state for source in (status, indexed) for state in DESIGN_STATES
                                 if source.startswith(state)), None)
                if category is None:
                    category = next((match[0] for source in (indexed, status)
                                     if (match := re.search(r'(?<!미)확정|초안|미정', source))), '표시 없음')
                questions = list(design_questions(body))
                record.update(status=status or indexed, category=category, summary=summary,
                              questions=questions, open_questions=len(questions))
            else:
                counts = checklist(body)
                record.update(tier=plain(field(body, '등급') or field(body, 'tier')).split(' (', 1)[0],
                              category=plan_phase(status), checks=counts, total=sum(counts.values()))
            output.append(record)
    docs = {item['path']: item for item in design + plans}
    by_name = {PurePosixPath(key).name.casefold(): key for key in docs}

    def refs(body):
        return sorted({by_name[name.group().casefold()] for name in DOC_REF.finditer(body)
                       if name.group().casefold() in by_name})

    for key, record in docs.items():
        for other in refs(bodies[key]):
            if other.split('/')[1] != key.split('/')[1]:
                record['links'].append(other)
                docs[other]['links'].append(key)
    for record in docs.values():
        record['links'] = sorted(set(record['links']))
    roadmap_path = 'DOCS/ROADMAP.md'
    roadmap = text(root / roadmap_path)
    milestones, schedule = [], []
    section = ''
    notes = defaultdict(list)
    for line in roadmap.splitlines():
        if line.startswith('## '):
            section = line[3:]
        if note := re.match(r'^\*\*주 (\S+)\*\*\s+\(([^)]+)\):\s*(.*)', line):
            notes[note[1]].append([note[2], note[3]])
        elif notes and line.strip() and not line.startswith(('#', '|')) and section == '마일스톤':
            next(reversed(notes.values()))[-1][1] += '\n' + line
        row = cells(line)
        if section == '마일스톤' and len(row) >= 3 and re.fullmatch(r'[A-Z]\d+[a-z]*', row[0]):
            milestones.append({'id': row[0], 'title': plain(row[1]), 'acceptance': plain(row[2]), 'source': row[1:3]})
        elif section.startswith('출시까지 일정') and len(row) >= 3 and row[0] != '기간' and not divider(row):
            schedule.append(dict(period=plain(row[0]), title=plain(row[1]), parallel=plain(row[2]), links=refs(' '.join(row))))
    for item in milestones:
        note_items = notes[item['id']]
        references = refs('\n'.join(item.pop('source') + [note[1] for note in note_items]))
        direct = [plan['path'] for plan in plans if plan['id'] == item['id']]
        item['links'] = sorted(set(references + direct))
        item['details'] = [{'label': label, 'text': plain(note)} for label, note in note_items]
        linked = [docs[path] for path in item['links'] if 'checks' in docs[path]]
        item['progress'] = dict(passed=sum(plan['checks']['pass'] for plan in linked),
                                total=sum(plan['total'] for plan in linked))
    overall = dict.fromkeys(RESULTS, 0)
    for plan in plans:
        for result, count in plan['checks'].items():
            overall[result] += count
    return dict(design=design, plans=plans, index=index, roadmap_path=roadmap_path, milestones=milestones,
                schedule=schedule, status_path='DOCS/STATUS.md', status=status_board(text(root / 'DOCS/STATUS.md'), refs),
                checks=overall, confirmed=sum(doc['category'] == '확정' for doc in design))


def module_of(path):
    return path.partition('/')[0] if '/' in path else 'root'


def read_code(root):
    source = source_directory(root)
    source_rel = source.relative_to(root).as_posix()
    modules, files, basename = {}, {}, defaultdict(list)
    for path in sorted(source.rglob('*')):
        suffix = path.suffix.lower()
        if (suffix not in CODE_SUFFIXES or not path.is_file() or path.resolve() != path
                or any(part.startswith('.') for part in path.relative_to(source).parts)):
            continue
        relative = path.relative_to(source).as_posix()
        key = relative.casefold()
        module = module_of(relative)
        module_path = (source / module).relative_to(root).as_posix() if module != 'root' else source_rel
        group = modules.setdefault(module, dict(id=module, path=module_path, files=[], headers=0, cpp=0, loc=0))
        body = text(path)
        loc = body.count('\n') + bool(body and not body.endswith('\n'))
        group['loc'] += loc
        group['headers' if suffix in HEADERS else 'cpp'] += 1
        group['files'].append(dict(path=path.relative_to(root).as_posix(), name=relative, loc=loc))
        files[key] = (relative, module, INCLUDE.findall(body))
        if suffix in HEADERS:
            basename[path.name.casefold()].append(key)
    adjacency, edges = {}, Counter()
    for key, (_, module, includes) in files.items():
        parent = key.rpartition('/')[0]
        targets = set()
        for delim, header in includes:
            header = header.replace('\\', '/').casefold()
            local = os.path.normpath(f'{parent}/{header}' if parent else header).replace('\\', '/')
            if delim == '"' and local in files and local != key:
                target = local
            elif header in files:
                target = header
            elif len(basename.get(header, ())) == 1:
                target = basename[header][0]
            else:
                continue
            targets.add(target)
            other_module = files[target][1]
            if other_module != module:
                edges[module, other_module] += 1
        adjacency[key] = targets
    counts, no_tests, compiled_units, dep_path = compiler_fan_in(root, source, files)
    if dep_path is None:
        for key, (_, module, _) in files.items():
            if Path(key).suffix not in TRANSLATION_UNITS:
                continue
            compiled_units += 1
            pending, visited = list(adjacency[key]), {key}
            while pending:
                header = pending.pop()
                if header in visited:
                    continue
                visited.add(header)
                if Path(header).suffix in HEADERS:
                    counts[header] += 1
                    if module != 'Tests':
                        no_tests[header] += 1
                pending.extend(adjacency[header] - visited)

    def top(values):
        return [dict(name=files[key][0], path=(source / files[key][0]).relative_to(root).as_posix(),
                     module=files[key][1], count=count)
                for key, count in sorted(values.items(), key=lambda item: (-item[1], item[0]))[:15]]

    return dict(modules=sorted(modules.values(), key=lambda item: (-item['loc'], item['id'])),
                edges=[dict(source=start, target=end, count=count) for (start, end), count in sorted(edges.items())],
                hubs=top(counts), hubs_without_tests=top({key: value for key, value in no_tests.items()
                                                        if files[key][1] != 'Tests'}),
                fan_in_source='compiler' if dep_path else 'includes', fan_in_path=dep_path, translation_units=compiled_units,
                totals=dict(headers=sum(m['headers'] for m in modules.values()), cpp=sum(m['cpp'] for m in modules.values()),
                            loc=sum(m['loc'] for m in modules.values())))


def compiler_fan_in(root, source, files):
    build = source.parent / 'Intermediate/Build'
    source_relative = source.relative_to(root).as_posix().casefold() + '/'
    source_prefix = source.as_posix().casefold() + '/'
    marker = '/' + source_relative

    def key_of(value):
        if not isinstance(value, str):
            return ''
        value = value.casefold().replace('\\', '/')
        if value.startswith(source_prefix):
            return value[len(source_prefix):]
        # Dependency artifacts can outlive a checkout move. Match the project-relative suffix to a live file.
        if marker in value:
            return value.rsplit(marker, 1)[1]
        if value.startswith(source_relative):
            return value[len(source_relative):]
        return value

    by_target = defaultdict(list)
    for dep in build.rglob('*.dep.json'):
        if dep.resolve().is_relative_to(build):
            target = next((p for p in dep.parents if p.name == 'Development'), dep.parent)
            by_target[target].append(dep)
    for directory, dependencies in sorted(by_target.items(), key=lambda item: (-len(item[1]), str(item[0]))):
        by_tu = defaultdict(set)
        for dep in dependencies:
            data = json_object(dep).get('Data', {})
            if not isinstance(data, dict) or not isinstance(data.get('Includes'), list):
                continue
            key = key_of(data.get('Source'))
            if Path(key).suffix not in TRANSLATION_UNITS or key not in files:
                continue
            by_tu[key].update(header for include in data['Includes'] if (header := key_of(include)) in files
                              and Path(header).suffix in HEADERS)
        if by_tu:
            counts, no_tests = Counter(), Counter()
            for tu, headers in by_tu.items():
                counts.update(headers)
                if files[tu][1] != 'Tests':
                    no_tests.update(headers)
            return counts, no_tests, len(by_tu), directory.relative_to(root).as_posix()
    return Counter(), Counter(), 0, None


def build_window(path):
    if os.name != 'nt':
        return 'unknown' if path.exists() else 'closed'
    # The build holds a writer handle with FileShare.Read. Request read access only and do not
    # share writes: if a writer is present Windows reports ERROR_SHARING_VIOLATION (32).
    import ctypes
    from ctypes import wintypes
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                               wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    api.CreateFileW.restype = wintypes.HANDLE
    api.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = api.CreateFileW(str(path), 0x80000000, 0x5, None, 3, 0x80, None)
    if handle not in (None, wintypes.HANDLE(-1).value):
        api.CloseHandle(handle)
        return 'closed'
    error = ctypes.get_last_error()
    return 'open' if error == 32 else 'closed' if error in (2, 3) else 'unknown'


def read_units(root):
    saved = engine_home(root) / 'Saved'
    units_path = saved / 'Units'
    qa = saved / 'QA'
    source = (engine_home(root) / 'Source').relative_to(root).as_posix()
    catalog = build_unit_catalog(root)
    reviews = {}
    for path in (qa / 'reviews').glob('*.json'):
        if match := re.fullmatch(r'(.+?)(?:-r(\d+)|(-esc)(?:-r(\d+))?)\.json', path.name, re.I):
            key = match[1].casefold()
            rank = (bool(match[3]), int(match[4] or match[2] or 0))
            if key not in reviews or rank > reviews[key][0]:
                reviews[key] = (rank, path)
    status = build_window(qa / 'build.lock')
    units = []
    for directory in sorted(units_path.glob('[!_]*')):
        data = json_object(directory / 'unit.json') or json_object(directory / 'meta.json')
        if not data or data.get('state', 'open') not in ('open', 'landed'):
            continue
        name = data.get('id', directory.name)
        state = data.get('state', 'open')
        rec = reviews.get(name.casefold())
        verdict = json_object(rec[1]).get('verdict', 'none') if rec else 'none'
        if verdict not in ('PASS', 'FAIL'):
            verdict = 'none'
        checks = []
        for record in json_object(directory / 'check.json').values():
            if isinstance(record, dict) and record.get('result') and record.get('path'):
                checks.append({key: record.get(key, '') for key in ('path', 'result', 'reason', 'time')})
        checks.sort(key=lambda check: check['path'].casefold())
        owns = [f'{source}/{path}' if not path.startswith(f'{source}/') else path
                for path in data.get('owns', data.get('owned', []))]
        lane = 'landed' if state == 'landed' else verdict.lower() if verdict != 'none' else 'open'
        info = describe_unit(name, data.get('note', ''), owns, data.get('claims', []), lane, bool(checks), status, catalog)
        units.append(dict(id=name, state=state, opened=data.get('opened'), note=data.get('note', ''),
                          claims=data.get('claims', []), owned=owns, blocked_by=data.get('blocked_by', []),
                          checks=checks, check_counts=dict(Counter(check['result'] for check in checks)),
                          review=dict(verdict=verdict, round=rec[0][1] if rec else None,
                                      escalation=rec[0][0] if rec else False,
                                      path=rec[1].relative_to(root).as_posix() if rec else None),
                          lane=lane, **info))
    return dict(units=units, open_count=sum(unit['state'] == 'open' for unit in units), build_window=status,
                units_path=units_path.relative_to(root).as_posix())


def norm_unit_key(token):
    return re.sub(r'[^a-z0-9]+', '', token.casefold())


def clean_md_cell(value):
    value = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', value)
    value = re.sub(r'`([^`]+)`', r'\1', value)
    value = re.sub(r'\s*(?:→|->)\s*주\s+\S+', '', value)
    return re.sub(r'\s+', ' ', value).strip()


def build_unit_catalog(root):
    plans = {}
    entries = {}
    wildcards = {}
    details = {}
    plan_dir = root / 'DOCS/plan'
    if not plan_dir.is_dir():
        return dict(plans=plans, entries=entries, wildcards=wildcards, details=details)
    for path in sorted(plan_dir.glob('*.md')):
        if '_' not in path.stem:
            continue
        plan_id = path.stem.split('_', 1)[0]
        pkey = plan_id.casefold()
        rel = path.relative_to(root).as_posix()
        content = text(path)
        lines = content.splitlines()
        title = next((m[2].strip() for line in lines if (m := HEADING.match(line)) and m[1] == '#'), path.stem)
        title = clean_md_cell(title)
        is_aux = '소유목록' in path.stem
        if pkey not in plans or (plans[pkey]['is_aux'] and not is_aux):
            plans[pkey] = dict(plan_id=plan_id, plan_title=title, plan_path=rel, is_aux=is_aux)
        in_unit_table = False
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('|'):
                cells = [cell.strip() for cell in stripped.strip('|').split('|')]
                if len(cells) >= 2 and cells[0] in ('단위', '단계'):
                    in_unit_table = True
                    continue
                if in_unit_table and all(re.fullmatch(r'[:\- ]+', c or '-') for c in cells):
                    continue
                if in_unit_table and len(cells) >= 2:
                    code_raw = clean_md_cell(cells[0])
                    desc = clean_md_cell(cells[1])
                    if code_raw and desc:
                        if code_raw.endswith(('…', '...')):
                            prefix = re.sub(r'(?:…|\.\.\.)$', '', code_raw).strip()
                            prefix_group = re.match(r'^([a-zA-Z]+\d*)', prefix)
                            if prefix_group:
                                wildcards[(pkey, prefix_group[1].casefold())] = dict(
                                    title_ko=desc, detail_ko=desc, plan_path=rel, plan_title=title)
                        else:
                            ukey = norm_unit_key(code_raw)
                            if ukey and (pkey, ukey) not in entries:
                                entries[(pkey, ukey)] = dict(title_ko=desc, plan_path=rel, plan_title=title)
                    continue
            else:
                in_unit_table = False
            if match := re.match(r'^###\s+([A-Za-z]\w*(?:[-_]\w+)*)\s*(?:—|--|-|:)\s*(.+?)\s*$', stripped):
                ukey = norm_unit_key(match[1])
                if ukey:
                    entries[(pkey, ukey)] = dict(title_ko=clean_md_cell(match[2]), plan_path=rel, plan_title=title)
            elif match := re.match(r'^-\s+([A-Za-z]\d+[a-z]?)(?:\([^)]*\))?:\s*(.+?)\s*$', stripped):
                ukey = norm_unit_key(match[1])
                if ukey and (pkey, ukey) not in details:
                    details[(pkey, ukey)] = clean_md_cell(match[2])
    return dict(plans=plans, entries=entries, wildcards=wildcards, details=details)


def summarize_paths_ko(owned, claims):
    paths = list(owned) + list(claims)
    if not paths:
        return ''
    folders = []
    for path in paths:
        parts = PurePosixPath(path).parts
        folder = '/'.join(parts[:2]) if len(parts) > 2 else parts[0] if parts else path
        if folder not in folders:
            folders.append(folder)
    head = ', '.join(folders[:3]) + (f' 외 {len(folders) - 3}곳' if len(folders) > 3 else '')
    return f'{head} 영역 파일 {len(paths)}개'


def describe_unit(name, note, owned, claims, lane, has_checks, build_status, catalog):
    low = name.casefold()
    plan = None
    token = ''
    for pkey in sorted(catalog['plans'], key=len, reverse=True):
        if low.startswith(pkey) and (len(low) == len(pkey) or not low[len(pkey)].isdigit() or not pkey[-1].isdigit()):
            plan = catalog['plans'][pkey]
            token = name[len(pkey):].lstrip('_- ')
            break
    plan_id = plan['plan_id'] if plan else ''
    plan_title = plan['plan_title'] if plan else ''
    plan_path = plan['plan_path'] if plan else None
    title_ko = ''
    detail_ko = ''
    if plan:
        pkey = plan_id.casefold()
        ukey = norm_unit_key(token)
        entry = catalog['entries'].get((pkey, ukey))
        if not entry and ukey:
            for (ek_plan, ek_unit), val in sorted(catalog['entries'].items(), key=lambda kv: len(kv[0][1]), reverse=True):
                if ek_plan == pkey and ek_unit and ukey.startswith(ek_unit):
                    entry = val
                    break
        if entry:
            title_ko = entry['title_ko']
            if entry.get('plan_path'):
                plan_path = entry['plan_path']
        detail_ko = catalog['details'].get((pkey, ukey), '')
        if not detail_ko and ukey:
            group = re.match(r'^([a-z]+\d*)', ukey)
            if group and (pkey, group[1]) in catalog['wildcards']:
                wc = catalog['wildcards'][(pkey, group[1])]
                detail_ko = wc['detail_ko']
                if not title_ko:
                    title_ko = wc['title_ko']
    if not title_ko:
        title_ko = summarize_paths_ko(owned, claims) or (plan_title or '작업 단위')
    stage_map = {
        'landed': '합쳐짐 · 지금 빌드 컴파일 진행 중' if build_status == 'open' else '합쳐짐 · 다음 빌드 반영 대기 중',
        'pass': '독립 검토 통과 · 합침 대기 중',
        'fail': '검토 실패 · 지적 사항 수정 필요',
        'open': '미러에서 수정·구문 검사 진행 중' if has_checks else '에이전트가 미러에서 코드 작업 중',
    }
    stage_ko = stage_map.get(lane, '진행 중')
    scope = summarize_paths_ko(owned, claims)
    parts = []
    if plan_title:
        parts.append(f'「{plan_title}」 계획의 작업입니다.')
    if detail_ko and detail_ko != title_ko:
        parts.append(detail_ko)
    elif title_ko and title_ko != scope:
        parts.append(f'주요 내용: {title_ko}.')
    if scope:
        parts.append(f'대상 범위: {scope}.')
    summary_ko = ' '.join(parts) if parts else (note or '계획 문서에서 상세 내용을 확인하세요.')
    return dict(plan_id=plan_id, plan_title=plan_title, plan_path=plan_path,
                title_ko=title_ko, summary_ko=summary_ko, stage_ko=stage_ko)


def snapshot(root=ROOT):
    root = Path(root).resolve()
    return dict(schema=1, project=project_name(root), generated_at=datetime.now().astimezone().isoformat(timespec='seconds'),
                agents=read_agents(root), design_plan=read_docs(root), code_arch=read_code(root), live_units=read_units(root))


def main():
    parser = argparse.ArgumentParser(description='Read a GameDevHub ProjectMap snapshot.')
    parser.add_argument('--project', type=Path, default=ROOT, help='project repository root')
    parser.add_argument('--json', action='store_true', help='한 줄 JSON으로 표시')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(snapshot(args.project), ensure_ascii=False, indent=None if args.json else 2,
                     separators=(',', ':') if args.json else None))


if __name__ == '__main__':
    main()
