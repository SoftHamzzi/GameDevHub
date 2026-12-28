/* The Setup page: project files, GameDevHub, ArtHarness and the plugins, each with its state and one button.
   app.js opens it with the project's key on the container. */
import { formatter, say, t } from './i18n.js';

const RELEASES = 'https://github.com/SoftHamzzi/GameDevHub/releases';
const pictures = {
  kit: 'M9 7V5.5A1.5 1.5 0 0 1 10.5 4h3A1.5 1.5 0 0 1 15 5.5V7M3.5 7h17v12h-17zM3.5 12.5h6m5 0h6M9.5 11h5v3h-5z',
  hub: 'M3.5 11.5 12 4l8.5 7.5M6 10v10h12V10M10 20v-5.5h4V20',
  art: 'M12 3.500a8.500 8.500 0 1 0 0 17c1.300 0 2-.8 2-1.800 0-1.300-1-1.600-1-2.700 0-1 .8-1.700 2-1.700h2a3.500 3.500 0 0 0 3.500-3.500c0-4-3.800-7.300-8.500-7.300ZM7.500 12h.01M9.500 8h.01M14.500 8h.01',
  roles: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4.5 20.5c.6-4 3.7-6 7.5-6s6.9 2 7.5 6',
  rules: 'M12 3.5 19.5 6v5.5c0 4.5-3 7.5-7.5 9-4.5-1.5-7.5-4.5-7.5-9V6zM8.800 12l2.300 2.300 4.200-4.5',
  workflow: 'M4 5h6v5H4zM14 14h6v5h-6zM10 7.5h4.5a2.5 2.5 0 0 1 2.5 2.5v4m-2-2 2 2 2-2',
  documents: 'M6 3h8l4 4v14H6zM14 3v4h4M9 12h6m-6 4h6',
  tools: 'M20.5 7.5a5 5 0 0 1-6.6 5.200l-6.6 6.6a2 2 0 0 1-2.800-2.800l6.6-6.6a5 5 0 0 1 6-6.300l-2.9 2.9.6 2.7 2.7.6 2.9-2.9Z',
  settings: 'M4 7h9m5 0h2M4 17h2m5 0h9M18 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0ZM11 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Z',
  check: 'm5 12.5 4.5 4.5L19 7.5',
  back: 'M15 5l-7 7 7 7',
};
const tiles = {
  kit: { name: () => t('setup.kit'), text: 'setup.kit_text' },
  hub: { name: () => 'GameDevHub', text: 'setup.hub_text' },
  art: { name: () => 'ArtHarness', text: 'setup.art_text' },
};
const states = { current: ['setup.state_current', 'good'], new: ['setup.state_new', 'info'], none: ['setup.state_none', 'warn'], unknown: ['setup.state_unknown'] };
const groups = { roles: 'setup.group_roles', rules: 'setup.group_rules', workflow: 'setup.group_workflow', documents: 'setup.group_documents', tools: 'setup.group_tools', settings: 'setup.group_settings' };
const changes = { add: 'setup.count_add', update: 'setup.count_update', remove: 'setup.count_remove' };
const parts = {
  art: ['setup.part_art', 'setup.part_art_text'], audio: ['setup.part_audio', 'setup.part_audio_text'], lfs: ['setup.part_lfs', 'setup.part_lfs_text'],
  dashboard: ['setup.part_dashboard', 'setup.part_dashboard_text'], 'multi-account': ['setup.part_accounts', 'setup.part_accounts_text'],
};
const engines = { unreal: 'Unreal Engine', unity: 'Unity', godot: 'Godot' };
const helpers = { omp: 'omp', 'claude-code': 'Claude Code', codex: 'Codex', mixdog: 'Mixdog' };
const questions = { engine_project: 'setup.ask_engine', harness: 'setup.ask_ai_tool' };

// What is on the page. `screen` is one of: tiles, plan, ask, done, undone, restarting.
let host, page, request = 0, changed = () => {}, heard = () => {};
const fresh = project => ({ project, screen: 'tiles', view: null, tool: 'kit', options: {}, plan: null, take: new Set(), known: null, busy: '', trouble: null, result: null });

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (name.startsWith('on')) node.addEventListener(name.slice(2), value);
    else node.setAttribute(name, value === true ? '' : value);
  }
  node.append(...children.flat(3).filter(child => child !== null && child !== undefined && child !== false && child !== ''));
  return node;
}
function picture(name, className = 'setup-icon') {
  const image = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  for (const [key, value] of Object.entries({ class: className, viewBox: '0 0 24 24', 'aria-hidden': 'true' })) image.setAttribute(key, value);
  path.setAttribute('d', pictures[name] || name);  // A plugin brings its own drawing.
  image.append(path);
  return image;
}
const button = (text, run, className) => el('button', { type: 'button', class: className, disabled: !!page.busy, onclick: run }, text);
const chip = (text, tone) => el('span', { class: 'chip', 'data-tone': tone }, text);
const listed = names => formatter(Intl.ListFormat, { type: 'conjunction' }).format(names);

