import { formatter, language, languages, pieces, say, setLanguage, t } from './i18n.js';

const $ = id => document.getElementById(id);
const appName = document.title;
const root = document.documentElement;
const workspace = $('workspace');
const panel = $('panel');
const inspector = $('inspector');
const byId = (a, b) => formatter(Intl.Collator, { numeric: true }).compare(a, b);
// touch.css draws a phone as one panel at a time and a tablet as two.
const touch = matchMedia('(pointer: coarse)');
const phone = matchMedia('(pointer: coarse) and (max-width: 640px), (pointer: coarse) and (max-height: 500px)');
// The detail panel covers the list.
const narrow = matchMedia('(max-width: 1099px) and (not (pointer: coarse)), (pointer: coarse) and (max-width: 640px), (pointer: coarse) and (max-height: 500px)');
const installed = matchMedia('(display-mode: standalone)');

// Names here are message ids: t() puts them into words when they are drawn.
const statuses = { questions: 'waiting_questions', human: 'human_check', in_progress: 'now_and_next' };
const lanes = { open: ['lane_open', 'info'], fail: ['review_failed', 'bad'], pass: ['review_passed', 'good'], landed: ['lane_landed', 'warn'] };
const checkLabels = { pass: 'result_pass', fail: 'result_fail', human: 'human_check', unverified: 'result_unverified', other: 'other', blank: 'result_blank' };
const checkResults = { clean: ['compile_clean', 'good'], errors: ['compile_errors', 'bad'], 'not checked': ['compile_unchecked', 'warn'], stale: ['compile_stale', 'warn'] };
const verdicts = { PASS: ['review_passed', 'good'], FAIL: ['review_failed', 'bad'], none: ['review_none'] };
const builds = { open: ['build_open', 'warn'], closed: ['build_closed'], unknown: ['build_unknown'] };
const tiers = { full: 'tier_full', lite: 'tier_lite', fix: 'tier_fix', spike: 'tier_spike' };
const engines = { unreal: 'engine_unreal', unity: 'engine_unity', godot: 'engine_godot' };
// In the order the lists show them.
const phases = { active: ['phase_active', 'info'], approved: ['phase_approved', 'info'], planning: ['phase_planning'], undecided: ['phase_undecided', 'bad'],
  draft: ['phase_draft', 'warn'], confirmed: ['phase_confirmed', 'good'], none: ['phase_none'], closed: ['phase_closed', 'good'], shelved: ['phase_shelved'] };
const grants = [
  ['read', 'grant_read', /^(read|grep|find|glob|ls|list|search|notebookread)/i, 'info'],
  ['edit', 'grant_edit', /edit|write|patch/i, 'warn'],
  ['run', 'grant_run', /^(bash|eval|shell|powershell|exec|terminal)/i, 'bad'],
  ['web', 'grant_web', /^web|browser|fetch/i, 'good'],
  ['delegate', 'grant_delegate', /^(task|agent)/i, 'good'],
  ['other', 'other', /./, 'good'],
];
const icons = {
  grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  checkList: 'm3 6 1 1 2-2m-3 7 1 1 2-2m-3 7 1 1 2-2M9 6h12m-12 6h12m-12 6h12',
  board: 'M3 4h18v16H3zM9 4v16M15 4v16',
  graph: 'M3 4h6v5H3zM15 4h6v5h-6zM9 15h6v5H9zM6 9v3h12V9m-6 3v3',
  person: 'M14 4a2 2 0 1 1-4 0 2 2 0 0 1 4 0ZM5 9h14m-7 0v6m0 0-4 6m4-6 4 6',
  refresh: 'M20 10a8 8 0 0 0-14-4l-2 3m0-5v5h5m-5 5a8 8 0 0 0 14 4l2-3m0 5v-5h-5',
  settings: 'M10 3h4l.5 2.4 2 .9 2.1-1.2 2.8 2.8-1.2 2.1.9 2 2.4.5v4l-2.4.5-.9 2 1.2 2.1-2.8 2.8-2.1-1.2-2 .9-.5 2.4h-4l-.5-2.4-2-.9-2.1 1.2-2.8-2.8 1.2-2.1-.9-2L.5 16.5v-4l2.4-.5.9-2-1.2-2.1 2.8-2.8 2.1 1.2 2-.9L10 3Zm5.5 11.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0Z',
  panel: 'M3 4h18v16H3zM14 4v16',
  back: 'm14 5-7 7 7 7',
  expand: 'M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6',
  close: 'm6 6 12 12M18 6 6 18',
  more: 'M5 7h14M5 12h14M5 17h14',
  filter: 'M4 5h16l-6 7v6l-4 2v-8L4 5Z',
  phone: 'M7 3h10v18H7zM11 18h2',
  install: 'M12 4v11m-5-5 5 5 5-5M5 20h14',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6',
  chevron: 'm6 9 6 6 6-6',
  heart: 'M12 20 4.5 12.5a4.6 4.6 0 0 1 0-6.6 4.6 4.6 0 0 1 6.5 0l1 1 1-1a4.6 4.6 0 0 1 6.5 0 4.6 4.6 0 0 1 0 6.6L12 20Z',
  box: 'm12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Zm-8 4.5 8 4.5 8-4.5M12 12v9',
  external: 'M14 4h6v6M20 4 10 14M9 5H4v15h15v-5',
  bell: 'M6 17V11a6 6 0 0 1 12 0v6l2 2H4zM10 21h4',
  zoomIn: 'M5 12h14M12 5v14',
  zoomOut: 'M5 12h14',
  fit: 'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5',
};

const memory = {
  get(key) { try { return localStorage.getItem(`project-map-${key}`); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(`project-map-${key}`, value); } catch { /* Private windows keep nothing. */ } },
};
const state = { tab: 'overview', query: {}, docKind: 'plans', board: false, category: '', need: '', sort: 'id', folded: new Set(),
  tasteKind: 'records', area: '', tasteProject: '', source: '', verdict: '', tasteMark: '', ruleState: '',
  filters: false, grant: '', tests: false, allEdges: false, around: false, auto: memory.get('auto') !== 'off', open: !narrow.matches && memory.get('inspector') !== 'closed' };
// What the detail panel shows, the row of the list it began at, and how many steps back in the browser's history that list is.
let detail = null, chosen = null, steps = 0;
let graph = { module: '', view: null };
// Local tools the project lists. Each keeps its own pane, so its page stays loaded while other views are open.
const tools = new Map();
const arrival = history.state || { tab: location.hash.slice(1) };
let setup = { projects: [], this_pc: true }, current;
let data, documents = new Map(), pending, noticeTimer, detailRequest = 0, readAt = 0;

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === 'style') for (const [name, setting] of Object.entries(value)) node.style.setProperty(name, setting);
    else if (value !== null && value !== undefined) node.setAttribute(key, value);
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined && child !== false) node.append(child instanceof Node ? child : String(child));
  }
  return node;
}
function svg(tag, attrs = {}, ...children) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}
const icon = name => svg('svg', { viewBox: name === 'settings' ? '-1 1 26 27' : '0 0 24 24', class: 'hub-icon', 'aria-hidden': 'true' }, svg('path', { d: icons[name] }));
const div = (className, ...children) => el('div', { class: className }, ...children);
const span = (className, ...children) => el('span', { class: className }, ...children);
const p = (text, className) => el('p', { class: className }, ...[text].flat());
const quiet = text => p(text, 'caption');
const empty = (text, ...more) => div('empty', p(text), ...more);
const chip = (text, tone) => el('span', { class: 'chip', 'data-tone': tone }, text);
const stamp = ([id, tone]) => chip(t(id), tone);
const button = (content, action, value, className, attrs = {}) =>
  el('button', { type: 'button', class: className, 'data-action': action, 'data-value': value, ...attrs }, content);
const link = (text, action, value) => button(text, action, value, 'link');
const iconButton = (name, label, action, value) => button(icon(name), action, value, 'icon-button', { title: label, 'aria-label': label });
const count = value => formatter(Intl.NumberFormat).format(value ?? 0);
const sum = values => values.reduce((total, value) => total + value, 0);
const percent = (passed, total) => total ? `${Math.floor(passed * 100 / total)}%` : '';
const model = agent => agent.resolved_model?.split('/').at(-1).replace(/:([^:]+)$/, ' · $1') || agent.model;
const moduleName = id => id === 'root' ? t('root_folder') : id;
const isTests = id => /(^|\/)Tests$/.test(id);
const asSummary = checks => Object.keys(checkLabels).filter(id => checks[id]).map(id => `${t(checkLabels[id])} ${count(checks[id])}`).join(' · ');
const docTitle = doc => doc.title.startsWith(doc.id) ? doc.title.slice(doc.id.length).replace(/^[\s.:_-]+/, '') || doc.title : doc.title;
const matcher = view => {
  const words = (state.query[view] || '').toLowerCase().split(/\s+/).filter(Boolean);
  return words.length ? (...texts) => { const text = texts.join(' ').toLowerCase(); return words.every(word => text.includes(word)); } : null;
};
const section = (title, ...children) => el('section', { class: 'inspector-section' }, title && el('h3', {}, title), ...children);
const facts = pairs => el('dl', { class: 'meta-grid' }, pairs.filter(Boolean).map(([label, value, full]) =>
  el('div', { class: full ? 'full' : null }, el('dt', {}, label), el('dd', {}, value))));
const row = (action, value, text, { key, side, title = text } = {}) => button([key && span('key', key), span('clip', text), side && span('side', side)],
  action, value, 'row', { title });

function bar(checks, className = 'bar') {
  return el('div', { class: className, role: 'img', 'aria-label': t('checklist_summary', { summary: asSummary(checks) || t('no_records') }) },
    Object.keys(checkLabels).filter(id => checks[id]).map(id => el('i', { 'data-part': id, style: { 'flex-grow': checks[id] } })));
}
// Status lines end with their document paths and a date. The detail panel shows both in full.
function entryRow(key, index) {
  const { title } = data.design_plan.status[key].items[index];
  const date = /\((\d{4}-\d{2}-\d{2})\)\s*$/.exec(title);
  const text = title.slice(0, date?.index).replace(/\s*→\s+\S+\/\S+\.md(?:,\s*\S+\/\S+\.md)*/g, '').trim();
  return row('entry', `${key}:${index}`, text || title, { side: date?.[1].slice(5).replace('-', '/'), title });
}
function sumChecks(plans) {
  const total = Object.fromEntries(Object.keys(checkLabels).map(id => [id, 0]));
  for (const plan of plans) for (const id in total) total[id] += plan.checks[id];
  return total;
}
const linkedPlans = item => item.links.map(path => documents.get(path)).filter(doc => doc?.checks);

