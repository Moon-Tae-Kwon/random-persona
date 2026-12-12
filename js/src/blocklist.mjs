// Blocklist hook against reproducing real people: the same check runs on dictionary labels and on drawn personas.
import { pySearch } from './pyregex.mjs';

export function checkText(text, blocklist) {
  const hits = [];
  const lowered = text.toLowerCase();
  for (const term of blocklist.terms || []) {
    if (term && lowered.includes(term.toLowerCase())) hits.push(`term:${term}`);
  }
  for (const pattern of blocklist.patterns || []) {
    if (pySearch(pattern, text)) hits.push(`pattern:${pattern}`);
  }
  return hits;
}

export function checkFields(record, blocklist) {
  const forbidden = new Set(blocklist.forbidden_fields || []);
  return Object.keys(record).filter((k) => forbidden.has(k)).map((k) => `field:${k}`);
}