class Trouble extends Error {
  constructor(message) { super(); this.message = message; }
}
async function ask(change) {
  let answer;
  try {
    const response = await fetch(`/api/setup?project=${encodeURIComponent(page.project)}`, change ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ change }) } : {});
    answer = await response.json();
    if (response.ok) return answer;
  } catch {
    throw new Trouble({ id: 'setup.no_answer' });
  }
  throw new Trouble(answer.error);
}

/** Do one thing at a time. An answer that comes after the person moved to another project is dropped. */
async function work(what, run) {
  if (page.busy) return;
  const mine = page;
  Object.assign(mine, { busy: what, trouble: null });
  draw();
  try {
    await run(mine);
  } catch (error) {
    if (!(error instanceof Trouble)) throw error;
    mine.trouble = error.message;
  } finally {
    mine.busy = '';
    if (mine === page) draw();
  }
}
function show(screen) {
  Object.assign(page, { screen, trouble: null });
  draw();
}

const check = again => work('setup.checking', async mine => {
  mine.view = await ask({ do: 'check', again });
  heard();  // The check may have found a newer dashboard.
});
const automatic = on => work('setup.applying', async mine => { mine.view = await ask({ do: 'auto', on }); });
// `tool` is whose files the plan is about: the project settings, or ArtHarness.
const look = (options, tool = page.tool) => work('setup.working', async mine => {
  const { plan } = await ask({ do: 'plan', tool, ...options });
  mine.tool = tool;
  if (plan.ask) Object.assign(mine, { screen: 'ask', plan, options });
  else Object.assign(mine, { screen: 'plan', plan, options, take: new Set() });  // The files may differ from the ones a choice was made for.
});
const apply = () => work('setup.applying', async mine => {
  mine.view = mine.result = await ask({ do: 'apply', tool: mine.tool, id: mine.plan.id, take: [...mine.take], ...mine.options });
  Object.assign(mine, { screen: 'done', plan: null, options: {}, take: new Set() });
  changed();
});
const trust = seen => work('setup.checking', async mine => {
  mine.view = await ask({ do: 'trust', seen });
  changed();
});
const undo = tool => work('setup.undoing', async mine => {
  mine.view = mine.result = await ask({ do: 'undo', tool });
  mine.screen = 'undone';
  changed();
});
const update = tool => work('setup.updating', async mine => {
  const before = tool === 'hub' && await health();
  mine.view = await ask({ do: 'update', tool });
  if (mine.view.updated !== 'hub') return;
  mine.screen = 'restarting';
  comeBack(mine, before);
});
async function health() {
  try { return (await (await fetch('/api/health', { cache: 'no-store' })).json()).run; } catch { return null; }
}
async function comeBack(mine, before) {
  for (let turn = 0; turn < 60; turn++) {
    await new Promise(done => setTimeout(done, 1000));
    const run = await health();
    if (run && run !== before) return location.reload();
  }
  mine.trouble = { id: 'setup.not_back' };
  if (mine === page) draw();
}

