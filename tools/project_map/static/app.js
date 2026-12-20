'use strict';

const $ = id => document.getElementById(id);
const panel = $('panel');
const drawer = $('drawer');
const number = new Intl.NumberFormat('ko-KR');
const time = new Intl.DateTimeFormat('ko-KR', { hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' });
const state = { tab: 'agents', docKind: 'plan', board: false, phase: '', search: '', human: false,
  tests: false, allEdges: false, moduleSearch: '', auto: true, graph: { x: 0, y: 0, scale: 1 } };
const statuses = { questions: '답을 기다리는 질문', human: '사람 확인', in_progress: '진행 중과 다음 빌드' };
const lanes = { open: '열림·작업 중', pass: '검토 통과', fail: '검토 실패', landed: '합침·빌드 대기' };
const checkLabels = { pass: '통과', fail: '실패', unverified: '미확인', human: '사람 확인', blank: '빈칸', other: '그 외' };
const checkResults = { clean: '오류 없음', errors: '오류', 'not checked': '검사 못 함', stale: '다시 검사 필요', none: '기록 없음' };
const tiers = { full: '정식', lite: '간이', fix: '즉시 수정', spike: '시험판' };
let data, documents = new Map(), pending, noticeTimer, drawerRequest = 0;

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value !== null && value !== undefined) node.setAttribute(key, value);
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined && child !== false) node.append(child instanceof Node ? child : String(child));
  }
  return node;
}
const div = (className, ...children) => el('div', { class: className }, ...children);
const p = (text, className = '') => el('p', { class: className }, text);
const chip = (text, tone = '') => el('span', { class: `chip ${tone}` }, text);
const button = (text, action, value, className = 'button', attrs = {}) => el('button',
  { type: 'button', class: className, 'data-action': action, 'data-value': value, ...attrs }, text);
const fileLink = (path, label = path) => button(label, 'doc', path, 'text-button', { title: path });
const quiet = text => p(text, 'caption');
const empty = text => p(text, 'empty');
const count = value => number.format(value ?? 0);
const progress = (passed, total, label) => el('progress', { value: passed, max: total || 1, 'aria-label': label });
const percent = (passed, total) => total ? `${Math.round(passed * 100 / total)}%` : '기록 없음';
const tone = status => ({ 확정: 'good', 초안: 'warn', 미정: 'bad', '완료 기록': 'good', '진행 중': 'info', '보류·보관': 'bad' })[status] || '';
const model = agent => agent.resolved_model || '설정에서 확인할 수 없음';
const verdictText = result => ({ PASS: '통과', FAIL: '실패', none: '없음' })[result];
const moduleName = id => id === 'root' ? '최상위 폴더' : id;
const asSummary = checks => Object.entries(checks).filter(([, n]) => n).map(([id, n]) => `${checkLabels[id]} ${count(n)}`).join(' · ');

function head(kicker, title, description, controls) {
  return div('subhead', div('', p(kicker, 'eyebrow'), el('h2', {}, title), p(description)), controls);
}
function titleRow(title, right) { return div('section-title', el('h3', {}, title), right); }
function previewActions(path) {
  return div('tools', button('Tern에서 열기', 'tern', path, 'button primary'), button('경로 복사', 'copy', path), p(path, 'mono caption'));
}
function setDrawer(kind, title, body) {
  const token = ++drawerRequest;
  $('drawer-kind').textContent = kind;
  $('drawer-title').textContent = title;
  $('drawer-body').replaceChildren(body);
  if (!drawer.open) drawer.showModal();
  drawer.scrollTop = 0;
  return token;
}
function showNotice(text) {
  clearTimeout(noticeTimer);
  $('notice').textContent = text;
  noticeTimer = setTimeout(() => { $('notice').textContent = ''; }, 3700);
}
async function api(path, options) {
  let response, content;
  try {
    response = await fetch(path, options);
    content = await response.json();
  } catch {
    throw new Error('지도 서버에 연결하지 못했습니다.');
  }
  if (!response.ok) throw new Error(content.error || '지도 서버에 연결하지 못했습니다.');
  return content;
}
function syncKpis() {
  const design = data.design_plan;
  const pairs = [
    ['에이전트 수', count(data.agents.nodes.length), '명'],
    ['기획 확정', count(design.confirmed), `/ ${count(design.design.length)}`],
    ['계획 통과율', percent(design.checks.pass, Object.values(design.checks).reduce((a, b) => a + b, 0)), ''],
    ['C++ 모듈 수', count(data.code_arch.modules.length), '개'],
    ['열린 단위 수', count(data.live_units.open_count), '개'],
  ];
  $('kpis').replaceChildren(...pairs.map(([label, value, unit]) => div('kpi', el('span', {}, label), el('b', {}, value, el('small', {}, unit)))));
}
async function refresh(force = false) {
  if (pending) return pending;
  $('refresh').disabled = true;
  pending = (async () => {
    try {
      const previous = data;
      data = await api(force ? '/api/refresh' : '/api/snapshot', force ? { method: 'POST' } : {});
      document.querySelector('h1').textContent = `${data.project} · ProjectMap`;
      document.title = `${data.project} · ProjectMap`;
      documents = new Map([...data.design_plan.design, ...data.design_plan.plans].map(doc => [doc.path, doc]));
      const clock = $('connection');
      clock.classList.remove('error');
      clock.lastElementChild.textContent = `${time.format(new Date(data.generated_at))}에 읽음`;
      syncKpis();
      const unitChange = state.tab === 'units' && previous &&
        (JSON.stringify(previous.live_units) !== JSON.stringify(data.live_units) ||
         JSON.stringify(previous.design_plan.status) !== JSON.stringify(data.design_plan.status));
      if (!previous || unitChange || force) render();
    } catch (error) {
      const clock = $('connection');
      clock.classList.add('error');
      clock.lastElementChild.textContent = '읽기 실패';
      if (!data) panel.replaceChildren(empty(error.message));
      else showNotice(error.message);
    } finally {
      $('refresh').disabled = false;
      pending = null;
    }
  })();
  return pending;
}
function selectTab(tab, focus = false) {
  state.tab = tab;
  for (const tabButton of document.querySelectorAll('[role=tab]')) {
    const selected = tabButton.dataset.tab === tab;
    tabButton.setAttribute('aria-selected', selected);
    tabButton.tabIndex = selected ? 0 : -1;
    if (selected && focus) tabButton.focus();
  }
  panel.setAttribute('aria-labelledby', `tab-${tab}`);
  render();
}
function render() {
  if (!data) return;
  panel.replaceChildren(...({ agents: agentView, design: designView, code: codeView, units: unitView })[state.tab]());
  if (state.tab === 'agents') drawOrgWires();
  if (state.tab === 'design') fillDocs();
  if (state.tab === 'code') drawGraph();
}
function svg(tag, attrs = {}, ...children) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}

