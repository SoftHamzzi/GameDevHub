/* Short names for cards, made from a project's own long titles. The full text stays in each card's tooltip and details. */
const bare = text => text.replace(/\s*[(（][^()（）]*[)）]/g, '').replace(/\s+/g, ' ').trim();
const colon = /[:：→]/;

/** A document's title without its number: "F1 Lantern glow: a calmer light" is "Lantern glow: a calmer light". */
export const docTitle = ({ id, title }) => title.startsWith(id) ? title.slice(id.length).replace(/^[\s.:_-]+/, '') || title : title;
/** What comes before the colon is the name, what follows says it in a sentence. */
export const docName = doc => bare(docTitle(doc).split(colon)[0]) || docTitle(doc);
export function docTail(doc) {
  const title = docTitle(doc), at = title.search(colon);
  return at < 0 ? '' : title.slice(at + 1).trim();
}

export const firstSentence = text => bare(text.trim().split('\n')[0]).split(/(?<=[^\s\d][.!?])\s+|(?<=[。！？])/)[0];

/** A line of the status board ends with its document paths and a date. */
export function entryParts(title) {
  const date = /\((\d{4}-\d{2}-\d{2})\)\s*$/.exec(title);
  const text = title.slice(0, date?.index).replace(/\s*→\s+\S+\/\S*(?:,\s*\S+\/\S*)*/g, '').trim() || title;
  const head = bare(text.split(colon)[0]);
  return { text, name: head.length >= 4 ? head : bare(text) || text, day: date?.[1].slice(5).replace('-', '/') };
}

/** One stretch of the schedule. `names` holds what each goal is called, for a stretch that only gives its number. */
export function stretchName(title, names = new Map()) {
  const clause = bare(title).split(/[,，、]|[.。](?:\s|$)|:\s/)[0].trim() || title;
  const found = /^([A-Z]{1,3}\d+[a-z]*)\s+(.+)$/.exec(clause);
  if (!found) return names.get(clause) || clause;
  const [, id, rest] = found, name = names.get(id);
  return rest.length > 4 || !name ? rest : name.includes(rest) ? name : `${name} ${rest}`;
}

/** What a review asks. Its question is the shortest true answer, then the first thing its request says. */
export const reviewName = ({ question, summary, name }) => (question && bare(question)) || (summary && firstSentence(summary)) || name;