/** What the project names, and the one question about it. The tick belongs to exactly this list. */
function trustQuestion() {
  const { trust: { folder, names, values, id }, this_pc } = page.view, brought = Object.entries(values);
  return el('section', { class: 'setup-trust' }, el('h3', {}, t('setup.trust_title')), el('p', {}, t('setup.trust_text')),
    el('ul', {}, [folder, ...names].map(name => el('li', { class: 'mono' }, name))),
    brought.length ? files(t('setup.trust_values', { count: brought.length }), brought.map(([key, value]) => ({ path: `${key} = ${typeof value === 'string' ? value : JSON.stringify(value)}` }))) : null,
    this_pc && [el('label', {}, el('input', { type: 'checkbox', id: 'setup-known', checked: page.known === id, disabled: !!page.busy, onchange: event => { page.known = event.target.checked ? id : null; draw(); } }), t('setup.trust_tick')),
      el('div', { class: 'setup-actions' }, el('button', { type: 'button', class: 'primary', disabled: !!page.busy || page.known !== id, onclick: () => trust(id) }, t('setup.trust_yes')))]);
}
const pluginOf = id => page.view.plugins.find(plugin => plugin.id === id);
const nameOf = part => parts[part.id] ? parts[part.id].map(id => t(id)) : pluginOf(part.id) ? [say(pluginOf(part.id).name), say(pluginOf(part.id).about)] : [part.id, part.text];
function tile(name) {
  const { view } = page, plugin = pluginOf(name), tool = plugin || view[name];
  const looking = page.busy === 'setup.checking' && tool.state === 'unknown';
  const [label, tone] = looking ? [page.busy] : states[tool.state];
  const actions = [];
  if (view.this_pc && (view.trust.settled || name === 'hub')) {
    if (name === 'kit' || name === 'art') {
      const labels = name === 'kit' ? { none: 'setup.set_up', new: 'setup.see_changes', current: 'setup.choose_parts', unknown: 'setup.choose_parts' }
        : { none: tool.latest && !tool.why && 'setup.install', new: 'setup.see_changes', current: 'setup.look_again' };
      if (labels[tool.state]) actions.push(button(t(labels[tool.state]), () => look({}, name), ['none', 'new'].includes(tool.state) && 'primary'));
      if (tool.undo) actions.push(button(t('setup.undo'), () => undo(name), 'quiet'));
    } else if (tool.state === 'new' && !tool.why) actions.push(button(t('setup.update'), () => update(name), 'primary'));
    else if (plugin && tool.state === 'none') {
      if (plugin.connects && view.kit.state !== 'none') actions.push(button(t('setup.connect'), () => look({ on: [name] }, 'kit'), 'primary'));
    } else if (tool.state === 'new') actions.push(el('a', { href: plugin?.releases || RELEASES, target: '_blank', rel: 'noopener noreferrer' }, t('setup.release_page')));
  }
  return el('li', { class: 'setup-tile', 'data-state': tool.state },
    el('span', { class: 'setup-picture' }, picture(plugin?.icon || name)),
    el('h3', {}, plugin ? say(plugin.name) : tiles[name].name()),
    el('p', { class: 'setup-about' }, plugin ? say(plugin.about) : t(tiles[name].text)),
    el('p', { class: 'setup-state' }, chip(t(label, { version: tool.latest }), tone), tool.version && el('span', { class: 'muted' }, tool.version)),
    tool.why && el('p', { class: 'setup-why' }, say(tool.why)),
    name === 'hub' && view.this_pc && el('label', { class: 'setup-auto' },
      el('input', { type: 'checkbox', role: 'switch', id: 'setup-auto', checked: view.auto, disabled: !!page.busy, onchange: event => automatic(event.target.checked) }), t('setup.automatic')),
    name === 'art' && el('p', { class: 'setup-why' }, t('setup.art_trial')),
    plugin?.connects && tool.state === 'none' && view.kit.state === 'none' && el('p', { class: 'setup-why' }, t('setup.with_the_kit')),
    actions.length ? el('div', { class: 'setup-actions' }, actions) : null);
}
const screens = {
  tiles: () => [
    el('div', { class: 'setup-head' }, el('h2', { tabindex: -1 }, t('setup.title')), page.view.this_pc && button(t('setup.check'), () => check(true))),
    page.view.offline && el('p', { class: 'setup-note' }, t('setup.offline')),
    page.view.moved && el('p', { class: 'setup-note' }, say(page.view.moved)),
    !page.view.trust.settled && trustQuestion(),
    el('ul', { class: 'setup-tiles' }, Object.keys(tiles).map(tile)),
    page.view.plugins.length ? [el('h3', { class: 'setup-group' }, t('plugins')), el('ul', { class: 'setup-tiles' }, page.view.plugins.map(plugin => tile(plugin.id)))] : null,
    !page.view.this_pc && el('p', { class: 'setup-note' }, t('setup.on_the_pc'))],
  ask: () => [
    head(t(questions[page.plan.ask])),
    el('div', { class: 'setup-choices' }, page.plan.choices.map(choice => button(helpers[choice] || choice, () => look({ ...page.options, [page.plan.ask]: choice }), 'setup-choice')))],
  plan: planned,
  done: () => [ended(t('setup.done', { count: page.result.written })), el('p', {}, t('setup.done_text')),
    el('div', { class: 'setup-actions' }, button(t('setup.finish'), () => show('tiles'), 'primary'), page.view[page.tool].undo && button(t('setup.undo'), () => undo(page.tool)))],
  undone: () => [ended(t('setup.undone', { count: page.result.restored })),
    page.result.kept.length ? files(t('setup.undone_kept', { count: page.result.kept.length }), page.result.kept.map(path => ({ path }))) : null,
    connection(page.result),
    el('div', { class: 'setup-actions' }, button(t('setup.finish'), () => show('tiles'), 'primary'))],
  restarting: () => [ended(t('setup.restarting'), 'hub'), el('p', {}, t('setup.restarting_text'))],
};
const head = title => el('div', { class: 'setup-head' }, el('button', { type: 'button', class: 'icon-button', title: t('setup.back'), 'aria-label': t('setup.back'), disabled: !!page.busy, onclick: () => show('tiles') }, picture('back', 'hub-icon')),
  el('h2', { tabindex: -1 }, title));