function agentCard(agent, lead = false) {
  return el('button', { class: `agent-card${lead ? ' lead-card' : ''}`, 'data-action': 'agent', 'data-value': agent.id },
    el('b', { class: 'clip mono' }, lead ? 'Lead · 총괄' : agent.id),
    el('span', { class: 'quiet mono' }, agent.model, agent.tools_count !== null ? ` · 도구 ${agent.tools_count}개` : ' · 메인 세션'),
    p(agent.summary), lead ? p(model(agent), 'quiet mono') : null);
}
function agentView() {
  const agents = data.agents;
  const lead = agents.nodes.find(agent => agent.id === agents.root);
  const roles = agents.edges.filter(edge => edge.source === agents.root).map(edge => edge.target);
  const flow = agents.pipeline.map((stage, index) => el('button', { class: 'stage', 'data-action': 'agent', 'data-value': stage.agent },
    el('span', { class: 'index' }, String(index + 1).padStart(2, '0')),
    div('', el('b', {}, stage.title), el('small', {}, stage.summary))));
  return [head('01 / 역할과 순서', '에이전트 조직도와 제작 순서', '리드가 일을 나눕니다. 역할을 누르면 실제로 쓰는 모델, 도구, 지침을 볼 수 있습니다.',
    chip(`${count(agents.nodes.length - 1)}개 작업 역할`, 'warn')),
    div('stack', div('panel org', titleRow('조직도', quiet('리드에서 연결된 역할 · 연결선은 작업을 나누는 관계입니다.')),
      div('org-scene', svg('svg', { class: 'org-wires', 'aria-hidden': 'true' }), agentCard(lead, true),
        div('org-grid', agents.nodes.filter(agent => roles.includes(agent.id)).map(agent => agentCard(agent))))),
    div('panel pipeline', titleRow('제작 순서', quiet('6단계 · 단계를 누르면 담당 역할을 볼 수 있습니다.')),
      div('stages', svg('svg', { viewBox: '0 0 600 56', preserveAspectRatio: 'none', class: 'pipeline-wire', 'aria-hidden': 'true' },
        ...Array.from({ length: 5 }, (_, i) => svg('path', { d: `M${93 + i * 100} 28h14m-5-4 5 4-5 4` }))), flow)))];
}
function drawOrgWires() {
  const scene = panel.querySelector('.org-scene');
  if (!scene) return;
  const wire = scene.querySelector('.org-wires');
  const sceneRect = scene.getBoundingClientRect();
  const root = scene.querySelector('.lead-card').getBoundingClientRect();
  const x = root.left + root.width / 2 - sceneRect.left;
  const y = root.bottom - sceneRect.top;
  const rows = new Map();
  for (const card of scene.querySelectorAll('.org-grid .agent-card')) {
    const box = card.getBoundingClientRect();
    const top = box.top - sceneRect.top;
    if (!rows.has(top)) rows.set(top, []);
    rows.get(top).push(box.left + box.width / 2 - sceneRect.left);
  }
  if (!rows.size) return;
  const levels = [...rows.keys()];
  const first = levels[0] - 11;
  const last = levels.at(-1) - 5;
  const gutter = -8;
  const lines = [`M ${x} ${y} V ${first} H ${gutter} V ${last}`];
  for (const [top, centers] of rows) {
    const rail = top === levels[0] ? first : top - 5;
    const right = Math.max(...centers);
    lines.push(`M ${gutter} ${rail} H ${right}`);
    for (const center of centers) lines.push(`M ${center} ${rail} V ${top}`);
  }
  wire.replaceChildren(svg('path', { d: lines.join(' ') }));
}
function agentDetail(id) {
  const agent = data.agents.nodes.find(node => node.id === id);
  if (!agent) return showNotice('담당 역할을 찾지 못했습니다.');
  const lines = [
    ['모델', `${model(agent)} · ${agent.model} · ${agent.model_source}`],
    ['허용 도구', agent.tools === null ? '메인 세션 설정에 따라 달라짐' : `${agent.tools_count}개${agent.tools.length ? ' · ' + agent.tools.join(', ') : ''}`],
    ['MCP 연결', agent.mcp === null ? '메인 세션 설정에 따라 달라짐' : agent.mcp.join(', ') || '없음'],
    ['불러오는 기술 지침', agent.skills.join(', ') || '역할 파일에 따로 표시하지 않음'],
    ['별도 기억', agent.memory === null ? '메인 세션 설정에 따라 달라짐' : agent.memory ? '사용' : '사용하지 않음'],
  ];
  setDrawer('역할 상세', id === 'lead' ? 'Lead · 총괄' : id, div('', previewActions(agent.path), p(agent.summary),
    el('dl', { class: 'facts' }, lines.flatMap(([label, detail]) => [el('dt', {}, label), el('dd', { class: 'mono' }, detail)])),
    el('h3', {}, '직접 부를 수 있는 역할'), div('context-row', agent.spawns.length ? agent.spawns.map(target => button(target, 'agent', target)) : quiet('없음')),
    agent.description ? div('', el('h3', {}, '등록된 설명 원문'), p(agent.description, 'muted')) : null,
    el('h3', {}, '역할 지침 원문 미리보기'), el('pre', {}, agent.prompt),
    agent.prompt_truncated ? quiet('파일을 열면 지침 전체를 볼 수 있습니다.') : null));
}

