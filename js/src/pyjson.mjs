// Python-compatible text forms: json.dumps(), repr(), round(x, 4), str ordering.
// The engine's persona ids are hashes of json.dumps() text and the CLI prints json.dump() text, so the
// JavaScript side has to produce the same characters as Python.

/** Compare two strings the way Python does (by code point, not by UTF-16 code unit). */
export function compareStrings(a, b) {
  if (a === b) return 0;
  const n = Math.min(a.length, b.length);
  for (let i = 0; i < n; i += 1) {
    const x = a.charCodeAt(i);
    const y = b.charCodeAt(i);
    if (x !== y) {
      const xs = x >= 0xd800 && x <= 0xdfff;
      const ys = y >= 0xd800 && y <= 0xdfff;
      if (xs !== ys) return xs ? 1 : -1;     // a surrogate half means a code point above U+FFFF
      return x < y ? -1 : 1;
    }
  }
  return a.length < b.length ? -1 : 1;
}

/** repr() of a Python float. */
export function floatRepr(x) {
  if (Number.isNaN(x)) return 'NaN';
  if (x === Infinity) return 'Infinity';
  if (x === -Infinity) return '-Infinity';
  if (Object.is(x, -0)) return '-0.0';
  const abs = Math.abs(x);
  if (abs !== 0 && (abs >= 1e16 || abs < 1e-4)) {
    const [mantissa, exponent] = x.toExponential().split('e');
    const sign = exponent[0] === '-' ? '-' : '+';
    const digits = exponent.replace(/^[+-]/, '');
    return `${mantissa}e${sign}${digits.padStart(2, '0')}`;
  }
  if (Number.isInteger(x)) return `${x}.0`;
  return String(x);     // positional digits in this range on both sides, shortest round-trip form
}

/** Fields that are Python floats in a cohort (JSON has to read "1.0", not "1"). */
export const FLOAT_KEYS = new Set([
  'max_similarity_to_recent', 'exposure_alpha', 'similarity_threshold', 'language_country_affinity',
  'pairwise_jaccard_mean', 'pairwise_jaccard_max', 'max_similarity_to_window', 'option_coverage',
]);
const FLOAT_VALUE_PARENTS = new Set(['mode_weights']);
const INTEGER_TEXT = /^-?\d+$/;

/**
 * json.dumps(value, ensure_ascii=False, indent=..., sort_keys=..., separators=...).
 * options: { indent: number|null, sortKeys: boolean, compact: boolean (separators=(",", ":")),
 *            cohort: boolean (cohort conventions: float fields print as floats, a "seed" kept as decimal text prints as a number) }
 */
export function dumps(value, options = {}) {
  const indent = options.indent === undefined ? null : options.indent;
  const sortKeys = Boolean(options.sortKeys);
  const cohort = Boolean(options.cohort);
  const itemSeparator = indent !== null ? ',' : (options.compact ? ',' : ', ');
  const keySeparator = options.compact && indent === null ? ':' : ': ';

  const number = (x, asFloat) => {
    if (!Number.isFinite(x)) return floatRepr(x);
    if (asFloat || !Number.isInteger(x)) return floatRepr(x);
    return Number.isSafeInteger(x) ? String(x) : BigInt(x).toString();
  };

  const write = (item, level, asFloat, key) => {
    if (item === null || item === undefined) return 'null';
    switch (typeof item) {
      case 'boolean': return item ? 'true' : 'false';
      case 'number': return number(item, asFloat);
      case 'bigint': return item.toString();
      case 'string':
        if (cohort && key === 'seed' && INTEGER_TEXT.test(item)) return item;
        return JSON.stringify(item);
      default: break;
    }
    const pad = indent !== null ? `\n${' '.repeat(indent * (level + 1))}` : '';
    const close = indent !== null ? `\n${' '.repeat(indent * level)}` : '';
    if (Array.isArray(item)) {
      if (!item.length) return '[]';
      return `[${pad}${item.map((v) => write(v, level + 1, asFloat, undefined)).join(itemSeparator + pad)}${close}]`;
    }
    let keys = Object.keys(item);
    if (!keys.length) return '{}';
    if (sortKeys) keys = keys.sort(compareStrings);
    const childFloat = cohort && FLOAT_VALUE_PARENTS.has(key);
    const parts = keys.map((k) => `${JSON.stringify(k)}${keySeparator}${write(item[k], level + 1, childFloat || (cohort && FLOAT_KEYS.has(k)), k)}`);
    return `{${pad}${parts.join(itemSeparator + pad)}${close}}`;
  };
  return write(value, 0, false, undefined);
}

/** repr() of a JSON-like value, for messages (strings in single quotes, True/False/None). */
export function pyRepr(value) {
  if (value === null || value === undefined) return 'None';
  if (value === true) return 'True';
  if (value === false) return 'False';
  if (typeof value === 'number') return Number.isInteger(value) ? String(value) : floatRepr(value);
  if (typeof value === 'bigint') return value.toString();
  if (typeof value === 'string') {
    const quote = value.includes("'") && !value.includes('"') ? '"' : "'";
    let out = '';
    for (const ch of value) {
      const code = ch.codePointAt(0);
      if (ch === '\\') out += '\\\\';
      else if (ch === quote) out += `\\${ch}`;
      else if (ch === '\n') out += '\\n';
      else if (ch === '\r') out += '\\r';
      else if (ch === '\t') out += '\\t';
      else if (code < 0x20 || code === 0x7f) out += `\\x${code.toString(16).padStart(2, '0')}`;
      else out += ch;
    }
    return quote + out + quote;
  }
  if (Array.isArray(value)) return `[${value.map(pyRepr).join(', ')}]`;
  return `{${Object.keys(value).map((k) => `${pyRepr(k)}: ${pyRepr(value[k])}`).join(', ')}}`;
}

/** type(value).__name__ of a JSON-like value. */
export function pyTypeName(value) {
  if (value === null || value === undefined) return 'NoneType';
  if (typeof value === 'boolean') return 'bool';
  if (typeof value === 'number') return Number.isInteger(value) ? 'int' : 'float';
  if (typeof value === 'string') return 'str';
  return Array.isArray(value) ? 'list' : 'dict';
}

/** Python's round(x, 4): correctly rounded, exact ties go to the even digit. */
export function round4(x) {
  if (!Number.isFinite(x)) return x;
  const scaled = x * 32;                     // exact (power of two)
  if (Number.isInteger(scaled) && Math.abs(scaled) % 2 === 1) {
    // x = odd/32 is the only case where x * 10**4 lands exactly on a half: pick the even neighbour.
    const half = Math.abs(scaled) * 312.5;   // exact: odd * 625 / 2
    const down = Math.floor(half);
    const even = down % 2 === 0 ? down : down + 1;
    return Number(`${x < 0 ? '-' : ''}${even}e-4`);
  }
  return Number(x.toFixed(4));               // toFixed rounds the exact binary value; no tie can occur here
}