const ended = (title, name = 'check') => el('div', { class: 'setup-ended' }, el('span', { class: 'setup-picture' }, picture(name)), el('h2', { tabindex: -1 }, title));

function files(title, rows) {
  return el('details', { class: 'setup-files' }, el('summary', {}, title),
    el('ul', {}, rows.map(row => el('li', { class: 'mono' }, row.path))));
}
function group(image, title, rows) {
  const kinds = Object.keys(changes).map(state => [state, rows.filter(row => row.state === state)]).filter(([, found]) => found.length);
  const words = kinds.map(([state, found]) => t(changes[state], { count: found.length }));
  return el('li', {}, el('details', { class: 'setup-files' },
    el('summary', {}, picture(image), el('b', {}, title), el('span', { class: 'muted' }, words.join(' · '))),
    kinds.map(([, found], index) => [kinds.length > 1 && el('p', { class: 'muted' }, words[index]), el('ul', {}, found.map(row => el('li', { class: 'mono' }, row.path)))])));
}
function difference(rows) {
  return el('details', { class: 'setup-difference' }, el('summary', {}, t('setup.see_difference')),
    el('p', { class: 'setup-legend' }, el('span', { 'data-mark': '-' }, t('setup.only_mine')), el('span', { 'data-mark': '+' }, t('setup.only_new'))),
    el('div', { class: 'setup-lines', tabindex: 0, role: 'group', 'aria-label': t('setup.see_difference') }, rows.map(([mark, text]) => el('div', { 'data-mark': mark }, mark === '~' ? '⋯' : text || ' '))));
}
function choice(file) {
  const option = (label, taken) => el('label', {}, el('input', { type: 'radio', name: `setup:${file.path}`, checked: page.take.has(file.path) === taken, disabled: !!page.busy,
    onchange: () => { page.take[taken ? 'add' : 'delete'](file.path); } }), t(label));
  return el('li', { role: 'radiogroup', 'aria-label': file.path }, el('span', { class: 'mono' }, file.path),
    el('span', { class: 'setup-sides' }, option('setup.keep_mine', false), option('setup.use_new', true)), difference(file.diff));
}
/** The plugin that is not connected to the AI tool, and the connections to another copy of one that setup left alone or did not put back. */
function connection({ not_connected: out, left = [], withheld = [], harness }) {
  return out || left.length || withheld.length ? el('section', { class: 'setup-both' }, el('h3', {}, t('setup.hub_title')),
    out && [el('p', {}, t('setup.hub_not_connected', { ...out, name: pluginOf(out.plugin)?.name || out.plugin })), el('p', {}, t('setup.hub_use_own', out)),
      ['codex', 'mixdog'].includes(harness) && el('p', {}, t('setup.hub_snippet', out))],
    withheld.map(row => el('p', {}, t('setup.hub_withheld', row))), left.map(row => el('p', {}, t('setup.hub_left', row)))) : null;
}
function planned() {
  const { plan, options } = page, first = !plan.installed, kit = page.tool === 'kit';
  const changed = plan.files.filter(file => changes[file.state]), both = plan.files.filter(file => file.state === 'both'), yours = plan.files.filter(file => file.state === 'yours');
  const taking = paths => { page.take = new Set(paths); draw(); };
  const again = more => look({ ...options, ...more });
  const flip = part => {
    const on = new Set(options.on), off = new Set(options.off);
    (part.on ? on : off).delete(part.id);
    (part.on ? off : on).add(part.id);
    return again({ on: [...on], off: [...off] });
  };
  const quiet = !changed.length && !both.length && !plan.downloads.length;
  const sorted = kit ? Object.keys(groups).map(name => [name, t(groups[name]), changed.filter(file => file.group === name)])
    : [['art', 'ArtHarness', changed]];
  return [
    head(t(first ? 'setup.first_title' : quiet ? 'setup.nothing' : 'setup.changes_title')),
    kit ? el('div', { class: 'setup-found' }, chip(engines[plan.engine]), el('label', {}, t('setup.ai_tool'), ' ', el('select', { id: 'setup-harness', disabled: !!page.busy, onchange: event => again({ harness: event.target.value }) },
      plan.harnesses.map(name => el('option', { value: name, selected: name === plan.harness }, helpers[name] || name))))) : el('p', { class: 'setup-note' }, t('setup.art_licence')),
    kit && el('details', { class: 'setup-parts', open: page.partsOpen ?? quiet, ontoggle: event => { page.partsOpen = event.target.open; } }, el('summary', {}, t('setup.choose_parts')),
      el('ul', {}, plan.parts.map(part => el('li', {}, el('label', {}, el('input', { type: 'checkbox', role: 'switch', id: `setup-part-${part.id}`, checked: part.on, disabled: !!page.busy, onchange: () => flip(part) }),
        el('span', {}, el('b', {}, nameOf(part)[0]), el('small', {}, nameOf(part)[1]))))))),
    both.length ? el('section', { class: 'setup-both' }, el('h3', {}, t('setup.choose_title', { count: both.length })), el('p', {}, t('setup.choose_text')),
      both.length > 1 && el('div', { class: 'setup-actions' }, button(t('setup.all_mine'), () => taking([])), button(t('setup.all_new'), () => taking(both.map(file => file.path)))),
      el('ul', {}, both.map(choice))) : null,
    changed.length ? el('ul', { class: 'setup-groups' }, sorted.filter(([, , rows]) => rows.length).map(row => group(...row))) : null,
    yours.length ? files(t('setup.yours', { count: yours.length }), yours) : null,
    connection(plan),
    plan.downloads.length ? el('p', { class: 'setup-note' }, t('setup.downloads', { names: listed(plan.downloads) })) : null,
    quiet && plan.installed === plan.kit ? null : el('div', { class: 'setup-foot' }, button(t(!first ? 'setup.apply' : kit ? 'setup.set_up' : 'setup.install'), apply, 'primary'), el('span', { class: 'muted' }, t('setup.can_undo')))];
}