function designView() {
  const dp = data.design_plan;
  const road = dp.milestones.map(item => el('button', { class: 'road-card', 'data-action': 'milestone', 'data-value': item.id },
    div('inline', chip(item.id, 'warn'), quiet(`${count(item.links.filter(path => path.includes('/plan/')).length)}개 계획 연결`)),
    p(item.title, 'desc'), progress(item.progress.passed, item.progress.total, '연결한 계획의 확인표 통과율'),
    quiet(item.progress.total ? `${percent(item.progress.passed, item.progress.total)} · ${count(item.progress.passed)} / ${count(item.progress.total)}행 통과` : '연결한 계획에 확인표 기록 없음')));
  const phases = [...new Set(dp[state.docKind === 'plan' ? 'plans' : 'design'].map(doc => doc.category))].sort();
  return [head('02 / 기획에서 출시까지', '설계·계획·출시 진행판', '출시 목표는 로드맵에서, 진행률은 연결한 최신 계획의 확인표에서 읽습니다.',
    div('tools', fileLink(dp.index, '기획 목차'), fileLink(dp.roadmap_path, '로드맵 원문'), button('출시 일정', 'schedule', ''))),
    div('stack', div('panel road', titleRow('출시 목표', div('tools', quiet('연결한 계획의 확인표 기준'),
      button('‹', 'road-left', '', 'button subtle', { 'aria-label': '앞 목표 보기' }), button('›', 'road-right', '', 'button subtle', { 'aria-label': '다음 목표 보기' }))),
      div('road-grid', road)),
    div('panel workspace', titleRow('기획·계획 문서', div('tools',
      button('계획', 'doc-kind', 'plan', 'button', { 'aria-pressed': state.docKind === 'plan' }),
      button('기획', 'doc-kind', 'design', 'button', { 'aria-pressed': state.docKind === 'design' }),
      button('표', 'layout', 'table', 'button', { 'aria-pressed': !state.board }),
      button('보드', 'layout', 'board', 'button', { 'aria-pressed': state.board }))),
      div('tools', el('input', { type: 'search', class: 'search', id: 'doc-search', placeholder: '이름·경로·상태 검색', 'aria-label': '문서 검색', value: state.search }),
        el('select', { id: 'doc-phase', class: 'filter', 'aria-label': '문서 상태' }, el('option', { value: '' }, '모든 상태'),
          ...phases.map(phase => el('option', { value: phase, selected: phase === state.phase ? '' : null }, phase))),
        el('label', { class: 'toggle' }, el('input', { id: 'doc-human', type: 'checkbox', checked: state.human ? '' : null }), '사람 확인 대기만'),
        el('span', { id: 'doc-count', class: 'caption right', 'aria-live': 'polite' })), el('div', { id: 'doc-collection' })) )];
}
function fillDocs() {
  const list = data.design_plan[state.docKind === 'plan' ? 'plans' : 'design'];
  const query = state.search.trim().toLowerCase();
  const statusPaths = new Set(data.design_plan.status.human.items.flatMap(item => item.links));
  const docs = list.filter(doc => (!state.phase || doc.category === state.phase)
    && (!query || `${doc.title} ${doc.path} ${doc.status}`.toLowerCase().includes(query))
    && (!state.human || doc.checks?.human || statusPaths.has(doc.path)))
    .sort((a, b) => Number(a.id === '00') - Number(b.id === '00'));
  $('doc-count').textContent = `${count(docs.length)} / ${count(list.length)}개 문서`;
  const collection = $('doc-collection');
  if (!docs.length) return collection.replaceChildren(empty('조건에 맞는 문서가 없습니다.'));
  const detail = doc => doc.checks ? div('plan-progress', progress(doc.checks.pass, doc.total, '확인표 통과율'),
    quiet(doc.total ? `${count(doc.checks.pass)} / ${count(doc.total)}행 · ${percent(doc.checks.pass, doc.total)}` : '확인표 기록 없음'))
    : quiet(`열린 질문 ${count(doc.open_questions)}개`);
  if (state.board) {
    const groups = new Map();
    for (const doc of docs) {
      if (!groups.has(doc.category)) groups.set(doc.category, []);
      groups.get(doc.category).push(doc);
    }
    collection.replaceChildren(div('kanban docs', [...groups].map(([phase, items]) => div('lane',
      div('lane-head', chip(phase, tone(phase)), count(items.length)), div('lane-items', items.map(doc =>
        el('button', { class: 'doc-card', 'data-action': 'doc', 'data-value': doc.path }, el('b', {}, doc.title), detail(doc))))))));
  } else {
    const columns = ['번호', '문서', '상태', state.docKind === 'plan' ? '확인표' : '열린 질문', '연결'];
    const rows = docs.map(doc => el('tr', {}, el('td', { class: 'number quiet' }, doc.id),
      el('td', {}, fileLink(doc.path, doc.title), doc.tier ? el('span', { class: 'small quiet' }, ` · ${tiers[doc.tier] || doc.tier}`) : null),
      el('td', { title: doc.status || null }, chip(doc.category, tone(doc.category))),
      el('td', { title: doc.checks ? asSummary(doc.checks) : null }, detail(doc)),
      el('td', {}, doc.links.length ? button(`${count(doc.links.length)}개 보기`, 'links', doc.path, 'text-button') : quiet('연결 없음'))));
    collection.replaceChildren(div('table-frame', el('table', { class: 'data-table' }, el('thead', {}, el('tr', {}, columns.map(label =>
      el('th', { scope: 'col' }, label)))), el('tbody', {}, rows))));
  }
}
function linkedDocs(paths) {
  return paths.length ? div('stack', paths.map(path => fileLink(path, documents.get(path)?.title || path))) : quiet('연결한 문서가 없습니다.');
}
function milestone(id) {
  const row = data.design_plan.milestones.find(item => item.id === id);
  setDrawer('출시 목표', id, div('', p(row.title), el('h3', {}, '완료 확인 방법'), p(row.acceptance, 'muted'),
    row.details.map(detail => div('', el('h3', {}, detail.label), p(detail.text, 'muted'))),
    el('h3', {}, '연결한 계획의 확인표'), progress(row.progress.passed, row.progress.total, '통과율'),
    quiet(row.progress.total ? `${count(row.progress.passed)} / ${count(row.progress.total)}행 통과` : '확인표 기록 없음'),
    el('h3', {}, '연결한 문서'), linkedDocs(row.links)));
}
function docLinks(path) {
  const doc = documents.get(path);
  setDrawer('문서 연결', doc.title, div('', fileLink(path, '이 문서 열기'), el('h3', {}, `${doc.links.length}개 연결`), linkedDocs(doc.links)));
}
function schedule() {
  setDrawer('로드맵', '출시까지 일정', div('stack', data.design_plan.schedule.map(item => div('panel pad', el('h3', {}, item.period),
    p(item.title), p(item.parallel, 'muted'), linkedDocs(item.links)))));
}