function showNotice(text, error = false) {
  clearTimeout(noticeTimer);
  $('notice').toggleAttribute('data-error', error);
  $('notice').textContent = text;
  noticeTimer = setTimeout(() => { $('notice').textContent = ''; }, 3700);
}
/** A problem told as a message, so it follows a change of language. */
class Problem extends Error {
  constructor(told) { super(); this.told = told; }
  get message() { return say(this.told); }
}
async function api(path, options) {
  let response, content;
  try {
    // A PC that has gone to sleep does not refuse, it just never answers.
    response = await fetch(path, { signal: AbortSignal.timeout(60000), ...options });
    content = await response.json();
  } catch {
    throw new Problem({ id: setup.this_pc && !touch.matches ? 'dashboard_unreachable' : 'pc_unreachable' });
  }
  if (!response.ok) throw new Problem(content.error || { id: 'dashboard_no_answer' });
  return content;
}
const projectApi = (path, params = {}, options) => api(`${path}?${new URLSearchParams({ project: current.key, ...params })}`, options);
const post = body => ({ method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
// Both are kept as functions, so a change of language can say them again.
let connection = () => t('reading_project'), cover = null;
function setConnection(words, tone) {
  connection = words;
  root.toggleAttribute('data-offline', tone === 'bad');
  $('connection').firstElementChild.setAttribute('data-tone', tone);
  $('connection').lastElementChild.textContent = words();
}
/** What fills the page while there is no project to show. */
function setCover(draw) {
  cover = draw;
  panel.replaceChildren(draw());
}
async function refresh(force = false) {
  if (!current) return start();
  if (pending) return pending;
  $('refresh').disabled = true;
  pending = (async () => {
    try {
      const next = await projectApi(force ? '/api/refresh' : '/api/snapshot', data && !force ? { since: data.version } : {}, force ? { method: 'POST' } : {});
      const changed = next.version !== data?.version;
      const first = !data;
      if (changed) data = next;
      else data.generated_at = next.generated_at;
      const read = new Date(data.generated_at);
      setConnection(() => t('read_at', { time: formatter(Intl.DateTimeFormat, { hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }).format(read) }), 'good');
      if (state.tab === 'taste' && data.taste && (first || force)) loadTaste();
      if (!changed) return;
      documents = new Map([...data.design_plan.design, ...data.design_plan.plans].map(doc => [doc.path, doc]));
      $('project-name').textContent = data.project;
      document.title = `${data.project} · ${appName}`;
      syncTools();
      syncRail();
      $('tab-taste').hidden = !data.taste;
      if (first && hasView(arrival.tab)) return selectTab(arrival.tab, { place: arrival });
      if (!hasView(state.tab)) return selectTab('overview');
      // Rebuilding the search field would break off text that is still being composed.
      if (!$('toolbar').contains(document.activeElement)) renderToolbar();
      render();
      // An open document keeps its text and place; everything else follows the new snapshot.
      if (first || detail?.kind !== 'doc') renderDetail();
    } catch (error) {
      const lost = touch.matches && data ? 'pc_lost' : 'read_failed';
      setConnection(() => t(lost), 'bad');
      if (data) touch.matches || showNotice(error.message, true);
      else {
        $('project-name').textContent = current.name;
        setCover(() => empty(error.message, button(t('read_again'), 'refresh')));
      }
    } finally {
      $('refresh').disabled = false;
      pending = null;
    }
  })();
  return pending;
}

/* Projects: a switch loads the page again, so nothing of the last project stays on screen. */
function openProject(key) {
  const address = key ? `?${new URLSearchParams({ project: key })}` : '';
  if (location.search === address) location.reload();
  else location.search = address;
}
function addForm(label) {
  return el('form', { class: 'project-add' }, el('label', { for: 'project-path' }, label),
    div('', el('input', { id: 'project-path', required: '', autocomplete: 'off', spellcheck: 'false', placeholder: t('example_folder') }), el('button', { class: 'primary' }, t('add'))),
    quiet(t('add_project_help')));
}
function drawProjects() {
  $('project-menu').replaceChildren(...current ? [...setup.projects.map(item => div('project-row',
    button([el('b', {}, item.name), el('span', { class: 'caption clip', title: item.path }, item.path), item.error && span('caption problem', say(item.error))],
      'project', item.key, 'pick', { 'aria-current': item.key === current.key ? 'true' : null }),
    setup.this_pc && iconButton('close', t('remove_from_list'), 'forget', item.key))), setup.this_pc ? addForm(t('add_another_project')) : quiet(t('add_on_the_pc'))]
    : [quiet(t('no_projects_yet'))]);
  drawAppSettings();
}
async function start() {
  try {
    setup = await api('/api/projects');
  } catch (error) {
    setConnection(() => t('read_failed'), 'bad');
    return setCover(() => empty(error.message, button(t('connect_again'), 'refresh')));
  }
  const wanted = new URLSearchParams(location.search).get('project') || memory.get('project');
  current = setup.projects.find(item => item.key === wanted) || setup.projects[0];
  drawProjects();
  if (current) {
    memory.set('project', current.key);
    return refresh();
  }
  setConnection(() => t('no_project'), 'warn');
  setInspector(false);
  setCover(() => el('section', { class: 'card welcome' }, div('card-head', el('h2', {}, t('add_your_project'))),
    div('stack', p(t('welcome_text')), setup.this_pc ? addForm(t('project_folder')) : quiet(t('add_on_the_pc')))));
}

function attention() {
  const { live_units: live, design_plan: { status, plans } } = data;
  const failed = plans.filter(plan => !plan.past && plan.checks.fail).sort((a, b) => b.checks.fail - a.checks.fail || byId(a.id, b.id));
  const rejected = live.units.filter(unit => unit.lane === 'fail');
  const entries = key => status[key].items.map((_, index) => () => entryRow(key, index));
  return [
    { label: t(statuses.questions), tone: 'warn', total: status.questions.count, rows: entries('questions'), more: ['status', 'questions'],
      note: t('questions_note') },
    { label: t('rejected_work'), tone: 'bad', total: rejected.length, more: ['tab', 'units'],
      note: t('rejected_note'),
      rows: rejected.map(unit => () => row('unit', unit.id, say(unit.title), { key: unit.id, side: unit.review.round && t('round', { round: unit.review.round }) })) },
    { label: t('failed_rows'), tone: 'bad', total: sum(failed.map(plan => plan.checks.fail)), more: ['need', 'fail'],
      note: t('failed_rows_note'),
      rows: failed.map(plan => () => row('doc', plan.path, docTitle(plan), { key: plan.id, side: t('items', { count: plan.checks.fail }) })) },
    { label: t('human_check'), tone: 'info', total: status.human.count, rows: entries('human'), more: ['status', 'human'],
      note: t('human_note') },
  ];
}
// A phone has room for four views. The rest, with the project's main documents, are in the sheet named More.
const besides = () => navigation().map(tab => tab.dataset.tab).filter(id => !['overview', 'docs', 'units', data.taste ? 'taste' : 'agents'].includes(id));
function syncMore() {
  const rest = besides();
  for (const tab of navigation()) tab.toggleAttribute('data-more', rest.includes(tab.dataset.tab));
  const entry = (name, text, action, value) => button([icon(name), text], action, value, 'sheet-row');
  $('more').replaceChildren(...rest.map(id => entry(views[id].icon, say(views[id].title), 'tab', id)), entry('panel', t('about_this_view'), 'aside', ''),
    el('h2', {}, t('source_documents')), div('actions', sourceLinks()));
}
function syncRail() {
  syncMore();
  const waiting = attention();
  const urgent = waiting[0].total + waiting[1].total;
  const totals = { overview: [urgent, urgent ? 'bad' : null], docs: [data.design_plan.plans.length + data.design_plan.design.length],
    units: [data.live_units.units.length], code: [data.code_arch.modules.length], agents: [data.agents.nodes.length] };
  for (const [tab, [total, tone]] of Object.entries(totals)) {
    const badge = $(`tab-${tab}`).querySelector('.count');
    badge.textContent = count(total);
    badge.toggleAttribute('data-tone', !!tone);
    if (tone) badge.dataset.tone = tone;
  }
  $('sources').replaceChildren(el('h2', {}, t('source_documents')), ...sourceLinks());
  if (!setup.this_pc && tools.has('asset-hub') && !tools.get('asset-hub').status) syncTool('asset-hub');
}
function sourceLinks() {
  const plan = data.design_plan;
  return [button(t('status_board'), 'doc', plan.status_path), button(t('roadmap'), 'doc', plan.roadmap_path), button(t('design_index'), 'doc', plan.index),
    plan.schedule.length ? button(t('release_schedule'), 'schedule', '') : ''];
}

/* Toolbar: one search field per view, then its filters. */
const searchBox = placeholder => el('label', { class: 'search' }, icon('search'),
  el('input', { id: 'search', type: 'search', placeholder, 'aria-label': placeholder, autocomplete: 'off' }), el('kbd', { 'aria-hidden': 'true' }, '/'));
const picker = (key, label, options) => el('select', { id: `pick-${key}`, 'data-state': key, 'aria-label': label, 'data-on': state[key] && key !== 'sort' ? '' : null },
  options.map(([value, text]) => el('option', { value, selected: value === state[key] ? '' : null }, text)));
const toggle = (key, text) => el('label', { class: 'toggle' }, el('input', { id: `pick-${key}`, type: 'checkbox', 'data-state': key, checked: state[key] ? '' : null }), text);
const segments = (action, label, options, current, off = []) => el('div', { class: 'segmented', role: 'group', 'aria-label': label },
  options.map(([value, text]) => button(text, action, value, null, { 'aria-pressed': value === current, disabled: off.includes(value) ? '' : null })));

// The navigation follows this list. The project's local tools join it as views with a `tool`.
const views = {
  overview: { title: { id: 'overview' }, short: { id: 'overview' }, icon: 'grid', body: overview, aside: projectFacts, tools: () => [searchBox(t('search_all'))] },
  docs: { title: { id: 'design_and_plans' }, short: { id: 'documents_short' }, icon: 'checkList', body: docsView, aside: docsFacts, tools: docTools },
  units: { title: { id: 'work_units' }, short: { id: 'work_short' }, icon: 'board', body: unitsView, aside: nextWork, tools: () => [searchBox(t('search_units')),
    data && stamp(builds[data.live_units.build_window])] },
  code: { title: { id: 'code_map' }, icon: 'graph', body: codeView, aside: hubFacts, tools: () => [searchBox(t('search_code')),
    segments('around', t('map_range'), [['all', t('map_all')], ['near', t('map_near')]], state.around ? 'near' : 'all', graph.module ? [] : ['near']),
    !state.around && segments('edges', t('map_lines'), [['main', t('map_lines_main')], ['all', t('map_lines_all')]], state.allEdges ? 'all' : 'main'), toggle('tests', t('with_tests'))] },
  agents: { title: { id: 'agents' }, short: { id: 'agents_short' }, icon: 'person', body: agentsView, aside: flowFacts, tools: () => [searchBox(t('search_agents')),
    picker('grant', t('filter_by_grant'), [['', t('every_grant')], ...grants.slice(1, 5).map(([id, label]) => [id, t('has_grant', { grant: t(label) })]), ['mcp', t('has_mcp')]])] },
  taste: { title: { id: 'taste' }, short: { id: 'taste' }, icon: 'heart', body: tasteView, aside: tasteFacts, tools: tasteTools },
};
// Only a project that names its taste tool has this view.
const hasView = id => Object.hasOwn(views, id) && (id !== 'taste' || !data || data.taste);
const navigation = () => [...$('tabs').querySelectorAll('[role=tab]:not([hidden])')];
function addTab(id, view) {
  $('tabs').append(el('button', { type: 'button', role: 'tab', id: `tab-${id}`, 'data-tab': id, tabindex: -1, 'aria-selected': 'false', 'aria-controls': view.tool ? 'tool' : 'panel' },
    icon(view.icon), span('label'), view.short && span('short touch-only'), span('count')));
  nameTab(id, view);
}
function nameTab(id, view) {
  const tab = $(`tab-${id}`);
  tab.title = tab.querySelector('.label').textContent = say(view.title);
  if (view.short) tab.querySelector('.short').textContent = say(view.short);
}
const tally = text => { $('tally').textContent = text; };

// Redraw a region without losing the reader's scroll position or keyboard focus.
const focusKey = node => node.id || `${node.dataset.action}:${node.dataset.value}`;
function keep(host, draw) {
  const focused = host.contains(document.activeElement) && document.activeElement !== host ? focusKey(document.activeElement) : null;
  const places = new Map([...host.querySelectorAll('[data-scroll]')].map(node => [node.dataset.scroll, [node.scrollLeft, node.scrollTop]]));
  draw();
  for (const node of host.querySelectorAll('[data-scroll]')) {
    const place = places.get(node.dataset.scroll);
    if (place) node.scrollTo(...place);
  }
  if (focused) [...host.querySelectorAll('button,input,select,[tabindex]')].find(node => focusKey(node) === focused)?.focus({ preventScroll: true });
}
function renderToolbar() {
  const bar = $('toolbar');
  const parts = views[state.tab].tools().filter(Boolean), search = parts[0]?.matches('.search') && parts.shift();
  const filters = parts.some(part => part.matches('select,.segmented,.toggle')) && div('filters', parts);
  const used = ['category', 'need', 'grant', 'area', 'tasteProject', 'source', 'verdict', 'tasteMark', 'ruleState'].some(key => $(`pick-${key}`) ? state[key] : false);
  keep(bar, () => bar.replaceChildren(...[search, filters && button(icon('filter'), 'filters', '', 'icon-button touch-only', { title: t('filters'), 'aria-label': t('filters'), 'aria-expanded': state.filters, 'data-on': used ? '' : null }),
    ...filters ? [filters] : parts, div('chrome-spacer'), el('output', { id: 'tally', 'aria-live': 'polite' })].filter(Boolean)));
  bar.toggleAttribute('data-filters', state.filters);
  if ($('search')) $('search').value = state.query[state.tab] || '';
}
function render() {
  if (!data || views[state.tab].tool) return;
  keep(panel, () => panel.replaceChildren(...[views[state.tab].body()].flat()));
  if (state.tab === 'code') drawGraph();
  markSelection();
}
function selectTab(tab, { focus = false, step = false, place = {} } = {}) {
  if (!hasView(tab)) tab = 'overview';
  const moved = tab !== state.tab, back = steps;
  if (step && moved) leave();
  state.tab = tab;
  ({ detail = null, chosen = null, steps = 0 } = place);
  for (const button of $('tabs').querySelectorAll('[role=tab]')) {
    const selected = button.dataset.tab === tab;
    button.setAttribute('aria-selected', selected);
    button.tabIndex = selected ? 0 : -1;
    if (selected && focus) button.focus();
  }
  $('more-button').toggleAttribute('data-on', !!$(`tab-${tab}`).hasAttribute('data-more'));
  if (tab === 'code') {
    graph.module = detail?.kind === 'module' ? detail.value : '';
    if (!graph.module) state.around = false;
  }
  const { tool } = views[tab];
  $('tool').hidden = !tool;
  for (const [id, item] of tools) item.pane.hidden = id !== tab;
  workspace.toggleAttribute('data-tool', !!tool);
  $('inspector-toggle').disabled = !!tool;
  (tool ? $('tool') : panel).setAttribute('aria-labelledby', `tab-${tab}`);
  $('view-title').textContent = say(views[tab].title);
  setWide(false);
  if (narrow.matches) setInspector(!!place.open);
  note(step && moved);
  renderToolbar();
  if (tool) return void syncTool(tab);
  if (tab === 'taste' && data) loadTaste();
  render();
  renderDetail(place.read);
  panel.scrollTop = place.scroll || 0;
  if (step && !moved && back) history.go(-back);
}

/* Where the reader is. Each step into a view, a detail or an open sheet is one entry in the browser's history,
   so Back on a phone returns inside the app and leaves it only from the first screen. */
function note(step) {
  // A choice made in an open sheet takes the sheet's place.
  history[step && !history.state?.sheet ? 'pushState' : 'replaceState']({ tab: state.tab, detail, chosen, steps, open: state.open }, '', `#${state.tab}`);
}
function leave() {
  if (!history.state?.sheet) history.replaceState({ ...history.state, scroll: panel.scrollTop, read: $('detail-body').scrollTop }, '');
}
function arrive(place) {
  if (place.tab !== state.tab) return selectTab(place.tab, { place });
  const left = chosen, same = JSON.stringify(detail) === JSON.stringify(place.detail || null);
  ({ detail = null, chosen = null, steps = 0 } = place);
  if (narrow.matches) setInspector(!!place.open);
  if (same) return;
  setWide(false);
  if (state.tab === 'code') lightModule(detail?.kind === 'module' ? detail.value : detail ? graph.module : '');
  renderDetail(place.read);
  if (detail) $('detail-body').focus({ preventScroll: true });
  else if (left) [...panel.querySelectorAll('button[data-action],.node')].find(node => node.dataset.action === left.kind && node.dataset.value === left.value)?.focus({ preventScroll: true });
}
addEventListener('popstate', event => {
  for (const sheet of document.querySelectorAll('[popover]:popover-open')) sheet.hidePopover();
  // An address typed by hand has no place of its own yet.
  arrive(event.state || { tab: hasView(location.hash.slice(1)) ? location.hash.slice(1) : state.tab });
  if (!event.state) note();
});
for (const sheet of document.querySelectorAll('[popover]')) sheet.addEventListener('beforetoggle', event => {
  if (!touch.matches) return;
  if (event.newState === 'open') {
    leave();
    history[history.state.sheet ? 'replaceState' : 'pushState']({ ...history.state, sheet: sheet.id }, '');
  } else if (history.state?.sheet === sheet.id) history.back();
});

/* Local tools in the content area */
function syncTools() {
  const names = JSON.stringify(data.tools);
  if ($('tabs').dataset.tools === names) return;
  $('tabs').dataset.tools = names;
  $('tool-heading')?.remove();
  for (const id of tools.keys()) { $(`tab-${id}`).remove(); delete views[id]; }
  tools.clear();
  $('tool').replaceChildren();
  if (data.tools.length) $('tabs').append(el('h2', { id: 'tool-heading', role: 'presentation', 'data-msg': 'local_tools' }, t('local_tools')));
  for (const { id, name } of data.tools) {
    const pane = el('div', { class: 'tool-pane', hidden: '' });
    tools.set(id, { name, pane });
    $('tool').append(pane);
    views[id] = { title: name, icon: 'box', tool: true, tools: () => toolStatus(id) };
    addTab(id, views[id]);
  }
}
function toolStatus(id) {
  const { status, starting } = tools.get(id);
  const page = status?.running;
  return [el('span', { class: 'loaded-count' }, el('i', { class: 'status-dot', 'data-tone': page ? 'good' : null }),
    starting ? t('tool_starting') : !status ? t('tool_checking') : page?.url ? page.url.replace(/^http:\/\/|\/$/g, '') : page ? t('tool_on_the_pc') : t('tool_not_running')),
  id === 'asset-hub' && hubNotices('icon-link'), iconButton('refresh', t('check_again'), 'probe', id), page?.url && el('a', { class: 'icon-link', href: page.url, target: '_blank', rel: 'noopener noreferrer', title: t('open_in_browser'), 'aria-label': t('open_in_browser') }, icon('external'))];
}
async function syncTool(id) {
  const tool = tools.get(id);
  if (tool.starting) return;
  try {
    tool.status = await projectApi('/api/tool', { id });
  } catch (error) { return showNotice(error.message, true); }
  drawTool(id);
  if (id !== 'asset-hub') return;
  drawAppSettings();
  if (state.tab === 'overview') render();
}
// Whether new review requests are announced. Each device turns that on for itself, in the asset hub's own settings.
function hubNotices(className) {
  const notices = tools.get('asset-hub')?.status?.notifications;
  if (!notices) return null;
  const text = notices.devices ? t('hub_notices_on', { count: notices.devices }) : t('hub_notices_off'), small = className === 'icon-link';
  return el('a', { class: className, href: notices.address, target: '_blank', rel: 'noopener', title: `${text}. ${t('hub_notices_help')}`, 'aria-label': small ? text : null, 'data-tone': notices.devices ? 'good' : null },
    icon('bell'), small ? null : [span('', text), icon('external')]);
}
// From another device a tool opens in its own window, at the private address its own settings made.
const awayLink = (id, className) => el('a', { class: className, href: tools.get(id).status.address, target: '_blank', rel: 'noopener' }, icon('box'), t('open_tool', { name: tools.get(id).name }), icon('external'));
function awayLines(id) {
  const { name, status } = tools.get(id);
  return status.address ? [awayLink(id, 'big-link'), id === 'asset-hub' && hubNotices('hub-notices'), p(t('tool_own_app'), 'muted')]
    : !status.running ? [p(t('tool_off_on_pc', { name }))]
      : [p(t('tool_no_address', { name })), p(id === 'asset-hub' ? t('hub_needs_phone_access') : t('tool_needs_serve'), 'muted')];
}
// The hub starts in this page's language and colors with its side columns closed. Its saved settings stay as they are.
function hubAddress(url) {
  const theme = root.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  return `${url}/?${new URLSearchParams({ lang: language, theme, folders: 0, details: 0 })}`;
}
function drawTool(id) {
  const { pane, status, starting } = tools.get(id), name = say(tools.get(id).name);
  if (state.tab === id) renderToolbar();
  const page = status.running;
  if (page?.embeddable) {
    // A loaded page is kept as it is: it may hold a review that is still being written.
    if (pane.querySelector('iframe')?.dataset.page !== page.url) pane.replaceChildren(el('iframe', { 'data-page': page.url, src: id === 'asset-hub' ? hubAddress(page.url) : page.url, allow: 'clipboard-write; fullscreen' }));
    pane.querySelector('iframe').title = name;
    return;
  }
  const command = status.command && [el('pre', {}, status.command), div('actions', button(t('copy_command'), 'copy', status.command))];
  const [title, ...lines] = !status.this_pc ? [name, ...awayLines(id)]
    : page ? [t('tool_not_embeddable', { name }), p(t('tool_not_embeddable_text')),
      div('actions', el('a', { href: page.url, target: '_blank', rel: 'noopener noreferrer' }, t('open_in_browser'))),
      command && p(t('hub_restart_with')), command]
      : status.can_start ? [t('tool_is_off', { name }), p(t('hub_can_start')),
        div('actions', button(starting ? t('tool_starting') : t('start_tool', { name }), 'start-hub', id, 'primary', { disabled: starting ? '' : null })),
        el('details', {}, el('summary', { class: 'caption' }, t('command_yourself')), div('stack', command))]
        : command ? [t('tool_not_found', { name }), p(t('hub_run_command')), command]
          : [t('tool_silent', { name }), p(t('tool_run_at', { url: status.url }))];
  const content = el('section', { class: 'card' }, div('card-head', icon('box'), el('h2', {}, title)), div('stack', lines.flat().filter(Boolean)));
  if (pane.textContent !== content.textContent) keep(pane, () => pane.replaceChildren(content));
}

/* Overview */
function overview() {
  const found = matcher('overview');
  if (found) return searchResults(found);
  const { design_plan: plan } = data;
  tally(t('checks_passed', { rate: percent(plan.checks.pass, sum(Object.values(plan.checks))) || t('no_records') }));
  const cards = attention().map(({ label, tone, total, rows, more, note }) => el('section', { class: 'card attention', 'data-tone': tone, 'data-calm': total ? null : '' },
    div('card-head', span('big', count(total)), el('h2', {}, label), rows.length > 3 ? link(t('show_all'), ...more) : null), p(note, 'card-note'),
    div('rows', rows.length ? rows.slice(0, 3).map(draw => draw()) : quiet(t('nothing_waiting')))));
  const goals = plan.milestones.map(item => {
    const checks = sumChecks(linkedPlans(item));
    return button([span('key', item.id), span('clip', item.title.replace(/\s*→\s*(?:주|note)\s.*$/i, '')), bar(checks),
      span('side', percent(item.progress.passed, item.progress.total) || t('none'))], 'milestone', item.id, 'row goal', { title: item.title });
  });
  const next = plan.status.in_progress.items.map((_, index) => entryRow('in_progress', index));
  const work = el('section', { class: 'card half' }, div('card-head', el('h2', {}, t(statuses.in_progress)), span('caption', t('entries', { count: next.length }))),
    p(t('now_and_next_note'), 'card-note'),
    div('rows', next.length ? next : quiet(t('board_empty'))));
  const hub = tools.get('asset-hub')?.status;
  return el('div', { class: 'scroll overview', 'data-scroll': 'overview' }, hub?.address && !hub.this_pc ? div('hub-card', awayLink('asset-hub', 'card big-link'), hubNotices('hub-notices')) : null, cards,
    el('section', { class: 'card' }, div('card-head', el('h2', {}, t('current_results')), pastFailures()),
      p(t('current_results_note'), 'card-note'),
      div('checks-body', bar(plan.checks, 'bar large'), legend(plan.checks))),
    work, el('section', { class: 'card half' }, div('card-head', el('h2', {}, t('release_goals')), span('caption', t('pass_rate'))),
      p(t('release_goals_note'), 'card-note'),
      div('rows', goals.length ? goals : quiet(t('no_release_goals')))));
}
const pastFailures = () => data.design_plan.past_failures ? link(t('past_failures', { count: data.design_plan.past_failures }), 'need', 'past') : null;
function legend(checks) {
  const total = sum(Object.values(checks));
  return div('legend', total ? Object.keys(checkLabels).filter(id => checks[id]).map(id => {
    const content = [el('i', { 'data-part': id }), t(checkLabels[id]), el('b', {}, count(checks[id]))];
    return id in needs.plans ? button(content, 'need', id, null, { title: t('show_plans', { what: t(needs.plans[id]) }) }) : span('', content);
  }) : quiet(t('no_check_rows')));
}
function searchResults(found) {
  const { design_plan: plan, code_arch: code, live_units: live, agents } = data;
  const files = code.modules.flatMap(module => module.files);
  const groups = [
    [t('design_and_plans'), [...plan.design, ...plan.plans].filter(doc => found(doc.title, doc.path, doc.status)).map(doc => () => row('doc', doc.path, docTitle(doc), { key: doc.id, side: t(phases[doc.category][0]) }))],
    [t('work_units'), live.units.filter(unit => found(unit.id, say(unit.title), unit.plan_title)).map(unit => () => row('unit', unit.id, say(unit.title), { key: unit.id, side: t(lanes[unit.lane][0]) }))],
    [t('agents'), agents.nodes.filter(agent => found(agent.id, say(agent.summary), model(agent))).map(agent => () => row('agent', agent.id, say(agent.summary), { key: agent.id }))],
    [t('code_modules'), code.modules.filter(module => found(moduleName(module.id))).map(module => () => row('module', module.id, moduleName(module.id), { side: t('lines', { count: module.loc }) }))],
    [t('code_files'), files.filter(file => found(file.name)).map(file => () => row('doc', file.path, file.name, { side: t('lines', { count: file.loc }) }))],
  ].filter(([, rows]) => rows.length);
  tally(t('found_count', { count: sum(groups.map(([, rows]) => rows.length)) }));
  if (!groups.length) return empty(t('found_nothing'));
  return el('div', { class: 'scroll overview', 'data-scroll': 'results' }, groups.map(([title, rows]) => el('section', { class: 'card' },
    div('card-head', el('h2', {}, title), span('caption', t('entries', { count: rows.length }))),
    div('rows', rows.slice(0, 40).map(draw => draw()), rows.length > 40 ? quiet(t('first_40')) : null))));
}
function projectFacts() {
  const { agents, design_plan: plan, code_arch: code, live_units: live } = data;
  const { headers, cpp, loc } = code.totals;
  return [t('project'), data.project || t('at_a_glance'), [
    el('section', { class: 'inspector-section narrow-only' }, el('h3', {}, t('source_documents')), div('actions', sourceLinks())),
    section(t('size'), facts([data.engine && [t('engine'), t(engines[data.engine]), true], [t('design_documents'), t('confirmed_of', { total: plan.design.length, count: plan.confirmed })], [t('plan_documents'), t('documents', { count: plan.plans.length })],
      [t('code'), t('lines', { count: loc })], [t('code_files'), headers ? t('headers_and_sources', { headers, sources: cpp }) : t('files', { count: cpp })],
      [t('agents'), t('roles_count', { count: agents.nodes.length })], [t('open_work'), t('items', { count: live.open_count }) + (data.engine === 'unreal' ? `, ${t(builds[live.build_window][0])}` : '')]])),
    section(t('reading_checklists'), el('p', { class: 'muted' }, t('reading_checklists_text'))),
    plan.schedule.length ? section(t('until_release'), plan.schedule.map(item => div('', span('caption', item.period), p(item.title)))) : null,
  ]];
}

/* Design and plan documents */
const needs = {
  plans: { fail: 'need_fail', human: 'need_human', unverified: 'need_unverified', blank: 'need_blank', past: 'need_past' },
  design: { questions: 'need_questions' },
};
const sorts = {
  id: ['sort_id', () => 0],
  fail: ['sort_fail', (a, b) => b.checks.fail - a.checks.fail],
  left: ['sort_left', (a, b) => (b.total - b.checks.pass) - (a.total - a.checks.pass)],
  rate: ['sort_rate', (a, b) => (a.total ? a.checks.pass / a.total : 2) - (b.total ? b.checks.pass / b.total : 2)],
  questions: ['sort_questions', (a, b) => b.open_questions - a.open_questions],
};
function docTools() {
  const plans = state.docKind === 'plans';
  const categories = data ? new Set(data.design_plan[state.docKind].map(doc => doc.category)) : [];
  return [searchBox(t('search_docs')),
    segments('doc-kind', t('document_kind'), [['plans', t('plans')], ['design', t('design')]], state.docKind),
    picker('category', t('document_status'), [['', t('every_status')], ...Object.keys(phases).filter(phase => categories.has?.(phase)).map(phase => [phase, t(phases[phase][0])])]),
    picker('need', t('to_check'), [['', t('to_check_all')], ...Object.entries(needs[state.docKind]).map(([id, label]) => [id, t(label)])]),
    picker('sort', t('sort'), (plans ? ['id', 'fail', 'left', 'rate'] : ['id', 'questions']).map(id => [id, t(sorts[id][0])])),
    segments('layout', t('layout'), [['table', t('layout_table')], ['board', t('layout_board')]], state.board ? 'board' : 'table')];
}
function docsView() {
  const all = data.design_plan[state.docKind];
  const plans = state.docKind === 'plans';
  const found = matcher('docs');
  const waiting = new Set(data.design_plan.status.human.items.flatMap(item => item.links));
  // Closed and shelved plans are history, so what they left behind is not asked for as work.
  const left = id => doc => !doc.past && doc.checks[id];
  const needed = { questions: doc => doc.open_questions, human: doc => left('human')(doc) || waiting.has(doc.path),
    past: doc => doc.past && doc.checks.fail }[state.need] || left(state.need);
  const docs = all.filter(doc => (!state.category || doc.category === state.category) && (!state.need || needed(doc))
    && (!found || found(doc.title, doc.path, doc.status)));
  docs.sort((a, b) => sorts[state.sort][1](a, b) || (a.id === '00') - (b.id === '00') || byId(a.id, b.id));
  tally(t('shown_of', { shown: docs.length, total: all.length }));
  if (!docs.length) return empty(all.length ? t('no_matching_documents') : t('no_documents_in', { folder: data.design_plan[plans ? 'plans_path' : 'design_path'] }),
    all.length ? button(t('clear_filters'), 'clear') : null);
  const groups = Map.groupBy ? Map.groupBy(docs, doc => doc.category) : docs.reduce((map, doc) => map.set(doc.category, [...map.get(doc.category) || [], doc]), new Map());
  const order = Object.keys(phases);
  const ordered = [...groups].sort(([a], [b]) => order.indexOf(a) - order.indexOf(b));
  if (state.board) return el('div', { class: 'board', 'data-scroll': 'docs-board' }, ordered.map(([phase, items]) => lane(t(phases[phase][0]), phases[phase][1], items.map(doc =>
    button([span('pick-head', span('mono', doc.id), docMarks(doc)), el('b', {}, docTitle(doc)), plans ? bar(doc.checks) : null,
      plans ? span('caption', planCount(doc)) : null], 'doc', doc.path, 'pick')))));
  return el('div', { class: 'scroll', 'data-scroll': `docs-${state.docKind}` }, el('table', { class: 'data docs' },
    el('thead', {}, el('tr', {}, [['key', t('number')], ['', t('document')], plans && ['progress', t('checklist')], ['marks', t('to_check')], ['links', t('links')]].filter(Boolean)
      .map(([name, text]) => el('th', { scope: 'col', class: name }, text)))),
    ordered.map(([phase, items]) => {
      const open = !state.folded.has(phase) || !!found;
      return el('tbody', {}, el('tr', { class: 'group' }, el('th', { colspan: plans ? 5 : 4, scope: 'rowgroup' },
        button([icon('chevron'), el('i', { class: 'status-dot', 'data-tone': phases[phase][1] }), t(phases[phase][0]), el('small', {}, count(items.length))], 'fold', phase, 'group-toggle', { 'aria-expanded': open }))),
        open ? items.map(doc => el('tr', { 'data-action': 'doc', 'data-value': doc.path },
          el('td', { class: 'key' }, doc.id),
          el('td', {}, button(docTitle(doc), 'doc', doc.path, 'link', { title: doc.title }),
            el('span', { class: 'caption clip', title: doc.status || doc.summary }, [tierOf(doc), doc.summary || doc.status].filter(Boolean).join(' · ') || doc.path)),
          plans ? el('td', { class: 'progress' }, bar(doc.checks), span('caption', el('span', { class: 'long' }, planCount(doc)),
            el('span', { class: 'brief' }, doc.total ? `${count(doc.checks.pass)} / ${count(doc.total)}` : t('none')), el('span', { class: 'short' }, doc.checks.fail && !doc.past ? ` ${t('failed_short', { count: doc.checks.fail })}` : ''))) : null,
          el('td', { class: 'marks' }, docMarks(doc)),
          el('td', { class: 'links' }, doc.links.length || ''))) : null);
    })));
}
const tierOf = doc => { const id = tiers[/\b(full|lite|fix|spike)\b/.exec(doc.tier)?.[1]]; return id && t(id); };
const planCount = doc => doc.total ? t('rows_passed', { passed: doc.checks.pass, total: doc.total, rate: percent(doc.checks.pass, doc.total) }) : t('no_checklist');
const docMarks = doc => span('actions', doc.checks?.fail ? doc.past ? chip(t('failed_then', { count: doc.checks.fail })) : chip(t('failed_short', { count: doc.checks.fail }), 'bad') : null,
  doc.checks?.human ? chip(t('human_short', { count: doc.checks.human }), doc.past ? null : 'info') : null, doc.open_questions ? chip(t('questions_short', { count: doc.open_questions }), 'warn') : null);
function lane(title, tone, items) {
  return el('section', { class: 'lane' }, el('h2', { class: 'lane-head' }, el('i', { class: 'status-dot', 'data-tone': tone }), title, el('span', {}, count(items.length))),
    el('div', { class: 'lane-items', 'data-scroll': `lane-${title}` }, items.length ? items : quiet(t('none'))));
}
function docsFacts() {
  const plan = data.design_plan;
  if (state.docKind === 'plans') return [t('plans'), t('current_checklists'), [section(null, bar(plan.checks, 'bar large'), legend(plan.checks), pastFailures()),
    section(t('most_failed_plans'), attention()[2].rows.slice(0, 12).map(draw => draw()))]];
  const asked = plan.design.filter(doc => doc.open_questions);
  return [t('design'), t('open_questions'), asked.length ? asked.map(doc => section(link(doc.title, 'doc', doc.path), el('ul', { class: 'stack' }, doc.questions.map(text => el('li', {}, text)))))
    : [section(null, quiet(t('no_open_questions')))]];
}

/* Work units */
function unitsView() {
  const { units, units_path: folder } = data.live_units;
  const found = matcher('units');
  const shown = found ? units.filter(unit => found(unit.id, say(unit.title), unit.plan_id, unit.plan_title, ...unit.owned, ...unit.claims)) : units;
  tally(t('shown_of', { shown: shown.length, total: units.length }));
  if (!units.length) return empty(t('no_units', { folder }));
  return el('div', { class: 'board', 'data-scroll': 'units' }, Object.entries(lanes).map(([key, [title, tone]]) => lane(t(title), tone, shown.filter(unit => unit.lane === key).map(unit => {
    const errors = unit.check_counts.errors;
    return button([span('pick-head', span('mono clip', unit.id), unit.blocked_by.length ? chip(t('waits_for_work'), 'warn') : null), el('b', {}, say(unit.title)),
      span('caption', say(unit.stage)), span('actions', errors ? chip(t('errors_short', { count: errors }), 'bad') : null,
        key === 'landed' && unit.review.verdict === 'FAIL' ? stamp(verdicts.FAIL) : null,
        span('caption', t('unit_counts', { files: unit.owned.length + unit.claims.length, checks: unit.checks.length })))], 'unit', unit.id, 'pick', { title: say(unit.title) });
  }))));
}
function nextWork() {
  const items = data.design_plan.status.in_progress.items;
  return [t('status_board'), t(statuses.in_progress), [section(null, items.length ? div('files', items.map((_, index) => entryRow('in_progress', index))) : quiet(t('board_empty')))]];
}

/* Taste log. The project's taste tool owns the records; this page only shows them and passes on choices. */
const sources = { hub: 'asset_hub', ask: 'from_ask', chat: 'from_chat', playtest: 'from_playtest' };
const sourceName = ({ source }) => sources[source] ? t(sources[source]) : source;
const judgements = { approved: ['verdict_approved', 'good'], changes: ['verdict_changes', 'warn'], hold: ['verdict_hold', 'info'], none: ['verdict_none'] };
const setAside = { withdrawn: ['record_withdrawn', 'bad'], wrong: ['record_wrong', 'bad'] };
const ruleStates = { draft: ['phase_draft', 'warn'], confirmed: ['phase_confirmed', 'good'], rejected: ['rule_rejected', 'bad'] };
const localDay = new Intl.DateTimeFormat('sv-SE');
const dayName = date => formatter(Intl.DateTimeFormat, { year: 'numeric', month: 'long', day: 'numeric', weekday: 'short' }).format(date);
// Some answers carry only a date, others the exact moment.
const dayOf = at => at.length === 10 ? at : localDay.format(new Date(at));
const momentOf = at => at.length === 10 ? dayName(new Date(`${at}T00:00`))
  : `${dayName(new Date(at))} ${formatter(Intl.DateTimeFormat, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(at))}`;
const taste = { view: null, error: null, turn: Promise.resolve() };
const tasteApi = change => projectApi('/api/taste', {}, change && post({ change }));
const mediaUrl = (item, width) => `/api/taste/media?${new URLSearchParams({ project: current.key, file: item.file, ...width && { width } })}`;
const pickedOptions = record => record.options.filter(option => record.picked.includes(option.key));
const plain = text => text.replace(/\s+/g, ' ');

// One request at a time, in the order they were made.
const loadTaste = change => (taste.turn = taste.turn.then(async () => {
  try {
    taste.view = await tasteApi(change);
    taste.error = null;
    if (change) showNotice(t('saved'));
  } catch (error) {
    if (taste.view) {
      showNotice(error.message, true);
      if (state.tab === 'taste') renderToolbar();
      return;  // What was typed stays on screen.
    }
    taste.error = error;
  }
  if (state.tab !== 'taste') return;
  if (document.activeElement.id !== 'search') renderToolbar();
  render();
  renderDetail();
}));
// Another device reads the log. Changing it runs the project's tool, so that stays on this PC.
const readOnly = () => quiet(t('taste_read_only'));
function tasteTools() {
  if (!taste.view) return [];
  const { records, domains, paused } = taste.view;
  const kinds = segments('taste-kind', t('view_as'), [['records', t('records')], ['rules', t('rules')]], state.tasteKind);
  const recording = setup.this_pc && el('label', { class: 'toggle', title: t('taste_pause_help') },
    el('input', { id: 'taste-recording', type: 'checkbox', checked: paused ? null : '' }), paused ? t('taste_paused') : t('taste_recording'));
  if (state.tasteKind === 'rules') return [searchBox(t('search_rules')), kinds, picker('ruleState', t('rule_state'), [['', t('every_status')], ...Object.entries(ruleStates).map(([id, [label]]) => [id, t(label)])]), recording];
  const projects = [...new Set(records.map(record => record.project))].sort(byId);
  return [searchBox(t('search_records')), kinds,
    picker('area', t('area'), [['', t('every_area')], ...domains.map(name => [name, name]), ['none', t('no_area')]]),
    projects.length > 1 && picker('tasteProject', t('project'), [['', t('every_project')], ...projects.map(name => [name, name])]),
    picker('source', t('source'), [['', t('every_source')], ...Object.entries(sources).map(([id, label]) => [id, t(label)])]),
    picker('verdict', t('verdict'), [['', t('every_verdict')], ...Object.entries(judgements).map(([id, [label]]) => [id, t(label)])]),
    picker('tasteMark', t('mark'), [['', t('every_record')], ['weak', t('weak_only')], ['strong', t('without_weak')], ['media', t('with_media')], ['edited', t('corrected_records')], ['aside', t('aside_records')]]), recording];
}
function tasteView() {
  if (!taste.view) return taste.error ? empty(taste.error.message, button(t('read_again'), 'taste-reload')) : empty(t('taste_reading'));
  const { paused, paused_at: since } = taste.view;
  return [paused && el('div', { class: 'taste-paused', role: 'status' }, el('i', { class: 'status-dot', 'data-tone': 'warn' }),
    el('p', {}, el('b', {}, t('taste_paused_title')), ' ', t('taste_paused_text', { time: momentOf(since) })), setup.this_pc && button(t('taste_resume'), 'taste-pause', 'false')),
  state.tasteKind === 'rules' ? rulesView() : recordsView()].filter(Boolean);
}
function recordsView() {
  const { records } = taste.view;
  const found = matcher('taste');
  const marked = { weak: record => record.weak, strong: record => !record.weak, media: record => record.media.length,
    edited: record => record.reading || record.domains_by === 'user', aside: record => setAside[record.state] }[state.tasteMark];
  const shown = records.filter(record => (!state.area || (state.area === 'none' ? !record.domains.length : record.domains.includes(state.area)))
    && (!state.tasteProject || record.project === state.tasteProject) && (!state.source || record.source === state.source)
    && (!state.verdict || (record.status || 'none') === state.verdict) && (!marked || marked(record))
    && (!found || found(record.subject, record.question || '', ...record.words, ...record.notes, record.reading, record.asset || '', record.id,
      ...record.options.map(option => option.label), ...Object.values(record.option_notes || {}))));
  tally(t('records_shown', { shown: shown.length, total: records.length }));
  if (!shown.length) return empty(records.length ? t('no_matching_records') : t('no_taste_yet'), records.length ? button(t('clear_filters'), 'clear') : null);
  const days = new Map();
  for (const record of shown) days.set(dayOf(record.at), [...days.get(dayOf(record.at)) || [], record]);
  return el('div', { class: 'scroll taste-list', 'data-scroll': 'taste' }, [...days].map(([day, items]) => el('section', {},
    el('h2', { class: 'taste-day' }, dayName(new Date(`${day}T00:00`)), span('caption', t('entries', { count: items.length }))), items.map(recordRow))));
}
function recordRow(record) {
  const { words, notes } = record, chosen = pickedOptions(record);
  const picture = record.media.find(item => item.kind === 'image' && item.file);
  const sounds = record.media.filter(item => item.kind === 'sound').length;
  return button([picture ? el('img', { src: mediaUrl(picture, 320), alt: '', loading: 'lazy', decoding: 'async' }) : null,
    span('taste-text', words.length ? el('q', {}, plain(words.join(' / '))) : null,
      chosen.length ? span(words.length ? 'taste-pick caption' : 'taste-pick', el('small', {}, t('picked')), plain(chosen.map(option => option.label).join(' / '))) : null,
      record.reading ? span('taste-pick', el('small', {}, t('corrected_meaning')), plain(record.reading))
        : !words.length && notes.length ? span('taste-pick caption', el('small', {}, t('ai_note')), plain(notes.join(' / '))) : null,
      span('caption', [record.subject, record.project, sourceName(record)].join(' · '))),
    span('taste-marks', setAside[record.state] ? stamp(setAside[record.state]) : null, record.weak ? chip(t('weak_signal'), 'warn') : null,
      record.status ? stamp(judgements[record.status]) : null, sounds ? chip(t('sounds_short', { count: sounds })) : null, record.domains.map(name => chip(name)))],
  'taste', record.id, 'taste-row', { 'data-aside': setAside[record.state] ? '' : null });
}
function rulesView() {
  const found = matcher('taste');
  const { rules } = taste.view;
  const shown = rules.filter(rule => (!state.ruleState || rule.state === state.ruleState) && (!found || found(rule.text, rule.area)));
  const total = id => rules.filter(rule => rule.state === id).length;
  tally(t('rules_tally', { confirmed: total('confirmed'), draft: total('draft') }));
  if (!shown.length) return empty(rules.length ? t('no_matching_rules') : t('no_rules_yet'), rules.length ? button(t('clear_filters'), 'clear') : null);
  const areas = new Map();
  for (const rule of shown) areas.set(rule.area, [...areas.get(rule.area) || [], rule]);
  return el('div', { class: 'scroll', 'data-scroll': 'rules' }, setup.this_pc ? null : div('card-note', readOnly()), el('table', { class: 'data rules' },
    el('thead', {}, el('tr', {}, [t('rule'), t('status'), setup.this_pc && t('decide')].filter(Boolean).map((name, index) => el('th', { scope: 'col', class: ['', 'state', 'decide'][index] }, name)))),
    [...areas].map(([area, items]) => el('tbody', {}, el('tr', { class: 'group' }, el('th', { colspan: setup.this_pc ? 3 : 2, scope: 'rowgroup' }, area || t('no_area'), el('small', {}, count(items.length)))),
      items.map(rule => el('tr', {},
        el('td', {}, p(rule.text), rule.evidence.length ? button(t('see_evidence', { count: rule.evidence.length }), 'rule', rule.key, 'link caption') : null),
        el('td', { class: 'state' }, rule.state ? stamp(ruleStates[rule.state]) : quiet(t('for_reference'))),
        !setup.this_pc ? null : el('td', { class: 'decide' }, rule.state === 'draft' ? span('actions', button(t('confirm_rule'), 'rule-confirmed', rule.key, 'primary'), button(t('rule_rejected'), 'rule-rejected', rule.key))
          : rule.state ? button(t('back_to_draft'), 'rule-draft', rule.key, 'link') : null)))))));
}
function tasteFacts() {
  if (!taste.view) return [t('taste'), t('taste_log'), [section(null, quiet(t('taste_about_later')))]];
  const { records, rules } = taste.view;
  const total = test => t('entries', { count: records.filter(test).length });
  if (state.tasteKind === 'rules') return [t('taste'), t('rules_about'), [
    section(null, p(t('rules_about_text'))),
    section(t('if_confirmed'), p(t('if_confirmed_text'), 'muted')), section(t('if_rejected'), p(t('if_rejected_text'), 'muted')),
    section(t('phase_draft'), p(t('draft_text'), 'muted'))]];
  return [t('taste'), t('taste_about'), [
    section(t('so_far'), facts([[t('records'), t('entries', { count: records.length })], [t('weak_signal'), total(record => record.weak)], [t('corrected_records'), total(record => record.reading || record.domains_by === 'user')],
      [t('set_aside_or_wrong'), total(record => setAside[record.state])], [t('confirmed_rules'), t('items', { count: rules.filter(rule => rule.state === 'confirmed').length })], [t('phase_draft'), t('items', { count: rules.filter(rule => rule.state === 'draft').length })]])),
    section(t('quoted_sentences'), p(t('quoted_sentences_text'), 'muted')),
    section(t('weak_signal'), p(t('weak_signal_text'), 'muted')),
    section(t('pausing'), p(t('pausing_text'), 'muted'))]];
}
const tasteFigure = item => !item.file ? quiet(t('media_missing', { name: item.path.split(/[\\/]/).at(-1) }))
  : item.kind === 'sound' ? el('audio', { controls: '', preload: 'none', src: mediaUrl(item) })
    : button(el('img', { src: mediaUrl(item, 1440), loading: 'lazy', alt: item.path.split(/[\\/]/).at(-1) }), 'picture', mediaUrl(item), 'taste-figure', { title: t('see_larger') });
function tasteDetail(id) {
  const record = taste.view?.records?.find(item => item.id === id);
  if (!record) return null;
  const { words, notes } = record;
  const shared = record.media.filter(item => !item.option);
  const forOption = key => [record.option_notes?.[key] && el('q', {}, record.option_notes[key]), ...record.media.filter(item => item.option === key).map(tasteFigure)];
  const unlisted = record.picked.filter(key => !record.options.some(option => option.key === key));
  const used = taste.view.rules.filter(rule => rule.evidence.includes(id));
  return [t('taste_at', { time: momentOf(record.at) }), record.subject, [
    setAside[record.state] ? section(null, div('actions', stamp(setAside[record.state])), quiet(t('aside_text')),
      setup.this_pc ? div('actions', button(t('bring_back'), 'taste-active', id)) : null) : null,
    section(t('my_words'), words.length ? words.map(text => el('q', { class: 'taste-words' }, text)) : quiet(record.picked.length ? t('only_picked') : t('no_words'))),
    shared.length ? section(t('seen_together'), shared.map(tasteFigure)) : null,
    record.question || record.options.length || unlisted.length ? section(t('question_and_options'), record.question ? p(record.question) : null,
      record.options.map(option => el('div', { class: 'taste-option', 'data-picked': record.picked.includes(option.key) ? '' : null },
        div('actions', record.picked.includes(option.key) ? chip(t('option_picked'), 'good') : null, record.recommended.includes(option.key) ? chip(t('option_recommended'), 'info') : null), p(option.label), forOption(option.key))),
      unlisted.length ? p(t('picked_list', { names: unlisted.join(', ') })) : null, forOption('other').some(Boolean) ? div('taste-option', forOption('other')) : null) : null,
    record.weak ? section(t('weak_signal'), p(t(record.used_precheck ? 'weak_untouched' : 'weak_no_reason'), 'muted')) : null,
    section(t('ai_understood'), notes.map(text => p(text)), facts([[t('verdict'), stamp(judgements[record.status || 'none'])], [record.domains_by === 'user' ? t('area_by_me') : t('area'), record.domains.length ? div('actions', record.domains.map(name => chip(name))) : t('none')],
      record.reading && [t('my_correction'), record.reading, true]]),
    !setup.this_pc ? section(null, readOnly()) : el('details', {}, el('summary', {}, t('correct_it')), el('form', { class: 'taste-fix', 'data-id': id },
      el('fieldset', {}, el('legend', {}, t('area')), taste.view.domains.map(name => el('label', { class: 'toggle' }, el('input', { type: 'checkbox', name: 'domains', value: name, checked: record.domains.includes(name) ? '' : null }), name))),
      el('label', { for: 'taste-reading' }, t('what_i_meant')), el('textarea', { id: 'taste-reading', name: 'reading', rows: 3, maxlength: 1000, placeholder: t('example_meaning') }, record.reading),
      quiet(t('correct_help')), div('actions', el('button', { class: 'primary' }, t('save_correction')))))),
    record.measures ? section(t('measured_then'), facts(Object.entries(record.measures))) : null,
    used.length ? section(t('rules_from_this'), used.map(rule => div('stack', p(rule.text), rule.state && div('actions', stamp(ruleStates[rule.state]))))) : null,
    setAside[record.state] || !setup.this_pc ? null : section(t('manage_record'), div('actions', button(t('set_aside'), 'taste-withdrawn', id), button(t('mark_wrong'), 'taste-wrong', id)),
      quiet(t('manage_help'))),
    section(t('source'), facts([[t('where'), sourceName(record)], [t('project'), record.project], record.asset && [t('asset'), record.asset, true], [t('original_place'), span('mono caption', record.evidence), true]]),
      div('actions', button(t('copy_original_place'), 'copy', record.evidence)))]];
}
function ruleDetail(key) {
  const rule = taste.view?.rules?.find(item => item.key === key);
  const evidence = rule?.evidence.map(id => taste.view.records.find(record => record.id === id)).filter(Boolean);
  return rule && [t('taste_rule'), rule.area || t('no_area'), [section(null, p(rule.text), rule.state ? div('actions', stamp(ruleStates[rule.state])) : null),
    section([t('rule_evidence'), span('', count(evidence.length))], evidence.length ? div('taste-list', evidence.map(recordRow)) : quiet(t('no_evidence')))]];
}

/* Source graph */
function rank(text, value, max, action, target, side, className = '') {
  return button([span('mono clip', text), span('side', side), span('meter', el('i', { style: { width: `${value * 100 / max}%` } }))], action, target, `rank ${className}`, { title: text });
}
function hubFacts() {
  const code = data.code_arch;
  const found = matcher('code');
  if (found) {
    const files = code.modules.flatMap(module => module.files).filter(file => found(file.name));
    return [t('search_results'), t('files_found', { count: files.length }), [section(null, fileRows(files.slice(0, 200)),
      files.length > 200 ? quiet(t('first_200')) : null)]];
  }
  const hubs = state.tests ? code.hubs : code.hubs_without_tests;
  return [t('code'), t('most_read_headers'), [section(null,
    quiet(t(code.fan_in_source === 'compiler' ? 'fan_in_measured' : 'fan_in_guessed', { count: code.translation_units })),
    div('stack', hubs.map(hub => rank(hub.name, hub.count, hubs[0].count, 'doc', hub.path, count(hub.count)))), hubs.length ? null : quiet(t('no_headers')))]];
}
const fileRows = files => div('files', files.map(file => button([span('mono clip', file.name), span('side', t('lines', { count: file.loc }))], 'doc', file.path, 'row', { title: file.path })));
function codeView() {
  if (!data.code_arch.modules.length) return empty(t('no_code_in', { folders: data.code_arch.folders }));
  return [el('div', { id: 'graph', class: 'stage' }),
    div('stage-foot', span('', el('i'), t('selected_reads')), span('', el('i', { class: 'in' }), t('reads_selected')), el('span', { id: 'edge-state' }),
      el('div', { class: 'zoom', role: 'group', 'aria-label': t('map_zoom'), title: t('map_zoom_help') }, iconButton('zoomOut', t('zoom_out'), 'zoom', 'out'), iconButton('zoomIn', t('zoom_in'), 'zoom', 'in'), iconButton('fit', t('zoom_fit'), 'zoom', 'fit')))];
}
const visibleModules = () => data.code_arch.modules.filter(module => state.tests || !isTests(module.id));
// Readers go left and widely read modules go right, so most arrows point the same way.
function graphColumns(modules, edges, fit, height) {
  const chunk = (items, size) => Array.from({ length: Math.ceil(items.length / size) }, (_, index) => items.slice(index * size, (index + 1) * size));
  if (state.around) {
    const weight = side => id => sum(edges.filter(edge => edge[side] === id).map(edge => edge.count));
    const reads = weight('target'), readers = weight('source');
    const targets = new Set(edges.filter(edge => edge.source === graph.module).map(edge => edge.target));
    const others = modules.filter(module => module.id !== graph.module);
    const left = others.filter(module => !targets.has(module.id)).sort((a, b) => readers(b.id) - readers(a.id));
    const right = others.filter(module => targets.has(module.id)).sort((a, b) => reads(b.id) - reads(a.id));
    const rows = Math.max(6, Math.floor((height - 60) / 50));
    return [...chunk(left, rows).reverse(), modules.filter(module => module.id === graph.module), ...chunk(right, rows)];
  }
  const flow = new Map(modules.map(module => [module.id, [0, 0]]));
  for (const edge of edges) { flow.get(edge.source)[0] += edge.count; flow.get(edge.target)[1] += edge.count; }
  const lean = ({ id }) => { const [out, into] = flow.get(id); return out + into ? (out - into) / (out + into) : 0; };
  const columns = Math.max(1, Math.min(fit, Math.ceil(Math.sqrt(modules.length * 1.5))));
  const ordered = [...modules].sort((a, b) => lean(b) - lean(a));
  const layers = Array.from({ length: columns }, (_, index) => ordered.slice(Math.round(index * ordered.length / columns), Math.round((index + 1) * ordered.length / columns)));
  for (let sweep = 0; sweep < 4; sweep++) {
    const place = new Map(layers.flatMap(layer => layer.map((module, index) => [module.id, (index + .5) / layer.length])));
    for (const layer of layers) {
      const own = new Set(layer.map(module => module.id));
      const pull = new Map(layer.map(({ id }) => {
        let total = place.get(id), weight = 1;
        for (const edge of edges) {
          const other = edge.source === id ? edge.target : edge.target === id ? edge.source : null;
          if (other && !own.has(other)) { total += place.get(other) * edge.count; weight += edge.count; }
        }
        return [id, total / weight];
      }));
      layer.sort((a, b) => pull.get(a.id) - pull.get(b.id));
    }
  }
  return layers;
}
function drawGraph() {
  const host = $('graph');
  if (!host) return;
  const { clientWidth: width, clientHeight: height } = host;
  if (!width || !height) return;
  let modules = visibleModules();
  if (!modules.some(module => module.id === graph.module)) { graph.module = ''; state.around = false; }
  const known = new Set(modules.map(module => module.id));
  let edges = data.code_arch.edges.filter(edge => known.has(edge.source) && known.has(edge.target));
  if (state.around) {
    edges = edges.filter(edge => edge.source === graph.module || edge.target === graph.module);
    const near = new Set([graph.module, ...edges.flatMap(edge => [edge.source, edge.target])]);
    modules = modules.filter(module => near.has(module.id));
  }
  const nodeWidth = width < 640 ? 114 : 142, nodeHeight = 38, gap = 24;
  const longest = Math.floor((nodeWidth - 16) / 7.2);
  const columns = graphColumns(modules, edges, Math.floor((width - 10) / (nodeWidth + gap)), height);
  const rows = Math.max(...columns.map(column => column.length));
  const pitchX = columns.length > 1 ? Math.min(210, Math.max(nodeWidth + gap, (width - nodeWidth - 36) / (columns.length - 1))) : 0;
  const pitchY = rows > 1 ? Math.min(112, Math.max(nodeHeight + 9, (height - nodeHeight - 76) / (rows - 1))) : 0;
  const places = new Map(columns.flatMap((column, x) => column.map((module, y) => [module.id,
    { module, column: x, x: (x - (columns.length - 1) / 2) * pitchX, y: (y - (column.length - 1) / 2) * pitchY }])));
  const scale = Math.max(.7, Math.min(1.4, (width - 20) / ((columns.length - 1) * pitchX + nodeWidth), (height - 60) / ((rows - 1) * pitchY + nodeHeight)));
  graph.home = { x: width / 2, y: height / 2 + 6, scale };
  graph.view ||= { ...graph.home };

  const everyEdge = state.allEdges || state.around || edges.length <= 40;
  const strongest = new Set(everyEdge ? edges : [...places.keys()].flatMap(id => edges.filter(edge => edge.source === id).sort((a, b) => b.count - a.count).slice(0, 2)));
  const most = Math.max(1, ...edges.map(edge => edge.count));
  const lines = edges.map(edge => {
    const from = places.get(edge.source), to = places.get(edge.target);
    // Arrows inside one column curve through the gap beside it, never past the edge of the map.
    const same = to.column === from.column;
    const side = to.column < from.column || same && from.column === columns.length - 1 && columns.length > 1 ? -1 : 1;
    const x1 = from.x + side * nodeWidth / 2, x2 = to.x + (same ? side : -side) * nodeWidth / 2;
    const bend = same ? 34 : Math.max(24, Math.abs(x2 - x1) * .45);
    const line = svg('path', { class: `edge-line${strongest.has(edge) ? '' : ' minor'}`, 'stroke-width': (1 + 3.5 * Math.sqrt(edge.count / most)).toFixed(1),
      d: `M${x1} ${from.y}C${x1 + side * bend} ${from.y} ${x2 + (same ? side : -side) * bend} ${to.y} ${x2} ${to.y}` });
    return { edge, line };
  });
  const between = (source, target) => edges.find(edge => edge.source === source && edge.target === target)?.count;
  const nodes = [...places.values()].map(({ module, x, y }) => {
    const name = moduleName(module.id);
    const reads = between(graph.module, module.id), read = between(module.id, graph.module);
    const stat = state.around && module.id !== graph.module ? [reads && t('is_read', { count: reads }), read && t('reads', { count: read })].filter(Boolean).join(' · ')
      : t('module_size', { files: module.headers + module.cpp, lines: module.loc });
    return svg('g', { class: 'node', transform: `translate(${x} ${y})`, tabindex: 0, role: 'button', 'aria-label': `${name}, ${stat}`, 'data-action': 'module', 'data-value': module.id },
      svg('title', {}, name), svg('rect', { x: -nodeWidth / 2, y: -nodeHeight / 2, width: nodeWidth, height: nodeHeight, rx: 8 }),
      svg('text', { y: -2, class: 'name' }, name.length > longest ? `${name.slice(0, longest - 1)}…` : name), svg('text', { y: 13, class: 'stat' }, stat));
  });
  const chart = svg('svg', { role: 'group', 'aria-label': t('module_map') }, svg('g', { id: 'graph-group' }, svg('g', { 'aria-hidden': 'true' }, ...lines.map(item => item.line)), ...nodes));
  graph.light = id => {
    id = places.has(id) ? id : '';
    chart.classList.toggle('lit', !!id);
    const near = { in: new Set(), out: new Set() };
    for (const { edge, line } of lines) {
      line.classList.toggle('out', edge.source === id);
      line.classList.toggle('in', edge.target === id);
      if (edge.source === id) near.out.add(edge.target);
      if (edge.target === id) near.in.add(edge.source);
    }
    for (const node of nodes) {
      const name = node.dataset.value;
      node.classList.toggle('on', name === id);
      node.classList.toggle('out', near.out.has(name));
      node.classList.toggle('in', near.in.has(name));
    }
  };
  graph.search = () => {
    const found = matcher('code');
    let hits = 0;
    for (const node of nodes) {
      const { module } = places.get(node.dataset.value);
      const match = !found || found(moduleName(module.id)) || module.files.some(file => found(file.name));
      node.classList.toggle('cut', !match);
      hits += match;
    }
    tally(found ? t('modules_shown', { shown: hits, total: nodes.length }) : t('modules_count', { count: nodes.length }));
  };
  for (const node of nodes) {
    node.addEventListener('pointerenter', () => { if (!graph.drag) graph.light(node.dataset.value); });
    node.addEventListener('pointerleave', () => { if (!graph.drag) graph.light(graph.module); });
    node.addEventListener('focus', () => { if (node.matches(':focus-visible')) graph.light(node.dataset.value); });
    node.addEventListener('blur', () => graph.light(graph.module));
  }
  if (!host.dataset.held) {
    host.dataset.held = 'yes';
    // A finger may start on a module: a short press opens it, a longer way moves the map.
    gestures(host, { accepts: event => event.pointerType !== 'mouse' || !event.target.closest('.node,button'), zoom: zoomGraph,
      move: (dx, dy) => { graph.view.x += dx; graph.view.y += dy; graph.moved = true; moveGraph(); },
      tap: (x, y) => { const box = host.getBoundingClientRect(); graph.pressed = document.elementsFromPoint(box.left + x, box.top + y).find(node => node.closest('.node'))?.closest('.node'); },
      change: held => { graph.drag = held; host.classList.toggle('drag', held); } });
  }
  host.onwheel = event => {
    event.preventDefault();
    const box = host.getBoundingClientRect();
    zoomGraph(event.deltaY > 0 ? .9 : 1.1, event.clientX - box.left, event.clientY - box.top);
  };
  keep(host, () => host.replaceChildren(chart, ...state.around
    ? [span('axis from', t('axis_readers')), span('axis to', t('axis_targets'))] : [span('axis from', t('axis_read_much')), span('axis to', t('axis_much_read'))]));
  $('edge-state').textContent = state.around ? t('edges_numbers') : everyEdge ? t('edges_thickness') : t('edges_main_only');
  moveGraph();
  graph.search();
  graph.light(graph.module);
}
function moveGraph() {
  const { x, y, scale } = graph.view;
  $('graph-group')?.setAttribute('transform', `translate(${x} ${y}) scale(${scale})`);
}
function zoomGraph(factor, x = $('graph').clientWidth / 2, y = $('graph').clientHeight / 2) {
  const view = graph.view;
  const scale = Math.min(3, Math.max(.4, view.scale * factor));
  view.x = x - (x - view.x) * scale / view.scale;
  view.y = y - (y - view.y) * scale / view.scale;
  view.scale = scale;
  graph.moved = true;
  moveGraph();
}
function fitGraph() {
  graph.view = null;
  graph.moved = false;
  drawGraph();
}

/* Agent roles */
function agentsView() {
  const { nodes, root: leadId, pipeline } = data.agents;
  const found = matcher('agents');
  const groupOf = tool => grants.find(([, , pattern]) => pattern.test(tool))[0];
  const shown = nodes.filter(agent => (!found || found(agent.id, say(agent.summary), model(agent), agent.model, ...agent.tools || [], ...agent.mcp || []))
    && (!state.grant || (state.grant === 'mcp' ? agent.mcp?.length : agent.tools?.some(tool => groupOf(tool) === state.grant))));
  tally(t('roles_shown', { shown: shown.length, total: nodes.length }));
  const steps = el('div', { class: 'flow', role: 'group', 'aria-label': t('making_order') }, pipeline.map((stage, index) => button([el('i', {}, index + 1), el('b', {}, say(stage.title)),
    span('caption clip', stage.agent)], 'agent', stage.agent, null, { title: say(stage.summary) })));
  if (!shown.length) return [steps, empty(t('no_matching_roles'), button(t('clear_filters'), 'clear'))];
  const used = [...new Set(nodes.flatMap(agent => agent.tools || []))];
  const groups = grants.map(([id, label, , tone]) => ({ label: t(label), tone, tools: used.filter(tool => groupOf(tool) === id) })).filter(group => group.tools.length);
  const tools = groups.flatMap(group => group.tools.map((tool, index) => ({ tool, tone: group.tone, first: index === 0 })));
  const mark = (tool, has) => el('td', { class: `tool${tool.first ? ' edge' : ''}`, title: has ? tool.tool : null },
    has ? el('i', { class: 'grant', 'data-tone': tool.tone }) : el('i', { class: 'none' }), span('screen-reader', has ? t('yes') : t('no')));
  const list = values => values?.length ? values.map(value => chip(value)) : span('caption', values ? t('none') : t('session_settings'));
  return [steps, el('div', { class: 'scroll', 'data-scroll': 'agents' }, el('table', { class: 'data matrix' },
    el('thead', {}, el('tr', {}, el('th', { class: 'role', rowspan: 2, scope: 'col' }, t('role')), groups.map(group => el('th', { scope: 'colgroup', colspan: group.tools.length }, group.label)),
      ['MCP', t('can_delegate_to'), t('model')].map(text => el('th', { class: 'edge', rowspan: 2, scope: 'col' }, text))),
    el('tr', { class: 'names' }, tools.map(tool => el('th', { class: `tool${tool.first ? ' edge' : ''}`, scope: 'col' }, el('span', {}, tool.tool))))),
    el('tbody', {}, shown.map(agent => el('tr', { 'data-action': 'agent', 'data-value': agent.id },
      el('th', { class: 'role', scope: 'row' }, button(agent.id === leadId ? 'Lead' : agent.id, 'agent', agent.id, 'link'), el('span', { class: 'caption clip', title: say(agent.summary) }, say(agent.summary))),
      agent.tools?.length ? tools.map(tool => mark(tool, agent.tools.includes(tool.tool)))
        : tools.length ? el('td', { class: 'unknown edge', colspan: tools.length }, agent.tools ? t('tools_not_listed') : t('follows_session')) : null,
      el('td', { class: 'edge' }, list(agent.mcp)),
      el('td', { class: 'edge' }, agent.spawns.length > 2 ? t('items', { count: agent.spawns.length }) : list(agent.spawns)),
      el('td', { class: 'edge', title: agent.resolved_model || agent.model }, model(agent)))))))];
}
function flowFacts() {
  return [t('agents'), t('making_order'), [section(null, data.agents.pipeline.map((stage, index) => div('', button(`${index + 1}. ${say(stage.title)}`, 'agent', stage.agent, 'link'), p(say(stage.summary), 'muted'))))]];
}

/* Detail panel */
const previewActions = path => div('actions', setup.this_pc && button(t('open_in_tern'), 'tern', path, 'primary'), button(t('copy_path'), 'copy', path));
const linkedDocs = paths => paths.length ? div('files', paths.map(path => row('doc', path, documents.has(path) ? docTitle(documents.get(path)) : path, { key: documents.get(path)?.id, title: path })))
  : quiet(t('no_linked_documents'));
const pathRow = path => /\.(h|hh|hpp|hxx|c|cc|cpp|cxx|cs|gd|gdshader|md)$/.test(path) ? button(span('mono clip', path), 'doc', path, 'row', { title: path }) : div('row', el('span', { class: 'mono clip', title: path }, path));
const tasteDetails = { taste: tasteDetail, rule: ruleDetail };
const details = {
  ...tasteDetails,
  agent(id) {
    const agent = data.agents.nodes.find(node => node.id === id);
    if (!agent) return null;
    return [t('agent'), id === data.agents.root ? 'Lead' : id, [
      section(null, p(say(agent.summary)), agent.path ? previewActions(agent.path) : null, agent.path ? p(agent.path, 'mono caption') : null),
      section(t('permissions'), facts([
        [t('allowed_tools'), agent.tools === null ? t('follows_session') : agent.tools.length ? div('actions', agent.tools.map(tool => chip(tool, grants.find(([, , pattern]) => pattern.test(tool))[3]))) : t('not_in_role_file'), true],
        [t('mcp_connections'), agent.mcp === null ? t('follows_session') : agent.mcp.join(', ') || t('none')],
        [t('own_memory'), agent.memory === null ? t('follows_session') : agent.memory ? t('used') : t('not_used')]])),
      section(t('model'), facts([[t('model_used'), agent.resolved_model || t('model_unknown'), true], [t('setting_name'), agent.model], [t('source'), say(agent.model_source)]])),
      section(t('can_delegate_to'), agent.spawns.length ? div('actions', agent.spawns.map(target => button(target, 'agent', target))) : quiet(t('none'))),
      section(t('skills_loaded'), agent.skills.length ? div('actions', agent.skills.map(skill => chip(skill))) : quiet(t('not_in_role_file'))),
      agent.description ? section(t('listed_description'), p(agent.description, 'muted')) : null,
      section(t('role_instructions'), el('pre', {}, agent.prompt), agent.prompt_truncated ? quiet(t('instructions_cut')) : null)]];
  },
  milestone(id) {
    const item = data.design_plan.milestones.find(entry => entry.id === id);
    if (!item) return null;
    const checks = sumChecks(linkedPlans(item));
    return [t('release_goal'), id, [section(null, p(item.title)), section(t('done_when'), p(item.acceptance, 'muted')),
      section(t('linked_checklists'), bar(checks, 'bar large'), quiet(asSummary(checks) || t('no_checklist_records'))),
      item.details.map(detail => section(detail.label, p(detail.text, 'muted'))), section(t('linked_documents'), linkedDocs(item.links))].flat()];
  },
  schedule() {
    return [t('roadmap'), t('until_release'), data.design_plan.schedule.map(item => section(item.period, p(item.title), p(item.parallel, 'muted'), item.links.length ? linkedDocs(item.links) : null))];
  },
  status(key) {
    return [t('status_board'), t(statuses[key]), [section(null, div('files', data.design_plan.status[key].items.map((_, index) => entryRow(key, index))))]];
  },
  entry(value) {
    const [key, index] = value.split(':');
    const item = data.design_plan.status[key].items[index];
    return item && [t('status_board'), t(statuses[key]), [section(null, p(item.title), item.detail.map(text => p(text, 'muted'))), item.links.length ? section(t('linked_documents'), linkedDocs(item.links)) : null]];
  },
  module(id) {
    const module = data.code_arch.modules.find(item => item.id === id);
    if (!module) return null;
    const near = (side, other) => data.code_arch.edges.filter(edge => edge[side] === id && (state.tests || !isTests(edge[other]))).sort((a, b) => b.count - a.count);
    const reads = near('source', 'target'), readers = near('target', 'source');
    const ranks = (edges, other, className) => edges.length ? div('stack', edges.map(edge => rank(moduleName(edge[other]), edge.count, edges[0].count, 'module', edge[other], count(edge.count), className))) : quiet(t('none'));
    return [t('code_module'), moduleName(id), [
      section(null, facts([[t('line_count'), count(module.loc)], [t('files_label'), module.headers ? t('headers_and_sources', { headers: module.headers, sources: module.cpp }) : t('files', { count: module.cpp })]]),
        p(module.path, 'mono caption'), div('actions', button(t('copy_path'), 'copy', module.path))),
      section([t('module_reads'), span('', count(reads.length))], ranks(reads, 'target', '')),
      section([t('module_read_by'), span('', count(readers.length))], ranks(readers, 'source', 'in')),
      section([t('files_label'), span('', count(module.files.length))], fileRows([...module.files].sort((a, b) => b.loc - a.loc)))]];
  },
  unit(id) {
    const unit = data.live_units.units.find(item => item.id === id);
    if (!unit) return null;
    const { review } = unit;
    const paths = list => list.length ? div('files', list.map(pathRow)) : quiet(t('none'));
    return [unit.plan_id ? t('work_unit_of', { plan: unit.plan_id }) : t('work_unit'), unit.id, [
      section(null, say(unit.title) !== unit.id ? el('strong', {}, say(unit.title)) : null, div('actions', stamp(lanes[unit.lane]), stamp(verdicts[review.verdict])),
        p(say(unit.stage), 'muted'), p(unit.summary.map(say).join(' ')), unit.note ? quiet(t('note', { text: unit.note })) : null),
      unit.blocked_by.length ? section(t('do_first'), unit.blocked_by.map(text => p(text))) : null,
      unit.plan_path ? section(t('its_plan'), linkedDocs([unit.plan_path])) : null,
      section(t('review'), review.path ? facts([[t('round_label'), t(review.escalation ? 'round_escalated' : 'round', { round: review.round ?? 0 })], [t('record'), span('mono caption', review.path), true]]) : quiet(t('no_saved_review'))),
      section([t('last_check'), span('', count(unit.checks.length))], unit.checks.length ? div('files', unit.checks.map(check => {
        const known = checkResults[check.result];
        return div('row', known ? stamp(known) : chip(check.result), el('span', { class: 'mono clip', title: [check.path, check.reason].filter(Boolean).join('\n') }, check.path));
      })) : quiet(t('no_saved_check'))),
      section([t('owned_files'), span('', count(unit.owned.length))], paths(unit.owned)), section([t('claimed_paths'), span('', count(unit.claims.length))], paths(unit.claims))]];
  },
  doc(path) {
    const doc = documents.get(path);
    const text = section(null, quiet(t('reading_file')));
    loadDoc(path, text, ++detailRequest);
    return [doc ? t(doc.checks ? 'plan_with_status' : 'design_with_status', { status: t(phases[doc.category][0]) }) : t('file'), doc?.title || path.split('/').at(-1), [
      section(null, previewActions(path), p(path, 'mono caption')),
      doc && (doc.status || doc.checks) ? section(t('status'), doc.status ? p(doc.status) : null, doc.checks ? bar(doc.checks, 'bar large') : null, doc.checks ? quiet(asSummary(doc.checks) || t('no_checklist_records')) : null) : null,
      doc?.links.length ? section(null, el('details', {}, el('summary', {}, t('linked_documents_count', { count: doc.links.length })), linkedDocs(doc.links))) : null, text]];
  },
};
async function loadDoc(path, host, token) {
  let content;
  try {
    const result = await projectApi('/api/doc', { path });
    // The panel header already shows the document's title.
    content = result.format === 'markdown' ? markdown(path, result.text.replace(/^\s*# .*\r?\n/, '')) : section(null, el('pre', {}, result.text));
  } catch (error) {
    content = empty(error.message);
  }
  if (token !== detailRequest) return;
  host.replaceWith(content);
  if (readAt) $('detail-body').scrollTop = readAt;
  readAt = 0;
}
function renderDetail(read = 0) {
  if (!data) return;
  readAt = read;
  let shown = detail && details[detail.kind]?.(detail.value);
  if (detail && !shown && !(detail.kind in tasteDetails && !taste.view)) {
    // It is gone from the project.
    detail = null;
    if (narrow.matches) setInspector(false);
    note();
  }
  if (detail?.kind !== 'doc') detailRequest++;
  const [kind, title, body] = shown || views[state.tab].aside();
  $('detail-kind').textContent = kind;
  $('detail-title').textContent = title;
  $('detail-back').disabled = !detail && !narrow.matches;
  const pane = $('detail-body');
  const place = read || (pane.dataset.shown === `${kind}/${title}` ? pane.scrollTop : 0);
  pane.dataset.shown = `${kind}/${title}`;
  pane.replaceChildren(...body.filter(Boolean));
  pane.scrollTop = place;
  markSelection();
}
function markSelection() {
  for (const node of panel.querySelectorAll('[data-action][data-value]')) {
    if (chosen && node.dataset.action === chosen.kind && node.dataset.value === chosen.value) node.setAttribute('aria-current', 'true');
    else node.removeAttribute('aria-current');
  }
}
function openDetail(kind, value, source) {
  const inside = inspector.contains(source), again = detail?.kind === kind && detail.value === value;
  if (!details[kind](value)) return showNotice(t('item_missing'), true);
  if (!again || narrow.matches && !state.open) {
    leave();
    if (!inside) chosen = { kind, value };
    detail = { kind, value };
    steps++;
    setInspector(true);
    note(true);
  } else setInspector(true);
  if (kind === 'module' && state.tab === 'code') lightModule(value);
  renderDetail();
  // The followed link is gone with the old content, so move focus to the new content.
  if (inside) $('detail-body').focus({ preventScroll: true });
}
// What the view itself says beside its list. A phone has no room for it, so it opens like a detail.
function openAside() {
  if (views[state.tab].tool || state.open) return;
  leave();
  steps++;
  setInspector(true);
  note(true);
  renderDetail();
}
function closeDetail() {
  if (steps) history.go(-steps);
  else setInspector(false);
}
function lightModule(value) {
  if (graph.module === value) return;
  const turned = !graph.module !== !value;
  graph.module = value;
  if (state.around) {
    state.around = !!value;
    fitGraph();
  } else graph.light(value);
  if (turned) renderToolbar(), graph.search();
}
function setInspector(open) {
  state.open = open;
  workspace.dataset.right = open ? 'open' : 'closed';
  $('inspector-toggle').setAttribute('aria-expanded', open);
  if (!open) setWide(false);
}
function setWide(wide) {
  workspace.toggleAttribute('data-wide', wide);
  $('detail-wide').setAttribute('aria-pressed', wide);
}
function setWidth(value) {
  const width = Math.round(Math.min(Math.max(value, 300), workspace.clientWidth * .52));
  root.style.setProperty('--right', `${width}px`);
  $('resizer').setAttribute('aria-valuenow', width);
  memory.set('width', width);
}

/* Markdown preview */
const inlineTokens = /(`[^`]+`|\*\*[^*]+\*\*|\[[^\]]+\]\([^)]+\))/g;
// A reference may be written from the repository root or from the document that holds it.
function previewLink(target, source) {
  const path = target.replace(/\\/g, '/').split('#')[0];
  if (documents.has(path)) return path;
  try {
    const url = new URL(path, `http://local/${source}`);
    const resolved = url.hostname === 'local' ? decodeURIComponent(url.pathname.slice(1)) : '';
    return documents.has(resolved) ? resolved : null;
  } catch { return null; }
}
function inline(value, source) {
  return value.split(inlineTokens).filter(Boolean).map(token => {
    if (token.startsWith('`') && token.endsWith('`') && token.length > 2) {
      const code = token.slice(1, -1);
      const path = previewLink(code, source);
      return el('code', {}, path ? link(code, 'doc', path) : code);
    }
    if (token.startsWith('**') && token.endsWith('**') && token.length > 4) return el('strong', {}, token.slice(2, -2));
    const match = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(token);
    if (match) {
      const path = previewLink(match[2], source);
      if (path) return link(match[1], 'doc', path);
      if (/^https?:\/\//i.test(match[2])) return el('a', { href: match[2], target: '_blank', rel: 'noopener noreferrer' }, match[1]);
      return match[1];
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
      const names = splitCells(line);
      const header = el('thead', {}, el('tr', {}, names.map(value => el('th', {}, inline(value, source)))));
      const rows = [];
      while (i < lines.length && lines[i].startsWith('|')) rows.push(el('tr', {}, splitCells(lines[i++]).map((value, index) => el('td', { 'data-label': names[index]?.replace(/[*`]/g, '') || null }, inline(value, source)))));
      result.append(div(names.length > 2 ? 'doc-table stacks' : 'doc-table', el('table', {}, header, el('tbody', {}, rows))));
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

/* Events */
function update() {
  setWide(false);
  renderToolbar();
  render();
  if (!detail) renderDetail();
}
// The list changed to another kind. On a wide screen its open detail goes with it.
function dropDetail() {
  detail = chosen = null;
  note();
}
const actions = {
  refresh: () => refresh(true),
  tab: value => { selectTab(value, { step: true, focus: !touch.matches }); $('more').hidePopover(); },
  aside: () => { openAside(); $('more').hidePopover(); },
  filters: () => { state.filters = !state.filters; renderToolbar(); },
  picture: address => {
    const picture = $('picture').querySelector('img');
    picture.src = `${address}&width=1440`;
    picture.dataset.full = address;
    $('picture').showPopover();
    zoom.reset();
  },
  need: value => { Object.assign(state, { docKind: 'plans', category: '', need: value, sort: value === 'fail' ? 'fail' : 'id' }); state.query.docs = ''; selectTab('docs', { step: true, focus: !touch.matches }); },
  'doc-kind': value => { Object.assign(state, { docKind: value, category: '', need: '', sort: 'id' }); dropDetail(); update(); },
  layout: value => { state.board = value === 'board'; update(); },
  fold: value => { if (!state.folded.delete(value)) state.folded.add(value); render(); },
  clear: () => { Object.assign(state, { category: '', need: '', grant: '', area: '', tasteProject: '', source: '', verdict: '', tasteMark: '', ruleState: '' }); state.query[state.tab] = ''; update(); $('search').focus(); },
  around: value => { state.around = value === 'near'; graph.view = null; graph.moved = false; update(); },
  edges: value => { state.allEdges = value === 'all'; update(); },
  zoom: value => value === 'fit' ? fitGraph() : zoomGraph(value === 'in' ? 1.2 : 1 / 1.2),
  copy: async path => {
    try { await navigator.clipboard.writeText(path); }
    catch { throw new Problem({ id: 'copy_failed' }); }
    showNotice(t('copied'));
  },
  'taste-kind': value => { state.tasteKind = value; state.query.taste = ''; dropDetail(); update(); },
  'taste-reload': () => loadTaste(),
  'taste-pause': value => loadTaste({ paused: value === 'true' }),
  ...Object.fromEntries(['active', 'withdrawn', 'wrong'].map(to => [`taste-${to}`, id => loadTaste({ record: id, state: to })])),
  ...Object.fromEntries(Object.keys(ruleStates).map(to => [`rule-${to}`, key => loadTaste({ rule: key, state: to })])),
  probe: id => syncTool(id),
  'start-hub': async id => {
    const tool = tools.get(id);
    tool.starting = true;
    drawTool(id);
    try { tool.status = await projectApi('/api/asset-hub/start', {}, { method: 'POST' }); }
    finally { tool.starting = false; drawTool(id); }
  },
  install: async () => {
    const prompt = installPrompt;
    installPrompt = null;
    await prompt.prompt();
    drawAppSettings();
  },
  'phone-setup': () => { $('phone-setup').showPopover(); return showPhone(); },
  'phone-check': () => showPhone(),
  'phone-on': () => showPhone(true),
  'phone-off': () => showPhone(false),
  project: key => { if (key === current?.key) $('project-menu').hidePopover(); else openProject(key); },
  forget: async key => {
    setup = await api('/api/projects/remove', post({ key }));
    if (key === current.key) openProject('');
    else drawProjects();
  },
  tern: async path => {
    await projectApi('/api/open-file', {}, post({ path }));
    showNotice(t('opened_in_tern'));
  },
};
document.addEventListener('click', async event => {
  const control = event.target.closest('[data-action]');
  if (!control) return;
  const { action, value } = control.dataset;
  try {
    if (details[action]) { openDetail(action, value, control); $('more').hidePopover(); }
    else await actions[action](value);
  } catch (error) { showNotice(error.message, true); }
});
document.addEventListener('submit', async event => {
  if (event.target.matches('.taste-fix')) {
    event.preventDefault();
    const form = new FormData(event.target);
    const { id } = event.target.dataset;
    const domains = form.getAll('domains'), before = taste.view.records.find(record => record.id === id).domains;
    return loadTaste({ record: id, reading: form.get('reading'), domains: domains.length === before.length && domains.every(name => before.includes(name)) ? null : domains });
  }
  if (!event.target.matches('.project-add')) return;
  event.preventDefault();
  try {
    openProject((await api('/api/projects/add', post({ path: event.target.querySelector('input').value }))).key);
  } catch (error) { showNotice(error.message, true); }
});
document.addEventListener('keydown', event => {
  const typing = event.target.closest('input,select,textarea');
  if (event.key === '/' && !typing && !event.ctrlKey && !event.metaKey && !event.altKey) {
    event.preventDefault();
    $('search')?.focus();
  } else if (event.key === 'Escape' && !event.target.closest('[popover]')) {
    if (typing?.value && typing.id === 'search') return;
    if (detail || narrow.matches && state.open) closeDetail();
  } else if (event.target.matches('.node') && (event.key === 'Enter' || event.key === ' ')) {
    event.preventDefault();
    openDetail('module', event.target.dataset.value, event.target);
  }
});
$('tabs').addEventListener('click', event => {
  const tab = event.target.closest('[data-tab]');
  if (tab) selectTab(tab.dataset.tab, { step: true });
});
$('tabs').addEventListener('keydown', event => {
  const tabs = navigation().map(tab => tab.dataset.tab);
  const step = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1 }[event.key];
  const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : step && (tabs.indexOf(state.tab) + step + tabs.length) % tabs.length;
  if (next === undefined) return;
  event.preventDefault();
  selectTab(tabs[next], { step: true, focus: true });
});
$('toolbar').addEventListener('input', event => {
  if (event.target.id !== 'search') return;
  state.query[state.tab] = event.target.value;
  if (!data) return;
  setWide(false);
  if (state.tab === 'code') graph.search();
  else render();
  if (state.tab === 'code' && !detail) renderDetail();
});
$('toolbar').addEventListener('change', event => {
  if (event.target.id === 'taste-recording') return void loadTaste({ paused: !event.target.checked });
  const { state: key } = event.target.dataset;
  if (!key) return;
  state[key] = event.target.type === 'checkbox' ? event.target.checked : event.target.value;
  if (key === 'tests') { graph.view = null; graph.moved = false; }
  update();
});
$('refresh').onclick = () => refresh(true);
$('auto').onchange = event => { state.auto = event.target.checked; memory.set('auto', state.auto ? 'on' : 'off'); };
$('language').onchange = async event => {
  const { value } = event.target;
  try {
    if (!await setLanguage(value)) return;
  } catch {
    showLanguageChoice();
    return showNotice(t('language_not_loaded'), true);
  }
  memory.set('language', value);
  relabel();
};
addEventListener('languagechange', async () => {
  if (!memory.get('language') && await setLanguage('')) relabel();
});
$('theme').onchange = event => { setTheme(event.target.value); memory.set('theme', event.target.value); };
$('inspector-toggle').onclick = () => {
  if (!narrow.matches) {
    setInspector(!state.open);
    return memory.set('inspector', state.open ? 'open' : 'closed');
  }
  if (state.open) closeDetail();
  else openAside();
};
$('detail-back').onclick = () => { if (steps) history.back(); else closeDetail(); };
$('detail-close').onclick = closeDetail;
$('detail-wide').onclick = () => setWide(!workspace.hasAttribute('data-wide'));
$('resizer').onpointerdown = event => event.target.setPointerCapture(event.pointerId);
$('resizer').onpointermove = event => { if (event.target.hasPointerCapture(event.pointerId)) setWidth(innerWidth - event.clientX); };
$('resizer').onkeydown = event => {
  const step = { ArrowLeft: 24, ArrowRight: -24 }[event.key];
  if (step) { event.preventDefault(); setWidth(inspector.clientWidth + step); }
};
narrow.addEventListener('change', () => { setInspector(!narrow.matches || !!detail); note(); });
phone.addEventListener('change', () => { if (data) render(); });
let resizeFrame;
new ResizeObserver(() => {
  cancelAnimationFrame(resizeFrame);
  resizeFrame = requestAnimationFrame(() => {
    if (state.tab !== 'code' || !data) return;
    if (!graph.moved) graph.view = null;
    drawGraph();
  });
}).observe(panel);
setInterval(() => {
  if (document.hidden || !data) return;
  if (tools.has(state.tab) && !tools.get(state.tab).status?.running?.embeddable) return void syncTool(state.tab);
  if (!state.auto) return;
  if (state.tab === 'units' || state.tab === 'overview' && Date.now() - Date.parse(data.generated_at) > 30000) refresh();
}, 5000);

function setTheme(value) {
  if (value) root.dataset.theme = value;
  else delete root.dataset.theme;
  $('theme').value = value;
  syncSnow();
  paintEdges();
}
// The phone's own bars take the color of the page's top bar.
function paintEdges() {
  for (const meta of document.querySelectorAll('meta[name=theme-color]')) meta.content = getComputedStyle(document.querySelector('.chrome')).backgroundColor;
}
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', paintEdges);
// The Christmas theme's falling snow. Its flakes are fixed, so they are made once and only put in or taken out.
function syncSnow() {
  const falling = root.dataset.theme === 'christmas' && $('snow').checked;
  if (falling !== snow.isConnected) falling ? document.body.append(snow) : snow.remove();
}
const snow = el('div', { class: 'snow', 'aria-hidden': 'true' }, Array.from({ length: 22 }, (_, index) => {
  const flake = el('i'), seconds = 16 + (index * 7) % 15;
  for (const [name, value] of Object.entries({ '--x': `${(index * 37 + 3) % 100}%`, '--size': `${2 + index % 3}px`,
    '--time': `${seconds}s`, '--delay': `-${(index * 13) % seconds}s`, '--drift': `${(index * 29) % 81 - 40}px` })) flake.style.setProperty(name, value);
  return flake;
}));
$('snow').checked = memory.get('snow') !== 'off';
$('snow').onchange = event => { memory.set('snow', event.target.checked ? 'on' : 'off'); syncSnow(); };

function showLanguageChoice() {
  $('language').value = languages.includes(memory.get('language')) ? memory.get('language') : '';
}
/** Everything drawn by this file, in the language just set. A loaded tool page stays: it may hold unsaved work. */
function relabel() {
  $('language').replaceChildren(el('option', { value: '' }, t('follow_system')), ...languages.map(id => el('option', { value: id }, t(`language_${id}`))));
  showLanguageChoice();
  document.querySelector('link[rel=manifest]').href = `/manifest.webmanifest?lang=${language}`;
  $('connection').lastElementChild.textContent = connection();
  $('project-name').textContent = data?.project || current?.name || t('project');
  $('view-title').textContent = say(views[state.tab].title);
  for (const [id, view] of Object.entries(views)) nameTab(id, view);
  if ($('project-menu').hasChildNodes()) drawProjects();
  else drawAppSettings();
  if (!data) {
    if (cover) setCover(cover);
    return;
  }
  syncRail();
  renderToolbar();
  render();
  for (const [id, tool] of tools) if (tool.status) drawTool(id);
  // What was typed into an open correction is carried over.
  const form = inspector.querySelector('.taste-fix'), typed = form && new FormData(form);
  renderDetail($('detail-body').scrollTop);
  const next = form && inspector.querySelector('.taste-fix');
  if (!next) return;
  next.parentElement.open = form.parentElement.open;
  next.elements.reading.value = typed.get('reading');
  for (const box of next.querySelectorAll('[name=domains]')) box.checked = typed.getAll('domains').includes(box.value);
}

// The browser may offer the install at any moment, and the colors must not wait for the words.
let installPrompt;
addEventListener('beforeinstallprompt', event => {
  event.preventDefault();
  installPrompt = event;
  if (language) drawAppSettings();
});
setTheme(['dark', 'light', 'christmas'].includes(memory.get('theme')) ? memory.get('theme') : '');
await setLanguage(memory.get('language'));

document.addEventListener('visibilitychange', () => {
  root.toggleAttribute('data-away', document.hidden);
  if (!document.hidden) resume();
});

/* An app on a phone stays open for days, so coming back to it looks for a newer page and newer data. */
let pageVersion;
async function resume() {
  try {
    const { page } = await api('/api/health');
    // Never while something is being written, here or in a tool's page.
    if (pageVersion && page !== pageVersion && !document.querySelector('.tool-pane iframe,.inspector details[open] form') && !document.activeElement.matches('input,textarea')) return location.reload();
    pageVersion ??= page;
    if (touch.matches && state.auto && data) await refresh();
  } catch { /* The next read says what is wrong. */ }
}

/* The on-screen keyboard covers the page instead of shrinking it, so the page gives up that room itself. */
function makeRoom() {
  const { height, scale } = visualViewport;
  // Coming back from another app changes the two heights one after the other; only a field being typed in means a keyboard.
  const covered = touch.matches && Math.abs(scale - 1) < .05 && document.activeElement?.matches('input:not([type=checkbox],[type=radio]),textarea') ? Math.max(0, Math.round(innerHeight - height)) : 0;
  root.style.setProperty('--keyboard', `${covered > 120 ? covered : 0}px`);
  root.toggleAttribute('data-typing', covered > 120);
  if (covered > 120) scrollTo(0, 0);
}
visualViewport.addEventListener('resize', makeRoom);
for (const change of ['resize', 'pageshow', 'focusin', 'focusout']) addEventListener(change, () => requestAnimationFrame(makeRoom));
document.addEventListener('visibilitychange', () => requestAnimationFrame(makeRoom));

/* A picture on the whole screen. The full file is only read once somebody looks closer. */
const zoom = zoomable(document.querySelector('.picture-stage'), document.querySelector('.picture-stage img'), {
  closer: () => { const picture = $('picture').querySelector('img'); if (picture.dataset.full) picture.src = picture.dataset.full; delete picture.dataset.full; } });

/* As an app: on this PC through the browser's own install, on a phone through a private address made by Tailscale. */
addEventListener('appinstalled', () => { drawAppSettings(); showNotice(t('app_installed')); });
const homeSteps = () => [el('h3', {}, t('android')), el('ol', {}, el('li', {}, t('android_open')), el('li', {}, t('android_add'))),
  el('h3', {}, t('apple')), el('ol', {}, el('li', {}, t('apple_open')), el('li', {}, t('apple_add')))];
function drawAppSettings() {
  const install = installed.matches ? null : installPrompt ? button([icon('install'), t('app_install')], 'install', '', 'primary')
    : !touch.matches ? null : isSecureContext ? el('details', {}, el('summary', {}, t('app_install_how')), div('stack', homeSteps()))
      : quiet(t('app_needs_https'));
  $('app-settings').replaceChildren(...[hubNotices('hub-notices'), install, setup.this_pc ? button([icon('phone'), t('phone_use')], 'phone-setup') : quiet(t('settings_on_the_pc'))].filter(Boolean));
}
$('settings-menu').addEventListener('beforetoggle', async event => {
  const hub = tools.get('asset-hub');
  if (event.newState !== 'open' || !hub || hub.starting) return;
  // Only the state: the hub's own page loads when its tab is opened.
  try { hub.status = await projectApi('/api/tool', { id: 'asset-hub' }); } catch { return; /* Its tab says what is wrong. */ }
  drawAppSettings();
});
const outside = (text, href) => el('a', { href, target: '_blank', rel: 'noopener noreferrer' }, text);
async function showPhone(on) {
  const sheet = $('phone-setup');
  const head = div('card-headline', el('h2', { id: 'phone-title' }, t('phone_use')), el('button', { type: 'button', class: 'icon-button quiet', popovertarget: 'phone-setup', popovertargetaction: 'hide', 'aria-label': t('close') }, icon('close')));
  const intro = p(t('phone_intro'), 'muted');
  const busy = on === true ? t('phone_turning_on') : on === false ? t('phone_turning_off') : t('phone_checking');
  sheet.replaceChildren(head, intro, el('p', { role: 'status' }, busy));
  let found;
  try { found = await api('/api/phone', on === undefined ? undefined : { ...post({ on }), signal: AbortSignal.timeout(120000) }); }
  catch (error) { return sheet.replaceChildren(head, intro, p(error.message, 'danger'), div('actions', button(t('check_again'), 'phone-check'))); }
  sheet.replaceChildren(head, intro, ...phoneSteps(found).flat().filter(Boolean));
}
function phoneSteps(found) {
  const again = button(t('check_again'), 'phone-check', '', 'primary');
  const { state: at, address, access, problem, allow } = found;
  const trouble = problem && [el('p', { class: 'danger' }, allow ? t('phone_allow_https') : t('phone_tailscale_said')),
    allow ? p([outside(allow, allow)]) : el('pre', {}, say(problem))];
  const turnOff = div('actions', button(t('phone_turn_off'), 'phone-off'));
  if (at === 'on' && access) {
    const open = `${address}/devhub/`;
    return [el('h3', {}, t('phone_step_tailscale')), p(pieces('phone_step_tailscale_text', { link: outside(t('tailscale_app'), 'https://tailscale.com/download') })),
      el('h3', {}, t('phone_step_open')), div('phone-link', qrPicture(open, t('phone_qr')), div('stack', p(open, 'mono'), div('actions', button(t('copy_address'), 'copy', open)), quiet(t('phone_first_visit')))),
      el('h3', {}, t('phone_step_home')), div('phone-steps', homeSteps()),
      quiet(t('phone_when_it_opens')),
      turnOff, quiet(found.added ? t('phone_turn_off_text') : t('phone_not_ours'))];
  }
  if (at === 'on' || at === 'ready') return [trouble, el('h3', {}, t('phone_ready')),
    el('ul', {}, el('li', {}, pieces(at === 'ready' ? 'phone_will_add' : 'phone_will_use', { address: el('span', { class: 'mono' }, address) })),
      el('li', {}, t('phone_will_reach')), el('li', {}, t('phone_will_not')),
      at === 'ready' && el('li', {}, t('phone_certificate'))),
    found.command && el('details', {}, el('summary', { class: 'caption' }, t('phone_show_command')), el('pre', {}, found.command)),
    div('actions', button(t('phone_turn_on'), 'phone-on', '', 'primary')), access && at === 'ready' && [quiet(t('phone_allowed_no_address')), turnOff]];
  const [title, ...lines] = {
    missing: [t('phone_missing'), p(t('phone_missing_text')),
      el('ol', {}, el('li', {}, pieces('phone_missing_pc', { link: outside(t('get_tailscale'), 'https://tailscale.com/download') })), el('li', {}, t('phone_missing_phone')), el('li', {}, t('phone_missing_back')))],
    stopped: [t('phone_stopped'), p(t('phone_stopped_text'))],
    signed_out: [t('phone_signed_out'), p(t('phone_signed_out_text')), found.login && p([outside(t('phone_open_sign_in'), found.login)])],
    approval: [t('phone_approval'), p(pieces('phone_approval_text', { link: outside(t('tailscale_admin'), 'https://login.tailscale.com/admin/machines') }))],
    starting: [t('phone_starting'), p(t('phone_starting_text'))],
    no_answer: [t('phone_unread'), p(t('phone_starting_text'))],
    no_name: [t('phone_no_name'), p(pieces('phone_no_name_text', { link: outside(t('tailscale_admin_dns'), 'https://login.tailscale.com/admin/dns') }))],
    full: [t('phone_full'), p(t('phone_full_text'))],
  }[at];
  return [trouble, el('h3', {}, title), lines, div('actions', again), access && [quiet(t('phone_allowed')), turnOff]];
}
$('auto').checked = state.auto;
if (Number(memory.get('width'))) setWidth(Number(memory.get('width')));
$('app-name').textContent = appName;
for (const node of document.querySelectorAll('[data-icon]')) node.prepend(icon(node.dataset.icon));
$('project-button').append(icon('chevron'));
for (const [id, view] of Object.entries(views)) addTab(id, view);
$('tab-taste').hidden = true;
setInspector(state.open);
relabel();
selectTab(arrival.tab);
navigator.serviceWorker?.register('/sw.js').catch(() => { /* It only explains a missing connection. */ });
resume();
start();
