/* Interface languages. A message is an id in static/locales, put into words when
   it is drawn. Text without an id belongs to the project and is shown in its own language. */
export const languages = ['ko', 'en', 'ja', 'zh'];
// The page's tag also picks the browser's fonts and line breaks, so Chinese names its script.
const tags = {ko: 'ko', en: 'en', ja: 'ja', zh: 'zh-Hans'};
const tables = {};
let formatters = new Map(), request = 0;

/** The language on the page; empty until the first table is here. */
export let language = '';

export const detectLanguage = names => names.map(name => name.toLowerCase().split('-')[0]).find(code => languages.includes(code)) || 'en';

/** Shows the page in this language, or in the browser's own when none is chosen. False when a later choice won. */
export async function setLanguage(choice) {
  const mine = ++request, next = languages.includes(choice) ? choice : detectLanguage(navigator.languages);
  if (!tables[next]) {
    const response = await fetch(`/locales/${next}.json`);
    if (!response.ok) throw new Error(`/locales/${next}.json: ${response.status}`);
    tables[next] = await response.json();
  }
  if (mine !== request) return false;
  if (language !== next) formatters = new Map();
  language = next;
  document.documentElement.lang = tags[next];
  for (const node of document.querySelectorAll('[data-msg]')) node.textContent = t(node.dataset.msg);
  for (const name of ['title', 'aria-label']) {
    for (const node of document.querySelectorAll(`[data-msg-${name}]`)) node.setAttribute(name, t(node.getAttribute(`data-msg-${name}`)));
  }
  return true;
}

/** One formatter per language and use: formatter(Intl.NumberFormat). */
export function formatter(Type, options) {
  const key = Type.name + JSON.stringify(options);
  if (!formatters.has(key)) formatters.set(key, new Type(tags[language], options));
  return formatters.get(key);
}

// {name} is a value, {name:file|files} the word that fits a count.
const place = /\{(\w+)(?::([^{}|]*)\|([^{}|]*))?\}/g;

export function t(id, params = {}) {
  return tables[language][id].replace(place, (_, name, one, many) => {
    const value = params[name];
    if (many !== undefined) return formatter(Intl.PluralRules).select(value) === 'one' ? one : many;
    return typeof value === 'number' ? formatter(Intl.NumberFormat).format(value) : say(value);
  });
}

/** A message as nodes, with elements in its places. */
export const pieces = (id, nodes) => tables[language][id].split(/\{(\w+)\}/).map((part, index) => index % 2 ? nodes[part] : part).filter(part => part !== '');

/** Words from the server: a message, several of them, a plugin's own words in every language, or the project's own text. */
export const say = value => Array.isArray(value) ? value.map(say).join(', ') : value?.id ? t(value.id, value.params) : value?.[language] ?? value;