const inlineTokens = /(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))/g;
function previewLink(target, source) {
  try {
    const path = target.replace(/\\/g, '/');
    if (/^(?:DOCS|Source|Assets|\.(?:omp|claude|codex)|\.hub\/mixdog)\//.test(path)) return path.split('#')[0];
    const url = new URL(path, `http://local/${source}`);
    if (url.hostname !== 'local') return null;
    return decodeURIComponent(url.pathname.slice(1));
  } catch { return null; }
}
function inline(value, source) {
  return value.split(inlineTokens).filter(Boolean).map(token => {
    if (token.startsWith('`') && token.endsWith('`') && token.length > 2) {
      const code = token.slice(1, -1);
      const path = previewLink(code, source);
      return el('code', {}, documents.has(path) ? fileLink(path, code) : code);
    }
    if (token.startsWith('**') && token.endsWith('**') && token.length > 4) return el('strong', {}, token.slice(2, -2));
    const link = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(token);
    if (link) {
      const path = previewLink(link[2], source);
      if (documents.has(path)) return fileLink(path, link[1]);
      if (/^https?:\/\//i.test(link[2])) return el('a', { href: link[2], target: '_blank', rel: 'noopener noreferrer' }, link[1]);
      return link[1];
    }
    return token;
  });
}
function markdown(source, text) {
  const result = div('doc-markdown');
  const lines = text.split(/\r?\n/);
  const splitCells = line => line.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(value => value.trim());
  const tableDivider = line => line?.startsWith('|') && splitCells(line).every(value => /^:?-{2,}:?$/.test(value));
  const listItem = /^\s*(\d+\.|[-*+])\s+(.+)$/;
  let i = 0;
  while (i < lines.length) {
    const line = lines[i++];
    if (!line.trim()) continue;
    const fence = /^\s*(`{3,}|~{3,})/.exec(line);
    const heading = /^(#{1,6})\s+(.*)$/.exec(line);
    if (fence) {
      const body = [];
      while (i < lines.length && !lines[i].trimStart().startsWith(fence[1])) body.push(lines[i++]);
      if (i < lines.length) i++;
      result.append(el('pre', {}, body.join('\n')));
    } else if (heading) {
      result.append(el(`h${Math.min(heading[1].length, 4)}`, {}, inline(heading[2], source)));
    } else if (line.startsWith('|') && tableDivider(lines[i])) {
      i++;
      const header = el('thead', {}, el('tr', {}, splitCells(line).map(value => el('th', {}, inline(value, source)))));
      const rows = [];
      while (i < lines.length && lines[i].startsWith('|')) rows.push(el('tr', {}, splitCells(lines[i++]).map(value => el('td', {}, inline(value, source)))));
      result.append(div('doc-table', el('table', {}, header, el('tbody', {}, rows))));
    } else if (listItem.test(line)) {
      const ordered = /^\s*\d+\./.test(line);
      const mode = ordered ? /^\s*\d+\./ : /^\s*[-*+]/;
      const list = el(ordered ? 'ol' : 'ul');
      let item = line;
      do {
        const match = listItem.exec(item);
        list.append(el('li', { value: ordered ? Number.parseInt(match[1], 10) : null }, inline(match[2].replace(/^\[([ xX])\] /,
          (_, checked) => checked === ' ' ? '☐ ' : '☑ '), source)));
        item = lines[i];
        if (!mode.test(item || '') || !listItem.test(item || '')) break;
        i++;
      } while (true);
      result.append(list);
    } else if (/^\s*>/.test(line)) {
      result.append(el('blockquote', {}, inline(line.replace(/^\s*>\s?/, ''), source)));
    } else if (/^(?:-{3,}|\*{3,})\s*$/.test(line)) {
      result.append(el('hr'));
    } else {
      const paragraph = [line];
      while (i < lines.length && lines[i].trim() && !/^\s*(?:#|>|\||```|~~~|---)/.test(lines[i]) && !listItem.test(lines[i])) paragraph.push(lines[i++]);
      result.append(el('p', {}, inline(paragraph.join(' '), source)));
    }
  }
  return result;
}
async function showDoc(path) {
  const doc = documents.get(path);
  const token = setDrawer('파일 미리보기', doc?.title || path.split('/').at(-1), div('', previewActions(path), quiet('파일을 읽고 있습니다.')));
  try {
    const result = await api(`/api/doc?${new URLSearchParams({ path })}`);
    if (token !== drawerRequest || !drawer.open) return;
    const summary = doc ? div('panel pad', p(doc.status || '상태 표시 없음', 'muted'),
      doc.checks ? quiet(asSummary(doc.checks) || '확인표 기록 없음') : quiet(`열린 질문 ${count(doc.open_questions)}개`),
      doc.links.length ? button(`연결 문서 ${count(doc.links.length)}개 보기`, 'links', path, 'text-button') : null) : null;
    $('drawer-body').replaceChildren(div('', previewActions(path), summary,
      result.format === 'markdown' ? markdown(path, result.text) : el('pre', {}, result.text)));
  } catch (error) {
    if (token === drawerRequest && drawer.open) $('drawer-body').replaceChildren(previewActions(path), empty(error.message));
  }
}