function draw() {
  if (!host) return;
  // Everything is drawn anew, so the reader's place is found again by name.
  const focus = host.contains(document.activeElement) && document.activeElement.id, unfolded = [...host.querySelectorAll('details')].map(node => node.open), screen = host.firstElementChild?.dataset.screen;
  const body = !page.project ? [el('p', { class: 'setup-note' }, t('setup.no_project'))] : page.view ? screens[page.screen]() : page.trouble ? [button(t('setup.check'), () => open(host))] : [];
  host.replaceChildren(el('div', { class: 'setup', 'data-screen': page.screen, 'aria-busy': String(!!page.busy) },
    el('div', { class: 'setup-message', role: 'status' }, page.trouble ? el('p', { class: 'setup-trouble' }, say(page.trouble)) : page.busy && el('p', {}, el('i', { class: 'setup-spin' }), t(page.busy))), body));
  if (screen === page.screen) {
    const now = host.querySelectorAll('details');
    if (now.length === unfolded.length) now.forEach((node, index) => { node.open = unfolded[index]; });
  }
  if (screen && screen !== page.screen) {
    host.scrollTop = 0;
    host.querySelector('h2')?.focus();
  } else if (focus) document.getElementById(focus)?.focus();
}

/** `after` runs once the project's files or what it may use have changed, `seen` after each look for new releases. */
async function open(container, after = changed, seen = heard) {
  const project = container.dataset.project || '';
  host = container;
  changed = after;
  heard = seen;
  if (page?.project !== project) page = fresh(project);
  draw();
  if (!project || page.busy || page.screen !== 'tiles') return;
  const mine = ++request;
  await work('setup.checking', async state => { state.view = await ask(); });
  if (mine === request && host && page.view?.this_pc) await check(false);
}
const close = () => { host = null; };

new MutationObserver(draw).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
window.SetupPage = { open, close };
