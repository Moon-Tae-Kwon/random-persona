// Dictionaries carry regular expressions written for Python's `re` (blocklist.json patterns, schema patterns).
// This turns such a pattern into a JavaScript RegExp that behaves the same for the constructs dictionaries use:
// a leading inline flag group "(?i)", Unicode-aware \b \B \w \W \d \D, \A \Z, "$" also matching before a final
// newline, named groups "(?P<name>...)" / "(?P=name)". Anything else is passed through unchanged.
const WORD = '\\p{L}\\p{N}_';
const SYNTAX = new Set('^$\\.*+?()[]{}|/');
const cache = new Map();

function translate(pattern, unicode) {
  let flags = '';
  let ascii = false;
  let body = pattern;
  const inline = /^\(\?([aiLmsux]+)\)/.exec(body);
  if (inline) {
    for (const flag of inline[1]) {
      if (flag === 'i' || flag === 'm' || flag === 's') { if (!flags.includes(flag)) flags += flag; }
      else if (flag === 'a') ascii = true;
      else if (flag === 'x' || flag === 'L') throw new SyntaxError(`inline flag (?${flag}) is not supported`);
    }
    body = body.slice(inline[0].length);
  }
  const multiline = flags.includes('m');
  const wide = unicode && !ascii;
  let out = '';
  let inClass = false;
  for (let i = 0; i < body.length; i += 1) {
    const ch = body[i];
    if (ch === '\\' && i + 1 < body.length) {
      const next = body[i + 1];
      i += 1;
      if (!inClass && next === 'A') out += '(?<![\\s\\S])';
      else if (!inClass && next === 'Z') out += '(?![\\s\\S])';
      else if (wide && !inClass && next === 'b') out += `(?:(?<=[${WORD}])(?![${WORD}])|(?<![${WORD}])(?=[${WORD}]))`;
      else if (wide && !inClass && next === 'B') out += `(?:(?<=[${WORD}])(?=[${WORD}])|(?<![${WORD}])(?![${WORD}]))`;
      else if (wide && next === 'w') out += inClass ? WORD : `[${WORD}]`;
      else if (wide && next === 'W' && !inClass) out += `[^${WORD}]`;
      else if (wide && next === 'd') out += '\\p{Nd}';
      else if (wide && next === 'D') out += '\\P{Nd}';
      else if (unicode && !/[A-Za-z0-9]/.test(next) && !SYNTAX.has(next) && !(inClass && next === '-')) out += next;
      else out += `\\${next}`;
      continue;
    }
    if (inClass) {
      if (ch === ']') inClass = false;
      out += ch;
      continue;
    }
    if (ch === '[') {
      inClass = true;
      out += ch;
      if (body[i + 1] === '^') { out += '^'; i += 1; }
      if (body[i + 1] === ']') { out += '\\]'; i += 1; }     // "[]abc]" / "[^]abc]": a leading "]" is literal in Python
      continue;
    }
    if (ch === '(' && body.startsWith('(?P<', i)) { out += '(?<'; i += 3; continue; }
    if (ch === '(' && body.startsWith('(?P=', i)) {
      const end = body.indexOf(')', i);
      if (end > 0) { out += `\\k<${body.slice(i + 4, end)}>`; i = end; continue; }
    }
    if (ch === '$' && !multiline) { out += '(?=\\n?(?![\\s\\S]))'; continue; }
    out += ch;
  }
  return new RegExp(out, flags + (unicode ? 'u' : ''));
}

/** Compile a Python-flavoured pattern. Throws SyntaxError when it cannot be compiled. */
export function pyRegex(pattern) {
  let compiled = cache.get(pattern);
  if (compiled === undefined) {
    try {
      compiled = translate(pattern, true);
    } catch (first) {
      try {
        compiled = translate(pattern, false);    // patterns the stricter Unicode mode rejects
      } catch {
        throw first;
      }
    }
    cache.set(pattern, compiled);
  }
  return compiled;
}

/** re.search(pattern, text) is not None */
export function pySearch(pattern, text) {
  return pyRegex(pattern).test(text);
}