function hubChart() {
  const code = data.code_arch;
  const hubs = state.tests ? code.hubs : code.hubs_without_tests;
  const label = code.fan_in_source === 'compiler' ? '컴파일 기록 기준' : '#include에서 추정';
  const max = hubs[0]?.count || 1;
  return div('', titleRow('많이 읽는 헤더 15개', chip(label, 'info')),
    quiet(`기록 범위: ${count(code.translation_units)}개 컴파일 단위`),
    hubs.map(hub => div('hub-item', fileLink(hub.path, hub.name), el('span', { title: '사용한 컴파일 단위 수' }, count(hub.count)),
      progress(hub.count, max, `${hub.name}: ${hub.count}개 컴파일 단위`))),
    hubs.length ? null : quiet('헤더 기록이 없습니다.'));
}
function codeView() {
  const code = data.code_arch;
  return [head('03 / 소스 구조', 'C++ 코드 시스템 맵', '화살표는 코드를 읽는 쪽에서 읽히는 쪽으로 향합니다. 모듈을 누르면 파일 목록을 볼 수 있습니다.',
    chip(`${count(code.totals.headers)}개 헤더 · ${count(code.totals.cpp)}개 소스 · ${count(code.totals.loc)}줄`, 'info')),
    div('code-layout', div('panel graph-box', div('tools graph-toolbar', div('tools',
      el('input', { id: 'module-search', class: 'search', type: 'search', value: state.moduleSearch, 'aria-label': '모듈 검색', placeholder: '모듈 이름 검색' }),
      el('label', { class: 'toggle' }, el('input', { id: 'with-tests', type: 'checkbox', checked: state.tests ? '' : null }), 'Tests 포함'),
      el('label', { class: 'toggle' }, el('input', { id: 'all-edges', type: 'checkbox', checked: state.allEdges ? '' : null }), '모든 연결선')),
      div('tools', button('−', 'zoom', 'out', 'button subtle', { 'aria-label': '축소' }), button('+', 'zoom', 'in', 'button subtle', { 'aria-label': '확대' }),
        button('처음 위치', 'zoom', 'reset', 'button subtle'))),
      el('div', { id: 'graph', class: 'graph-viewport' }),
      div('graph-tip', el('span', {}, '빈 곳을 끌어 이동 · 휠로 확대'), el('span', {}, el('i', { class: 'legend-dot' }), '읽는 모듈'),
        el('span', {}, el('i', { class: 'legend-dot in' }), '이 모듈을 읽는 곳'), el('span', { id: 'edge-state', class: 'right' }))),
      div('panel pad', hubChart()))];
}
const graphBox = { width: 1100, height: 480 };
function svgPoint(svgRoot, x, y) {
  return new DOMPoint(x, y).matrixTransform(svgRoot.getScreenCTM().inverse());
}
function transformGraph() {
  const graph = $('graph-group');
  if (!graph) return;
  const { x, y, scale } = state.graph;
  graph.setAttribute('transform', `translate(${x} ${y}) scale(${scale})`);
}
function zoomGraph(factor, point = { x: graphBox.width / 2, y: graphBox.height / 2 }) {
  const view = state.graph;
  const next = Math.min(3.5, Math.max(.65, view.scale * factor));
  const ratio = next / view.scale;
  view.x = point.x - (point.x - view.x) * ratio;
  view.y = point.y - (point.y - view.y) * ratio;
  view.scale = next;
  transformGraph();
}
function graphFilter() {
  const query = state.moduleSearch.trim().toLowerCase();
  const results = [...document.querySelectorAll('.graph-node')];
  for (const node of results) node.classList.toggle('cut', !!query && !`${node.dataset.value} ${moduleName(node.dataset.value)}`.toLowerCase().includes(query));
  const total = results.filter(node => !node.classList.contains('cut')).length;
  if ($('edge-state')) $('edge-state').textContent = query ? `검색 결과 ${total}개` : state.allEdges ? '모든 연결선 표시 중' : '기본 연결선: 모듈별로 가장 많이 읽는 곳 최대 2개';
}
function drawGraph() {
  const host = $('graph');
  const code = data.code_arch;
  const modules = code.modules.filter(m => state.tests || m.id !== 'Tests');
  const coords = new Map();
  const minRows = Math.ceil(modules.length / 6);
  const w = 142, h = 43;
  const gapX = 181, gapY = 70;
  modules.forEach((module, index) => coords.set(module.id, { x: 95 + index % 6 * gapX,
    y: (graphBox.height - (minRows - 1) * gapY) / 2 + Math.floor(index / 6) * gapY, module }));
  const definitions = svg('defs', {}, ...[['quiet', '#826f52'], ['in', '#9cc6c6'], ['out', '#efbe72']].map(([id, color]) =>
    svg('marker', { id: `arrow-${id}`, viewBox: '0 0 9 9', refX: 8, refY: 4.5, markerWidth: 7, markerHeight: 7, orient: 'auto' },
      svg('path', { fill: color, d: 'M0 0L9 4.5L0 9L2.5 4.5Z' }))));
  const visibleEdges = code.edges.filter(edge => coords.has(edge.source) && coords.has(edge.target));
  const strongest = new Set();
  for (const source of coords.keys()) {
    const outgoing = visibleEdges.filter(edge => edge.source === source && edge.count >= 4);
    outgoing.sort((a, b) => b.count - a.count).slice(0, 2).forEach(edge => strongest.add(edge));
  }
  const paths = visibleEdges.map(edge => {
    const a = coords.get(edge.source), b = coords.get(edge.target);
    const dx = b.x - a.x, dy = b.y - a.y;
    const k = 1 / Math.max(Math.abs(dx) / (w / 2 + 3), Math.abs(dy) / (h / 2 + 4));
    const ax = a.x + dx * k, ay = a.y + dy * k, bx = b.x - dx * k, by = b.y - dy * k;
    const bend = Math.min(42, Math.hypot(dx, dy) * .17);
    const orientation = Math.atan2(dy, dx);
    return svg('path', { class: `edge${state.allEdges || strongest.has(edge) ? '' : ' reduced'}`,
      'data-source': edge.source, 'data-target': edge.target,
      d: `M ${ax} ${ay} Q ${(ax + bx) / 2 - Math.sin(orientation) * bend} ${(ay + by) / 2 + Math.cos(orientation) * bend} ${bx} ${by}` });
  });
  const nodes = [...coords.values()].map(({ x, y, module }, index) => svg('g', {
    class: `graph-node${index < 6 ? ' emphasis' : ''}`, transform: `translate(${x} ${y})`, tabindex: 0, role: 'button',
    'aria-label': `${moduleName(module.id)} 파일과 연결 보기`, 'data-action': 'module', 'data-value': module.id },
    svg('rect', { x: -w / 2, y: -h / 2, width: w, height: h, rx: 6 }),
    svg('text', { x: 0, y: -2, 'text-anchor': 'middle', class: 'node-label' }, moduleName(module.id)),
    svg('text', { x: 0, y: 12, 'text-anchor': 'middle', class: 'node-stat' }, `${module.headers + module.cpp}개 · ${count(module.loc)}줄`)));
  const chart = svg('svg', { class: 'graph-svg', viewBox: `0 0 ${graphBox.width} ${graphBox.height}`, 'aria-label': '모듈 의존 관계 지도' },
    definitions, svg('g', { id: 'graph-group' }, svg('g', { 'aria-hidden': 'true' }, ...paths), ...nodes));
  function highlight(id) {
    chart.classList.toggle('highlight', !!id);
    const incoming = new Set(), outgoing = new Set();
    for (const path of paths) {
      const from = path.dataset.source, to = path.dataset.target;
      path.classList.toggle('out', from === id);
      path.classList.toggle('in', to === id);
      if (from === id) outgoing.add(to);
      if (to === id) incoming.add(from);
    }
    for (const node of nodes) {
      const name = node.dataset.value;
      node.classList.toggle('current', name === id);
      node.classList.toggle('related-out', outgoing.has(name));
      node.classList.toggle('related-in', incoming.has(name));
    }
  }
  for (const node of nodes) {
    node.addEventListener('pointerenter', () => highlight(node.dataset.value));
    node.addEventListener('pointerleave', () => highlight(null));
    node.addEventListener('focus', () => highlight(node.dataset.value));
    node.addEventListener('blur', () => highlight(null));
    node.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); moduleDetail(node.dataset.value); }
    });
  }
  let drag;
  host.onpointerdown = event => {
    if (event.button !== 0 || event.target.closest('.graph-node')) return;
    host.setPointerCapture(event.pointerId);
    drag = svgPoint(chart, event.clientX, event.clientY);
    host.classList.add('drag');
  };
  host.onpointermove = event => {
    if (!drag) return;
    const point = svgPoint(chart, event.clientX, event.clientY);
    state.graph.x += point.x - drag.x;
    state.graph.y += point.y - drag.y;
    drag = point;
    transformGraph();
  };
  host.onlostpointercapture = () => { drag = null; host.classList.remove('drag'); };
  host.onwheel = event => {
    event.preventDefault();
    zoomGraph(event.deltaY > 0 ? .9 : 1.1, svgPoint(chart, event.clientX, event.clientY));
  };
  host.replaceChildren(chart);
  transformGraph();
  graphFilter();
}
function moduleDetail(id) {
  const module = data.code_arch.modules.find(item => item.id === id);
  const edges = data.code_arch.edges.filter(edge => state.tests || ![edge.source, edge.target].includes('Tests'));
  const group = (title, side, other) => div('', el('h3', {}, title), div('context-row', edges.filter(edge => edge[side] === id)
    .sort((a, b) => b.count - a.count).map(edge => button(`${moduleName(edge[other])} · ${edge.count}`, 'module', edge[other]))));
  setDrawer('모듈 상세', moduleName(id), div('', quiet(module.path), button('경로 복사', 'copy', module.path),
    div('context-row divider', chip(`헤더 ${count(module.headers)}개`), chip(`소스 ${count(module.cpp)}개`), chip(`${count(module.loc)}줄`)),
    group('이 모듈이 읽는 모듈', 'source', 'target'), group('이 모듈을 읽는 모듈', 'target', 'source'),
    el('h3', {}, '파일'), el('ul', { class: 'status-list full' }, module.files.map(file => el('li', {},
      fileLink(file.path, `${file.name} · ${count(file.loc)}줄`)))), div('divider', hubChart())));
}

