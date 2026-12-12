// Recent-persona history: exposure counts and similarity between attribute combinations (inputs of duplicate suppression).
import { ValueError } from './errors.mjs';
import { valueKey } from './rules.mjs';

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const ISO = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:[.,](\d{1,9}))?)?)?(Z|[+-]\d{2}(?::?\d{2})?)?$/;

/** ISO-8601 text (or a Date) -> microseconds since the epoch; null stays null. Text without an offset is UTC. */
export function parseTime(value) {
  if (value === null || value === undefined) return null;
  if (value instanceof Date) return value.getTime() * 1000;
  const match = ISO.exec(String(value).trim());
  if (!match) throw new ValueError(`Invalid isoformat string: '${value}'`);
  const [, year, month, day, hour = '0', minute = '0', second = '0', fraction = '', zone = 'Z'] = match;
  let micros = Date.UTC(Number(year), Number(month) - 1, Number(day), Number(hour), Number(minute), Number(second)) * 1000
    + Number(fraction.padEnd(6, '0').slice(0, 6));
  if (zone !== 'Z') {
    const sign = zone[0] === '-' ? -1 : 1;
    const digits = zone.slice(1).replace(':', '');
    micros -= sign * (Number(digits.slice(0, 2)) * 60 + Number(digits.slice(2, 4) || '0')) * 60e6;
  }
  return micros;
}

/** A history entry is a persona (optionally with sampled_at) or a bundle {"sampled_at", "personas": [...]}. */
export function flattenHistory(history) {
  const out = [];
  for (const entry of history || []) {
    if (!isObject(entry)) continue;
    if (Array.isArray(entry.personas)) {
      for (const p of entry.personas) {
        if (isObject(p) && isObject(p.attributes)) {
          out.push({ ...p, sampled_at: Object.hasOwn(p, 'sampled_at') ? p.sampled_at : (entry.sampled_at ?? null) });
        }
      }
    } else if (isObject(entry.attributes)) {
      out.push(entry);
    }
  }
  return out;
}

/** With `now`: only entries inside [now - window, now]; entries without sampled_at count as recent. Without `now`: all. */
export function recentPersonas(history, now = null, windowDays = 30) {
  const items = flattenHistory(history);
  const end = parseTime(now);
  if (end === null) return items;
  const start = end - windowDays * 86400e6;
  return items.filter((p) => {
    const at = parseTime(p.sampled_at);
    return at === null || (start <= at && at <= end);
  });
}

/** Map dimension id -> value key, for every attribute that has a value (Python: a frozenset of (dimension, key) pairs). */
export function featureSet(attributes, catalog) {
  const features = new Map();
  for (const [did, value] of Object.entries(attributes)) {
    const key = valueKey(did, value, catalog);
    if (key !== null) features.set(did, key);
  }
  return features;
}

/** Key of one feature in an exposure counter. */
export const featureKey = (dimensionId, key) => `${dimensionId}\u0000${key}`;

export function exposureCounts(personas, catalog) {
  const counts = new Map();
  for (const p of personas) addExposure(counts, featureSet(p.attributes, catalog));
  return counts;
}

export function addExposure(counts, features) {
  for (const [did, key] of features) {
    const k = featureKey(did, key);
    counts.set(k, (counts.get(k) || 0) + 1);
  }
}

export function jaccard(a, b) {
  if (!a.size && !b.size) return 0;
  let shared = 0;
  for (const [did, key] of a) if (b.get(did) === key) shared += 1;
  return shared / (a.size + b.size - shared);
}

export function maxSimilarity(features, others) {
  let best = 0;
  for (const other of others) {
    const s = jaccard(features, other);
    if (s > best) best = s;
  }
  return best;
}
