"""Read one project's design, plans, units, agents and code from disk (stdlib only)."""

from collections import Counter, defaultdict
import csv
from datetime import date, datetime
import json
import os
from pathlib import Path, PurePosixPath
import re
import time
from urllib.parse import unquote

from hub_i18n import msg
from project import json_object, text, under
from reviews import INBOXES
import trust

PIPELINE = (
    (msg('step_design'), 'designer', msg('step_design_text')),
    (msg('step_plan'), 'lead', msg('step_plan_text')),
    (msg('step_build'), 'ue-worker', msg('step_build_text')),
    (msg('step_review'), 'ue-reviewer', msg('step_review_text')),
    (msg('step_compile'), 'lead', msg('step_compile_text')),
    (msg('step_qa'), 'ue-qa', msg('step_qa_text')),
)
ROLE_SUMMARIES = {
    'blender-modeler': msg('role_blender_modeler'),
    'designer': msg('role_designer'),
    'heavy-worker': msg('role_heavy_worker'),
    'setup-reviewer': msg('role_setup_reviewer'),
    'ue-explorer': msg('role_explorer'),
    'ue-qa': msg('role_qa'),
    'ue-reviewer': msg('role_reviewer'),
    'ue-worker': msg('role_worker'),
    'web-researcher': msg('role_researcher'),
    'writer': msg('role_writer'),
}
# Korean and English words below are what project documents say. They are read, never shown, so they are not translated.
DESIGN_STATE = re.compile(r'(?P<confirmed>(?<!미)확정|(?<!not )\b(?:confirmed|final)\b)|(?P<draft>초안|\bdraft\b)|(?P<undecided>미정|\b(?:undecided|tbd)\b)', re.I)
CHECKLIST_KEYS = ('id', '항목', '확인', '검증', 'check', 'item', 'criterion', 'test')
CHECK_RESULTS = (('human', r'사람 확인|human'), ('pass', r'통과|pass(?:ed)?'), ('fail', r'실패|fail(?:ed)?'), ('unverified', r'미확인|unverified|not verified'))
STATUS_SECTIONS = (('questions', r'답을 기다리는 질문|(?:open )?questions\b'), ('human', r'사람 확인|human checks?\b'), ('in_progress', r'진행 중|in progress\b'))
RESULTS = ('pass', 'fail', 'unverified', 'human', 'blank', 'other')
DOC_REF = re.compile(r'[\w.-]+\.md(?=$|[^\w.-])', re.I)
HEADING = re.compile(r'^\s*(#{1,6})\s+(.+?)\s*$')
CHECKBOX = re.compile(r'^[-*+]\s+\[([ xX])\]\s+(.*)')
LIST_ITEM = re.compile(r'^(?:\d+[.)]|[-*+])\s+(.*)')
INCLUDE = re.compile(r'^\s*#\s*include\s*(["<])([^">]+)[">]', re.M)
HEADERS = {'.h', '.hh', '.hpp', '.hxx'}
TRANSLATION_UNITS = {'.c', '.cc', '.cpp', '.cxx'}
CODE_SUFFIXES = HEADERS | TRANSLATION_UNITS | {'.cs', '.gd', '.gdshader'}
PICTURE_SUFFIXES = ('.png', '.jpg', '.jpeg', '.webp', '.gif')
PICTURE_REF = re.compile(r'\]\(<?([^)<>\n]+?\.(?:png|jpe?g|webp|gif))>?(?:\s+"[^"\n]*")?\)|`([^`\n]+?\.(?:png|jpe?g|webp|gif))`', re.I)
# What a document is about, for the icon of one without a picture. The word that comes first in its title decides.
SUBJECTS = {
    'creature': re.compile(r'몬스터|괴물|보스|\b(?:monsters?|creatures?|enem(?:y|ies)|boss(?:es)?)\b', re.I),
    'sound': re.compile(r'소리|음악|배경음|노래|음성|무전|\b(?:sounds?|music|audio|voice|radio|horns?|songs?)\b', re.I),
    'vehicle': re.compile(r'차량|자동차|트럭|카트|버스|(?<![가-힣])배(?=[와가는를의 ]|$)|뱃길|\b(?:vehicles?|cars?|trucks?|carts?|boats?|ships?)\b', re.I),
    'person': re.compile(r'캐릭터|플레이어|애니메이션|동작|로봇|\b(?:characters?|players?|animations?|heroes|robots?)\b', re.I),
    'money': re.compile(r'지갑|경제|시세|상점|판매|정산|티켓|(?<![가-힣])돈|\b(?:money|wallet|economy|shops?|stores?|prices?|tickets?|sales?)\b', re.I),
    'home': re.compile(r'가구|기지|로비|숙소|(?<![가-힣])집|\b(?:home|house|base|lobby|furniture|rooms?)\b', re.I),
    'map': re.compile(r'지도|(?<![가-힣])맵|(?<![가-힣])층|타워|구역|항구|\b(?:maps?|levels?|world|floors?|tower|routes?|harbou?rs?)\b', re.I),
    'light': re.compile(r'조명|불빛|등대|랜턴|밝기|(?<![가-힣])[빛밤]|\b(?:lights?|lighting|lamps?|lanterns?|night|lighthouses?)\b', re.I),
    'weapon': re.compile(r'무기|공격|폭탄|수류탄|타격|전투|\b(?:weapons?|combat|attacks?|guns?|bombs?|fight(?:ing)?)\b', re.I),
    'machine': re.compile(r'자판기|기계|엘리베이터|장치|전선|플러그|레버|\b(?:machines?|elevators?|devices?|wires?|engine)\b', re.I),
    'screen': re.compile(r'화면|메뉴|단추|버튼|글꼴|\b(?:ui|hud|menus?|screens?|interface|buttons?)\b', re.I),
    'save': re.compile(r'저장|이어하기|일지|\b(?:saves?|saving|log)\b', re.I),
    'network': re.compile(r'네트워크|동기화|멀티플레이|협동|접속|\b(?:network(?:ing)?|multiplayer|sync|co-?op|online|steam)\b', re.I),
    'look': re.compile(r'그림체|화풍|재질|효과|모델|모습|사진|(?<![가-힣])색|\b(?:look|style|art|colou?rs?|materials?|effects?|vfx|photo|models?)\b', re.I),
    'weather': re.compile(r'날씨|폭풍|\b(?:weather|storms?|rain|snow|fog)\b', re.I),
    'item': re.compile(r'아이템|물건|카드|가방|상자|\b(?:items?|objects?|cards?|bags?|inventory|crates?)\b', re.I),
    'tool': re.compile(r'성능|구조|도구|기술|자동화|\b(?:performance|tools?|tech(?:nical)?|refactor(?:ing)?|pipeline|setup)\b', re.I),
}
FACT_LINE = re.compile(r'^\s*\**(?:상태|등급|검토|status|tier|review)\**\s*:', re.I)
DAY = re.compile(r'(?:(\d{4})\s*[-./]\s*)?(\d{1,2})\s*[-./]\s*(\d{1,2})')