function unitView() {
  const live = data.live_units;
  const board = data.design_plan.status;
  const build = { open: '빌드 창 열림', closed: '빌드 창 닫힘', unknown: '빌드 창 미확인' }[live.build_window];
  const columns = Object.entries(lanes).map(([key, label]) => {
    const units = live.units.filter(item => item.lane === key);
    return div('lane', div('lane-head', chip(label, { open: 'info', pass: 'good', fail: 'bad', landed: 'warn' }[key]), count(units.length)),
      div('lane-items', units.length ? units.map(unit => el('button', { class: 'unit-card', 'data-action': 'unit', 'data-value': unit.id },
        div('context-row', el('span', { class: 'mono caption' }, unit.id), unit.plan_id ? chip(unit.plan_id) : null),
        el('b', {}, unit.title_ko || unit.id),
        quiet(`${unit.stage_ko || lanes[unit.lane]} · 파일 ${count(unit.owned.length + unit.claims.length)}개`),
        div('context-row', chip(`검토 ${verdictText(unit.review.verdict)}`), chip(`검사 ${count(unit.checks.length)}건`)))) : p('작업 단위 없음', 'lane-empty')));
  });
  return [head('04 / 동시에 진행하는 일', '실시간 작업 보드', '열린 작업 단위와 남은 확인을 봅니다. 검사는 마지막으로 저장한 결과입니다.',
    div('tools', chip(build, live.build_window === 'open' ? 'warn' : 'info'), el('label', { class: 'toggle' },
      el('input', { id: 'auto', type: 'checkbox', checked: state.auto ? '' : null }), '5초마다 읽기'))),
    div('stack', div('panel pad', titleRow('작업 단위', quiet(`${count(live.units.length)}개 표시 · 클릭하여 파일과 검토 보기`)), div('kanban', columns)),
      div('panel pad', titleRow('남은 질문과 다음 작업', fileLink(data.design_plan.status_path, '상태판 원문')),
        div('status-grid', Object.entries(statuses).map(([key, label]) => div('lane',
          div('lane-head', label, chip(`${count(board[key].count)}개`)), board[key].items.length ?
            el('ul', { class: 'status-list' }, board[key].items.slice(0, 3).map((item, index) => el('li', {},
              button(item.title, 'status-item', `${key}:${index}`, 'text-button')))) : p('기록 없음', 'lane-empty'),
          board[key].count > 3 ? button('전체 보기', 'status', key, 'text-button') : null)))) )];
}
function statusDetail(key, index) {
  const group = data.design_plan.status[key];
  const item = index === undefined ? null : group.items[Number(index)];
  const items = item ? [item] : group.items;
  setDrawer('상태판', statuses[key], div('stack', items.map(entry => div('panel pad', el('h3', {}, entry.title),
    entry.detail.map(detail => p(detail, 'muted')), entry.links.length ? div('divider', linkedDocs(entry.links)) : null))));
}
function unitDetail(id) {
  const unit = data.live_units.units.find(item => item.id === id);
  const fileList = paths => paths.length ? el('ul', { class: 'status-list' }, paths.map(path => el('li', {},
    el('span', { class: 'mono' }, path), ' ',
    path.endsWith('.h') || path.endsWith('.cpp') || path.endsWith('.md') ? button('미리보기', 'doc', path, 'text-button') : null))) : quiet('없음');
  const checks = Object.entries(unit.check_counts).map(([label, n]) => `${checkResults[label] || label} ${n}건`).join(' · ');
  const title = unit.title_ko && unit.title_ko !== unit.id ? `${unit.id} · ${unit.title_ko}` : unit.id;
  setDrawer(unit.plan_id ? `작업 단위 · ${unit.plan_id}` : '작업 단위', title, div('',
    el('h3', {}, '이 작업이 하는 일'),
    p(unit.summary_ko || unit.note || '계획 문서에서 상세 내용을 확인하세요.'),
    unit.note ? p(`원문 메모: ${unit.note}`, 'caption') : null,
    unit.plan_path ? div('context-row divider',
      button(`소속 계획 보기: ${unit.plan_title || unit.plan_path}`, 'doc', unit.plan_path, 'btn'),
      button('Tern에서 열기', 'tern', unit.plan_path, 'text-button')) : null,
    el('h3', {}, '현재 진행 단계'),
    div('context-row', chip(unit.stage_ko || lanes[unit.lane], 'info'), chip(`검토 ${verdictText(unit.review.verdict)}`, unit.review.verdict === 'FAIL' ? 'bad' : 'good')),
    quiet(unit.review.path ? `${unit.review.escalation ? '다시 맡은 검토 · ' : ''}${unit.review.round}차 · ${unit.review.path}` : '저장된 검토 파일 없음'),
    el('h3', {}, '맡은 소스 파일'), fileList(unit.owned), el('h3', {}, '따로 맡은 경로'), fileList(unit.claims),
    unit.blocked_by.length ? div('', el('h3', {}, '먼저 마칠 작업'), fileList(unit.blocked_by)) : null,
    el('h3', {}, '마지막으로 저장한 검사'), quiet(checks || '저장된 검사 없음'),
    el('ul', { class: 'status-list full' }, unit.checks.map(check => el('li', {},
      chip(checkResults[check.result] || check.result), ' ', el('span', { class: 'mono' }, check.path),
      check.reason ? p(check.reason, 'caption') : null)))));
}

