// Conditions on a draw: "this time, someone who is ..." (pin or rule out a few axes, leave the rest to chance).
//
//   age>=60                 a range dimension: >=  <=  =  !=
//   generation=gen_z        a categorical dimension: the option's name, full id, a tag, or its exact label
//   country!=kr,us          != rules values out; several values separated by commas mean "any of these"
//
// Personas are still drawn whole, with every consistency rule applied; the draw is repeated with the next seed
// (seed, seed + 1 ...) until one fits, and the seed reported is the one that fitted. Same behaviour as the Python package.
import { ValueError } from './errors.mjs';
import { pyRepr } from './pyjson.mjs';

export const MAX_TRIES = 1000;
const CONDITION = /^ *([a-z][a-z0-9_]*) *(>=|<=|!=|=) *([^\n\r]*?) *$/;
const INTEGER = /^-?[0-9]{1,6}$/;
const trimSpaces = (text) => text.replace(/^ +| +$/g, '');
const lookups = new WeakMap();

/** Lower-cased name, full id, tag or label -> the option ids it stands for (built once per dimension). */
function lookup(catalog, dimensionId) {
  if (!lookups.has(catalog)) lookups.set(catalog, new Map());
  const cache = lookups.get(catalog);
  if (!cache.has(dimensionId)) {
    const table = new Map();
    for (const option of catalog.optionsFor(dimensionId)) {
      const id = option.option_id;
      const keys = new Set([id.toLowerCase(), id.slice(id.indexOf('.') + 1).toLowerCase(), ...option.tags.map((t) => t.toLowerCase()),
        ...Object.values(option.labels_by_locale).map((label) => label.toLowerCase())]);
      for (const key of keys) {
        if (!table.has(key)) table.set(key, new Set());
        table.get(key).add(id);
      }
    }
    cache.set(dimensionId, table);
  }
  return cache.get(dimensionId);
}

export function parseCondition(text, catalog) {
  const shown = pyRepr(String(text).slice(0, 80));
  const match = CONDITION.exec(String(text));
  if (!match) throw new ValueError(`condition ${shown} is not understood (examples: age>=60, generation=gen_z, country!=kr,us)`);
  const [, dimensionId, op, raw] = match;
  if (!catalog.hasDimension(dimensionId)) throw new ValueError(`condition ${shown}: the dictionary has no dimension ${pyRepr(dimensionId)}`);
  const values = [...new Set(raw.split(',').map(trimSpaces).filter(Boolean))];
  if (!values.length) throw new ValueError(`condition ${shown} has no value`);
  const dim = catalog.dimension(dimensionId);
  if (dim.value_type === 'range') {
    if (!values.every((v) => INTEGER.test(v)) || ((op === '>=' || op === '<=') && values.length !== 1)) {
      throw new ValueError(`condition ${shown}: ${dimensionId} takes whole numbers (for example ${dimensionId}>=60)`);
    }
    const numbers = [...new Set(values.map(Number))].sort((a, b) => a - b);
    const { min: low, max: high } = dim.range;
    const possible = { '>=': numbers[0] <= high, '<=': numbers[0] >= low, '=': numbers.some((n) => n >= low && n <= high), '!=': true }[op];
    if (!possible) throw new ValueError(`condition ${shown} can never be met: ${dimensionId} goes from ${low} to ${high}`);
    return { dimension: dimensionId, op, numbers, text: `${dimensionId}${op}${numbers.join(',')}` };
  }
  if (op === '>=' || op === '<=') throw new ValueError(`condition ${shown}: ${dimensionId} is not a number - use = or !=`);
  const table = lookup(catalog, dimensionId);
  const options = new Set();
  for (const value of values) {
    const found = table.get(value.toLowerCase());
    if (!found) {
      throw new ValueError(`condition ${shown}: ${dimensionId} has no option, tag or label ${pyRepr(value.slice(0, 40))} (see: random-persona options ${dimensionId})`);
    }
    for (const id of found) options.add(id);
  }
  const sorted = [...options].sort();
  const names = sorted.map((o) => o.slice(o.indexOf('.') + 1)).sort().join(',');
  return { dimension: dimensionId, op, options: sorted, text: `${dimensionId}${op}${names.length <= 60 ? names : `${names.slice(0, 57)}...`}` };
}

export function parseConditions(texts, catalog) {
  return [...new Set(texts || [])].map((text) => parseCondition(text, catalog));
}

export function matches(persona, conditions) {
  for (const condition of conditions) {
    const value = persona.attributes[condition.dimension];
    let ok;
    if (condition.numbers) {
      const number = value !== null && value !== undefined && typeof value === 'object' ? value.min : null;
      const { op, numbers } = condition;
      ok = (number !== null && ((op === '>=' && number >= numbers[0]) || (op === '<=' && number <= numbers[0])
        || (op === '=' && numbers.includes(number)))) || (op === '!=' && !numbers.includes(number));
    } else {
      ok = condition.options.includes(value ?? null) === (condition.op === '=');     // "not applicable" passes a !=
    }
    if (!ok) return false;
  }
  return true;
}