def plain(value):
    return re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', value).replace('**', '').replace('`', '').strip()


def title(body, fallback):
    return next((plain(line[2:]) for line in body.splitlines() if line.startswith('# ')), fallback)


def field(body, key):
    for line in body.splitlines()[:10]:
        match = re.match(rf'^(?:{key})\s*:\s*(.*)', line.replace('**', '').strip(), re.I)
        if match:
            return match[1].strip()
    return ''


def subject(name):
    """The name before the colon says it best; the rest of the title helps when that says nothing."""
    for part in (name.partition(':')[0], name):
        if found := [(match.start(), kind) for kind, words in SUBJECTS.items() if (match := words.search(part))]:
            return min(found)[1]
    return ''


def fact_lines(body):
    """The lines at the top of a document that are its status and other facts, not its text."""
    return [line for line in body.splitlines()[:12] if FACT_LINE.match(line)]


def picture_refs(body):
    """Pictures a document shows or links, as they are written."""
    return list(dict.fromkeys(shown or linked for shown, linked in PICTURE_REF.findall(body)))


def find_picture(project, document, name):
    """The file a document means. It may be written from the document, the project, its engine folder or its documents folder."""
    name = unquote(name).replace('\\', '/').strip()
    if ':' in name or name.startswith('/') or not name.lower().endswith(PICTURE_SUFFIXES) or any(part.startswith('.') and part != '..' for part in name.removeprefix('./').split('/')):
        return None
    root = project.root
    for folder in dict.fromkeys((PurePosixPath(document).parent.as_posix(), '.', project.engine_dir, project.docs)):
        try:
            path = trust.within(root, f'{folder}/{name}')
            if path and path.is_file() and not any(part.startswith('.') for part in path.relative_to(root).parts):
                return path
        except OSError:  # Not a name this system can have.
            return None
    return None


COVERS = {}


def cover(project, document, body):
    """The first picture of a document that is there, with a stamp that changes when the file does. Its file is looked for
    when the document changes and once a minute, because a project names thousands of them."""
    key, words = (project.root, document), hash(body)
    known = COVERS.get(key)
    if known is None or known[0] != words or time.monotonic() > known[1]:
        path, name = next(((path, name) for name in picture_refs(body)[:12] if (path := find_picture(project, document, name))), (None, ''))
        known = COVERS[key] = words, time.monotonic() + 60, path and dict(name=name, stamp=path.stat().st_mtime_ns)
    return known[2]


def schedule_state(rows, today):
    """Mark each stretch as past, now or later. A plan rarely writes the year, so the years that put the whole plan nearest to today are used."""
    def spans(year):
        before, found = None, []
        for row in rows:
            days = []
            for written, month, day in DAY.findall(row['period'])[:2]:
                last = days[-1] if days else before
                try:
                    at = date(int(written or (last.year if last else year)), int(month), int(day))
                    if not written and last and at < last:
                        at = at.replace(year=at.year + 1)
                except ValueError:
                    continue
                days.append(at)
            found.append((days[0], days[-1]) if days else None)
            before = days[0] if days else before
        return found

    def distance(found):
        dated = [span for span in found if span]
        first, last = min(span[0] for span in dated), max(span[1] for span in dated)
        return max((first - today).days, (today - last).days, 0)

    if any(spans(today.year)):
        for row, span in zip(rows, min(map(spans, (today.year, today.year - 1, today.year + 1)), key=distance)):
            row['when'] = '' if not span else 'past' if span[1] < today else 'later' if span[0] > today else 'now'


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


def read_agents(project):
    root = project.root
    config = text(root / '.omp/config.yml')
    roles = model_roles(config)
    default_source = msg('model_from_project')
    if 'default' not in roles:
        # The repo config explicitly records the Lead default when it delegates that setting to the user layer.
        recorded = re.search(r'Lead runs on global `default` \(([^;,)\s]+)', config)
        if recorded:
            roles['default'] = recorded[1]
            default_source = msg('model_from_record')
    agents = []
    role_dir = root / project.agents
    for path in sorted(role_dir.iterdir()) if role_dir.is_dir() else ():
        if not trust.is_file(path):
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
        # Claude Code grants an MCP server through its tool names: mcp__<server>__<tool or *>.
        servers = [tool.split('__')[1] for tool in lists['tools'] if tool.startswith('mcp__')]
        lists['tools'] = [tool for tool in lists['tools'] if not tool.startswith('mcp__')]
        lists['mcp'] = list(dict.fromkeys(lists['mcp'] + servers))
        agents.append(dict(id=name, path=path.relative_to(root).as_posix(), model=model,
                           resolved_model=resolve_model(model, roles), model_source=msg('model_from_project'),
                           description=scalar(meta.get('description', '')), memory=meta.get('memory') == 'true',
                           tools_count=len(lists['tools']), summary=ROLE_SUMMARIES.get(name, msg('role_unknown')),
                           prompt=prompt[:5500], prompt_truncated=len(prompt) > 5500, **lists))
    lead = text(root / project.lead) if project.lead else ''
    # The Lead's tool set depends on the live omp session; the repository does not enumerate its grants.
    agents.insert(0, dict(id='lead', path=project.lead, model='@default', resolved_model=resolve_model('@default', roles),
                          model_source=default_source, description='', summary=msg('role_lead'),
                          tools=None, tools_count=None, mcp=None, skills=[], memory=None,
                          spawns=[agent['id'] for agent in agents], prompt=lead[:5500], prompt_truncated=len(lead) > 5500))
    return {'root': 'lead', 'nodes': agents, 'model_roles': roles,
            'edges': [{'source': agent['id'], 'target': target} for agent in agents for target in agent['spawns']],
            'pipeline': [{'title': label, 'agent': pipeline_role(agents, agent), 'summary': summary}
                         for label, agent, summary in PIPELINE]}
 
 
def pipeline_role(agents, role):
    """The project's own role for a pipeline step; the Lead covers a step no role is installed for."""
    names = [agent['id'] for agent in agents]
    suffix = role.removeprefix('ue-')
    return role if role in names else next((name for name in names if name == suffix or name.endswith('-' + suffix)), 'lead')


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
        if result_header and any(cell.startswith(CHECKLIST_KEYS) for cell in headings):
            result_column = headings.index(result_header)
        elif not row:
            result_column = None
        elif result_column is not None and len(row) > result_column and not divider(row):
            result = plain(row[result_column]).casefold()
            label = next((name for name, words in CHECK_RESULTS if re.match(rf'(?:{words})(?=$|[\s(·:.,/])', result)),
                         'blank' if not result else 'other')
            counts[label] += 1
    return counts


def design_questions(body):
    depth = 0
    for line in body.splitlines():
        if heading := HEADING.match(line):
            if depth and len(heading[1]) <= depth:
                depth = 0
            if re.match(r'^(?:\d+\.\s*)?(?:(?:남은 |열린 )?(?:질문|물음)|(?:open |remaining )?questions?)(?:\s*[(（].*)?$', heading[2], re.I):
                depth = len(heading[1])
        elif depth and not line.startswith((' ', '\t')):
            checkbox = CHECKBOX.match(line)
            item = LIST_ITEM.match(line)
            if checkbox:
                if checkbox[1] == ' ':
                    yield plain(checkbox[2])
            elif item and not re.match(r'^(?:없음|모두 답함|답함|닫힘|(?:none|all answered|answered|closed)\s*(?:$|[.:,(]))', item[1], re.I):
                if '?' in item[1] and not re.search(r'답함|답변 완료|확정됨|\b(?:answered|decided|resolved)\s*(?:$|[.:,)])', item[1], re.I):
                    yield plain(item[1])
                elif re.search(r'미정|\b(?:undecided|tbd)\b', item[1], re.I) and not re.search(r'아닌 미정|미정 아님', item[1]):
                    yield plain(item[1])


# A closed or shelved plan is a record: its failed rows are what happened then, not work waiting now.
PAST_PHASES = ('closed', 'shelved')


def plan_phase(status):
    if not status:
        return 'none'
    first = plain(status).split('). ', 1)[0].split('. ', 1)[0].casefold()
    if (re.search(r'보류|중단|폐기|대체|보관|\b(?:on hold|shelved|paused|cancell?ed|dropped|superseded|archived|deferred)\b', first)
            and not re.search(r'진행 중|\bin progress\b', first)):
        return 'shelved'
    if re.search(r'진행 중|구현 중|작업 중|검토 중|검토 대기|빌드 대기|\b(?:in progress|under way|in review|(?:waiting for|awaiting) (?:review|build))\b', first):
        return 'active'
    if re.search(r'완료|구현됨|커밋|종료|닫힘|(?<!not )\b(?:completed?|done|finished|implemented|closed|shipped|released)\b', first):
        return 'closed'
    if (re.search(r'승인|빌드|구현|양산|(?<!not )\b(?:approved|building|implementing)\b', first)
            and not re.search(r'초안|승인 (?:대기|전)|\bdraft\b', first)):
        return 'approved'
    return 'planning'


def status_board(body, refs):
    sections = {key: {'count': 0, 'items': []} for key, _ in STATUS_SECTIONS}
    section, current = None, None
    for line in body.splitlines():
        if line.startswith('## '):
            section = next((key for key, words in STATUS_SECTIONS if re.match(words, line[3:], re.I)), None)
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


def read_docs(project):
    root = project.root
    index = under(project.design, 'README.md')
    index_body = text(root / index)
    design, plans, bodies = [], [], {}
    index_rows = {}
    for line in index_body.splitlines():
        row = cells(line)
        if len(row) == 3 and (name := DOC_REF.search(row[0])):
            index_rows[name[0]] = (plain(row[1]), plain(row[2]))
    for kind, output in ((project.design, design), (project.plans, plans)):
        for path in sorted((root / kind).glob('*.md')):
            if path.name.startswith('_') or path.name == 'README.md' or not trust.is_file(path):
                continue
            key = path.relative_to(root).as_posix()
            body = bodies[key] = text(path)
            status = plain(field(body, '상태|status'))
            name = title(body, path.stem)
            record = dict(path=key, title=name, id=path.stem.split('_')[0], status=status, links=[],
                          subject=subject(name), cover=cover(project, key, body))
            if output is design:
                summary, indexed = index_rows.get(path.name, ('', ''))
                state = DESIGN_STATE.match(status) or DESIGN_STATE.match(indexed) or DESIGN_STATE.search(indexed) or DESIGN_STATE.search(status)
                category = state.lastgroup if state else 'none'
                questions = list(design_questions(body))
                record.update(status=status or indexed, category=category, summary=summary,
                              questions=questions, open_questions=len(questions))
            else:
                counts = checklist(body)
                record.update(tier=plain(field(body, '등급|tier')).split(' (', 1)[0],
                              category=(phase := plan_phase(status)), past=phase in PAST_PHASES, checks=counts, total=sum(counts.values()))
            output.append(record)
    docs = {item['path']: item for item in design + plans}
    by_name = {PurePosixPath(key).name.casefold(): key for key in docs}

    def refs(body):
        return sorted({by_name[name.group().casefold()] for name in DOC_REF.finditer(body)
                       if name.group().casefold() in by_name})

    for key, record in docs.items():
        for other in refs(bodies[key]):
            if ('checks' in docs[other]) != ('checks' in record):
                record['links'].append(other)
                docs[other]['links'].append(key)
    for record in docs.values():
        record['links'] = sorted(set(record['links']))
    roadmap = text(root / project.roadmap)
    milestones, schedule = [], []
    section = None
    notes = defaultdict(list)
    for line in roadmap.splitlines():
        if line.startswith('## '):
            section = ('milestones' if re.fullmatch(r'마일스톤|milestones?', line[3:].strip(), re.I)
                       else 'schedule' if re.match(r'출시까지 일정|(?:release )?schedule\b', line[3:], re.I) else None)
        if note := re.match(r'^\*\*(?:주|note) (\S+)\*\*\s+\(([^)]+)\):\s*(.*)', line, re.I):
            notes[note[1]].append([note[2], note[3]])
        elif notes and line.strip() and not line.startswith(('#', '|')) and section == 'milestones':
            next(reversed(notes.values()))[-1][1] += '\n' + line
        row = cells(line)
        if section == 'milestones' and len(row) >= 3 and re.fullmatch(r'[A-Z]\d+[a-z]*', row[0]):
            milestones.append({'id': row[0], 'title': plain(row[1]), 'acceptance': plain(row[2]), 'source': row[1:3]})
        elif section == 'schedule' and len(row) >= 3 and row[0].casefold() not in ('기간', 'period', 'dates') and not divider(row):
            schedule.append(dict(period=plain(row[0]), title=plain(row[1]), parallel=plain(row[2]), links=refs(' '.join(row)), when=''))
    schedule_state(schedule, date.today())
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
    past_failures = 0
    for plan in plans:
        if plan['past']:
            past_failures += plan['checks']['fail']
            continue
        for result, count in plan['checks'].items():
            overall[result] += count
    return dict(design=design, plans=plans, design_path=project.design, plans_path=project.plans, index=index,
                roadmap_path=project.roadmap, milestones=milestones, schedule=schedule, status_path=project.status,
                status=status_board(text(root / project.status), refs), checks=overall, past_failures=past_failures,
                confirmed=sum(doc['category'] == 'confirmed' for doc in design))


def module_of(path):
    return path.partition('/')[0] if '/' in path else 'root'


def in_tests(module):
    return module.rpartition('/')[2] == 'Tests'


PARSED = {}


def parsed(path, parse, *context):
    """Reuse what was read from a file until the file changes. A file that could not be read is tried again."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return parse(path)
    stamp = (info.st_mtime_ns, info.st_size, *context)
    known = PARSED.get(path)
    if known and known[0] == stamp:
        return known[1]
    value = parse(path)
    if value:
        PARSED[path] = (stamp, value)
    return value


def read_source(path):
    body = text(path)
    return body.count('\n') + bool(body and not body.endswith('\n')), INCLUDE.findall(body)


def read_code(project):
    """Map every code folder. File keys are lower-case project paths; includes resolve from any code folder."""
    root = project.root
    modules, files, basename, search = {}, {}, defaultdict(list), []
    for folder in project.code:
        source = root / folder
        paths = sorted(path for path in trust.files(source)
                       if path.suffix.lower() in CODE_SUFFIXES and not any(part.startswith('.') for part in path.relative_to(source).parts))
        folders = {parts[0] for path in paths if len(parts := path.relative_to(source).parts) > 1}
        # A single game module holds every folder worth mapping, so read one level deeper.
        home = source / next(iter(folders)) if len(folders) == 1 else source
        if not any(path.is_relative_to(home) and path.parent != home for path in paths):
            home = source
        search += [f'{base.relative_to(root).as_posix().casefold()}/'.removeprefix('./') for base in (home, source)]
        # With several code folders, each one's modules carry its name.
        label = source.parent.name if source.name in ('Source', 'src') and source.parent != root else source.name
        for path in paths:
            relative = path.relative_to(root).as_posix()
            if (key := relative.casefold()) in files:
                continue
            name = path.relative_to(home if path.is_relative_to(home) else source).as_posix()
            module = module_of(name)
            module_path = (home / module if module != 'root' else home).relative_to(root).as_posix()
            if len(project.code) > 1:
                module = label if module == 'root' else f'{label}/{module}'
            loc, includes = parsed(path, read_source)
            group = modules.setdefault(module, dict(id=module, path=module_path, files=[], headers=0, cpp=0, loc=0))
            header = path.suffix.lower() in HEADERS
            group['loc'] += loc
            group['headers' if header else 'cpp'] += 1
            group['files'].append(dict(path=relative, name=name, loc=loc))
            files[key] = (relative, name, module, includes)
            if header:
                basename[path.name.casefold()].append(key)
    adjacency, edges = {}, Counter()
    for key, (_, _, module, includes) in files.items():
        parent = key.rpartition('/')[0]
        targets = set()
        for delim, header in includes:
            header = header.replace('\\', '/').casefold()
            local = os.path.normpath(f'{parent}/{header}' if parent else header).replace('\\', '/')
            if delim == '"' and local in files and local != key:
                target = local
            elif found := next((prefix + header for prefix in search if prefix + header in files), None):
                target = found
            elif len(basename.get(header, ())) == 1:
                target = basename[header][0]
            else:
                continue
            targets.add(target)
            other_module = files[target][2]
            if other_module != module:
                edges[module, other_module] += 1
        adjacency[key] = targets
    counts, no_tests, compiled_units, dep_path = compiler_fan_in(project, files)
    if dep_path is None:
        for key, (_, _, module, _) in files.items():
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
                    if not in_tests(module):
                        no_tests[header] += 1
                pending.extend(adjacency[header] - visited)

    def top(values):
        return [dict(name=files[key][1], path=files[key][0], module=files[key][2], count=count)
                for key, count in sorted(values.items(), key=lambda item: (-item[1], item[0]))[:15]]

    return dict(modules=sorted(modules.values(), key=lambda item: (-item['loc'], item['id'])), folders=list(project.code),
                edges=[dict(source=start, target=end, count=count) for (start, end), count in sorted(edges.items())],
                hubs=top(counts), hubs_without_tests=top({key: value for key, value in no_tests.items() if not in_tests(files[key][2])}),
                fan_in_source='compiler' if dep_path else 'includes', fan_in_path=dep_path, translation_units=compiled_units,
                totals=dict(headers=sum(m['headers'] for m in modules.values()), cpp=sum(m['cpp'] for m in modules.values()),
                            loc=sum(m['loc'] for m in modules.values())))


def compiler_fan_in(project, files):
    root = project.root
    build = trust.within(root, f'{project.engine_dir}/Intermediate/Build')
    if build is None:
        return Counter(), Counter(), 0, None
    folders = tuple('' if folder == '.' else f'{folder.casefold()}/' for folder in project.code)
    root_prefix = root.as_posix().casefold() + '/'

    def key_of(value):
        """The project path of a recorded file, or an empty string for a file outside the code folders."""
        if not isinstance(value, str):
            return ''
        value = value.casefold().replace('\\', '/').removeprefix(root_prefix)
        if value.startswith(folders):
            return value
        # Dependency artifacts can outlive a checkout move. Match the project-relative suffix to a live file.
        return next((folder + value.rsplit(f'/{folder}', 1)[1] for folder in folders if folder and f'/{folder}' in value), '')

    def read_record(path):
        data = json_object(path).get('Data', {})
        if not isinstance(data, dict) or not isinstance(data.get('Includes'), list):
            return None
        # Engine headers are most of a record; keep only what the map can use.
        return key_of(data.get('Source')), frozenset(key for include in data['Includes'] if (key := key_of(include)).endswith(tuple(HEADERS)))

    by_target = defaultdict(list)
    for dep in trust.files(build):
        if not dep.name.endswith('.dep.json'):
            continue
        target = next((p for p in dep.parents if p.name == 'Development'), dep.parent)
        by_target[target].append(dep)
    for directory, dependencies in sorted(by_target.items(), key=lambda item: (-len(item[1]), str(item[0]))):
        by_tu = defaultdict(set)
        for dep in dependencies:
            key, headers = parsed(dep, read_record, root_prefix, folders) or ('', ())
            if key in files and Path(key).suffix in TRANSLATION_UNITS:
                by_tu[key].update(header for header in headers if header in files)
        if by_tu:
            counts, no_tests = Counter(), Counter()
            for tu, headers in by_tu.items():
                counts.update(headers)
                if not in_tests(files[tu][2]):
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


def read_units(project):
    root = project.root
    source = under(project.engine_dir, 'Source')
    catalog = build_unit_catalog(project)
    reviews = {}
    for path in (root / project.reviews).glob('*.json'):
        if match := re.fullmatch(r'(.+?)(?:-r(\d+)|(-esc)(?:-r(\d+))?)\.json', path.name, re.I):
            key = match[1].casefold()
            rank = (bool(match[3]), int(match[4] or match[2] or 0))
            if key not in reviews or rank > reviews[key][0]:
                reviews[key] = (rank, path)
    status = build_window(root / project.build_lock)
    units = []
    for directory in sorted((root / project.units).glob('[!_]*')):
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
        info = describe_unit(project, name, data.get('note', ''), owns, data.get('claims', []), lane, bool(checks), status, catalog)
        units.append(dict(id=name, state=state, opened=data.get('opened'), note=data.get('note', ''),
                          claims=data.get('claims', []), owned=owns, blocked_by=data.get('blocked_by', []),
                          checks=checks, check_counts=dict(Counter(check['result'] for check in checks)),
                          review=dict(verdict=verdict, round=rec[0][1] if rec else None,
                                      escalation=rec[0][0] if rec else False,
                                      path=rec[1].relative_to(root).as_posix() if rec else None),
                          lane=lane, **info))
    return dict(units=units, open_count=sum(unit['state'] == 'open' for unit in units), build_window=status,
                units_path=project.units)


def norm_unit_key(token):
    return re.sub(r'[^a-z0-9]+', '', token.casefold())


def clean_md_cell(value):
    value = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', value)
    value = re.sub(r'`([^`]+)`', r'\1', value)
    value = re.sub(r'\s*(?:→|->)\s*(?:주|note)\s+\S+', '', value, flags=re.I)
    return re.sub(r'\s+', ' ', value).strip()


def build_unit_catalog(project):
    root = project.root
    plans = {}
    entries = {}
    wildcards = {}
    details = {}
    plan_dir = root / project.plans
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
        if '<' in title:  # A form to copy, not a plan.
            continue
        is_aux = '소유목록' in path.stem
        if pkey not in plans or (plans[pkey]['is_aux'] and not is_aux):
            plans[pkey] = dict(plan_id=plan_id, plan_title=title, plan_path=rel, is_aux=is_aux)
        in_unit_table = False
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('|'):
                cells = [cell.strip() for cell in stripped.strip('|').split('|')]
                if len(cells) >= 2 and cells[0].casefold() in ('단위', '단계', 'unit', 'step'):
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
                                    title=desc, detail=desc, plan_path=rel, plan_title=title)
                        else:
                            ukey = norm_unit_key(code_raw)
                            if ukey and (pkey, ukey) not in entries:
                                entries[(pkey, ukey)] = dict(title=desc, plan_path=rel, plan_title=title)
                    continue
            else:
                in_unit_table = False
            if match := re.match(r'^###\s+([A-Za-z]\w*(?:[-_]\w+)*)\s*(?:—|--|-|:)\s*(.+?)\s*$', stripped):
                ukey = norm_unit_key(match[1])
                if ukey:
                    entries[(pkey, ukey)] = dict(title=clean_md_cell(match[2]), plan_path=rel, plan_title=title)
            elif match := re.match(r'^-\s+([A-Za-z]\d+[a-z]?)(?:\([^)]*\))?:\s*(.+?)\s*$', stripped):
                ukey = norm_unit_key(match[1])
                if ukey and (pkey, ukey) not in details:
                    details[(pkey, ukey)] = clean_md_cell(match[2])
    return dict(plans=plans, entries=entries, wildcards=wildcards, details=details)


def work_name(text):
    """What a plan's row says a unit does, in a few words. Empty when the row only points at numbered rules."""
    if re.match(r'[A-Z]{1,3}\d+[a-z]?\s*(?:[~–-]|에서|부터|to\b)\s*[A-Z]{0,3}\d', text):
        return ''
    text = re.sub(r'\s*\([^()]*\)', '', text)
    text = re.sub(r'(?<=, )[A-Z]{1,3}\d+[a-z]? |(?<=\w)(?: [A-Z]{1,4}-?\d[\w~–-]*)+(?=,|$)', '', text)
    text = re.sub(r'^[^:]{0,12}\b[A-Z]{1,3}\d+[a-z]?(?:\s*,\s*[A-Z]{1,3}\d+[a-z]?)*\s*:\s*', '', text)
    text = re.sub(r'^(?:[A-Z]{1,3}\d+[a-z]?[\s,·]+)+', '', text)
    text = re.split(r'(?<=\w)\.\s', text)[0].rstrip('. ')
    head = text.partition(':')[0].strip()
    return head if len(head) >= 4 else text


def path_scope(project, owned, claims):
    """Where the unit's files are, as a message, or None when it holds none."""
    paths = list(owned) + list(claims)
    if not paths:
        return None
    folders = []
    for path in paths:
        parts = PurePosixPath(path).parts
        code = next((folder for folder in project.code if path.startswith(f'{folder}/')), None)
        if code:
            # In code the module says where the work is; everywhere else the first two folders do.
            parts = PurePosixPath(path).relative_to(code).parts
            folder = parts[0] if len(parts) > 1 else msg('root_folder')
        else:
            if project.engine_dir != '.' and path.startswith(f'{project.engine_dir}/'):
                parts = PurePosixPath(path).relative_to(project.engine_dir).parts
            folder = '/'.join(parts[:2]) if len(parts) > 2 else parts[0] if parts else path
        if folder not in folders:
            folders.append(folder)
    if len(folders) > 3:
        return msg('unit_scope_more', folders=folders[:3], more=len(folders) - 3, count=len(paths))
    return msg('unit_scope', folders=folders, count=len(paths))


def describe_unit(project, name, note, owned, claims, lane, has_checks, build_status, catalog):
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
    title = ''
    detail = ''
    if plan:
        pkey = plan_id.casefold()
        ukey = norm_unit_key(token)
        entry = catalog['entries'].get((pkey, ukey)) or catalog['entries'].get((pkey, norm_unit_key(name)))
        if not entry and ukey:
            for (ek_plan, ek_unit), val in sorted(catalog['entries'].items(), key=lambda kv: len(kv[0][1]), reverse=True):
                if ek_plan == pkey and ek_unit and ukey.startswith(ek_unit):
                    entry = val
                    break
        if entry:
            title = work_name(entry['title'])
            detail = entry['title']
            if entry.get('plan_path'):
                plan_path = entry['plan_path']
        detail = catalog['details'].get((pkey, ukey), '') or detail
        if not detail and ukey:
            group = re.match(r'^([a-z]+\d*)', ukey)
            if group and (pkey, group[1]) in catalog['wildcards']:
                wc = catalog['wildcards'][(pkey, group[1])]
                detail = wc['detail']
                if not title:
                    title = work_name(wc['title'])
    scope = path_scope(project, owned, claims)
    title = title or plan_title or note or scope or msg('work_unit')
    stage = {
        'landed': msg('stage_landed_building') if build_status == 'open' else msg('stage_landed'),
        'pass': msg('stage_passed'),
        'fail': msg('stage_failed'),
        'open': msg('stage_checking') if has_checks else msg('stage_writing'),
    }[lane]
    summary = []
    if plan_title:
        summary.append(msg('unit_of_plan', plan=plan_title))
    if detail and detail != title:
        summary.append(detail)
    if scope:
        summary.append(msg('unit_range', scope=scope))
    return dict(plan_id=plan_id, plan_title=plan_title, plan_path=plan_path,
                title=title, summary=summary, stage=stage)


def snapshot(project):
    inboxes = [dict(id=inbox.id, name=inbox.name, icon=inbox.icon, hub=inbox.hub, of=inbox.of, own=inbox.own) for inbox in INBOXES if inbox.hub in project.hubs]
    return dict(schema=2, project=project.name, engine=project.engine,
                generated_at=datetime.now().astimezone().isoformat(timespec='seconds'), asks=project.asks,
                taste=project.taste is not None,
                tools=inboxes + [dict(id=f'tool-{index}', name=tool['name']) for index, tool in enumerate(project.tools)],
                agents=read_agents(project), design_plan=read_docs(project), code_arch=read_code(project), live_units=read_units(project))