const actions = {
  agent: agentDetail, doc: showDoc, milestone, schedule, links: docLinks, module: moduleDetail, unit: unitDetail,
  status: statusDetail, 'status-item': value => statusDetail(...value.split(':')),
  'doc-kind': value => { state.docKind = value; state.phase = ''; render(); },
  layout: value => { state.board = value === 'board'; render(); },
  'road-left': () => document.querySelector('.road-grid').scrollBy({ left: -400, behavior: 'smooth' }),
  'road-right': () => document.querySelector('.road-grid').scrollBy({ left: 400, behavior: 'smooth' }),
  zoom: value => { if (value === 'reset') { state.graph = { x: 0, y: 0, scale: 1 }; transformGraph(); }
    else zoomGraph(value === 'in' ? 1.2 : 1 / 1.2); },
  copy: async path => { await navigator.clipboard.writeText(path); showNotice('경로를 복사했습니다.'); },
  tern: async path => { await api('/api/open-file', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path }) });
    showNotice('Tern에서 파일을 열었습니다.'); },
};
document.addEventListener('click', async event => {
  const tab = event.target.closest('[data-tab]');
  if (tab) return selectTab(tab.dataset.tab);
  const control = event.target.closest('[data-action]');
  if (!control) return;
  try { await actions[control.dataset.action](control.dataset.value); }
  catch (error) { showNotice(control.dataset.action === 'copy' ? '경로를 복사하지 못했습니다.' : error.message); }
});
document.querySelector('.tabs').addEventListener('keydown', event => {
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
  const tabs = [...document.querySelectorAll('[role=tab]')].map(tab => tab.dataset.tab);
  const current = tabs.indexOf(state.tab);
  const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (current + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
  event.preventDefault();
  selectTab(tabs[next], true);
});
panel.addEventListener('input', event => {
  const input = event.target;
  if (input.id === 'doc-search') { state.search = input.value; fillDocs(); }
  if (input.id === 'module-search') { state.moduleSearch = input.value; graphFilter(); }
});
panel.addEventListener('change', event => {
  const control = event.target;
  if (control.id === 'doc-phase') { state.phase = control.value; fillDocs(); }
  if (control.id === 'doc-human') { state.human = control.checked; fillDocs(); }
  if (control.id === 'with-tests' || control.id === 'all-edges') {
    state[control.id === 'with-tests' ? 'tests' : 'allEdges'] = control.checked;
    render();
    $(control.id).focus();
  }
  if (control.id === 'auto') state.auto = control.checked;
});
$('refresh').onclick = () => refresh(true);
$('drawer-close').onclick = () => drawer.close();
drawer.addEventListener('click', event => { if (event.target === drawer && event.clientX < drawer.getBoundingClientRect().left) drawer.close(); });
window.addEventListener('resize', drawOrgWires);
setInterval(() => { if (state.tab === 'units' && state.auto && !document.hidden) refresh(); }, 5000);
refresh();
