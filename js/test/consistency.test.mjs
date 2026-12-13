// Combinations that do not fit together are never drawn. Same contract file as tests/test_consistency.py.
import assert from 'node:assert/strict';
import test from 'node:test';

import { draw, meaningfulRelaxations } from '../src/index.mjs';
import { rulesOk } from '../src/rules.mjs';
import { catalog, vectors } from './helpers.mjs';

const CONTRACT = vectors('consistency.json');
const COHORTS = 120;      // x 5 personas
const cat = catalog('full');

function matching(spec) {
  const options = cat.optionsFor(spec.dimension);
  const found = spec.options
    ? options.filter((o) => spec.options.includes(o.option_id))
    : options.filter((o) => o.tags.some((t) => spec.tags.includes(t)) && !cat.isGroupNode(o.option_id));
  assert.ok(found.length && (!spec.options || found.length === spec.options.length), JSON.stringify(spec));
  return found;
}
const withoutAge = (rules) => Object.fromEntries(Object.entries(rules).filter(([k]) => k !== 'age_min' && k !== 'age_max'));

test('the dictionary rules make every forbidden pair impossible', () => {
  assert.ok(CONTRACT.never.length >= 20);
  for (const pair of CONTRACT.never) {
    for (const a of matching(pair.a)) {
      for (const b of matching(pair.b)) {
        const attrs = { [a.dimension_id]: a.option_id };
        const allowed = rulesOk(withoutAge(b.applicability_rules), attrs, cat)
          && rulesOk(withoutAge(cat.dimension(b.dimension_id).applicability_rules), attrs, cat);
        assert.equal(allowed, false, `${a.option_id} + ${b.option_id}: ${pair.why}`);
      }
    }
  }
});

test(`no persona out of ${COHORTS * 5} contains a forbidden combination`, () => {
  const personas = [];
  for (let seed = 1; seed <= COHORTS; seed += 1) {
    const cohort = draw(cat, { seed, count: 5, locale: 'en' });
    assert.deepEqual(meaningfulRelaxations(cohort), []);
    personas.push(...cohort.personas.map((p) => p.attributes));
  }
  const tags = new Map(cat.options.map((o) => [o.option_id, o.tags]));
  for (const pair of CONTRACT.never) {
    const aIds = new Set(matching(pair.a).map((o) => o.option_id));
    const bIds = new Set(matching(pair.b).map((o) => o.option_id));
    const hits = personas.filter((p) => aIds.has(p[pair.a.dimension]) && bIds.has(p[pair.b.dimension]));
    assert.equal(hits.length, 0, pair.why);
  }
  for (const attrs of personas) {
    const age = attrs.age.min;
    for (const item of CONTRACT.requires) {
      if (attrs[item.option.split('.')[0]] !== item.option) continue;
      assert.ok((tags.get(attrs[item.dimension]) || []).some((t) => item.tags.includes(t)), JSON.stringify(item));
    }
    for (const item of CONTRACT.age) {
      if (attrs[item.option.split('.')[0]] !== item.option) continue;
      assert.ok(age >= (item.min ?? 0) && age <= (item.max ?? 200), JSON.stringify(item));
    }
    for (const item of CONTRACT.not_applicable_below) {
      if (age < item.age) assert.equal(attrs[item.dimension], null, JSON.stringify(item));
    }
    for (const item of CONTRACT.not_applicable_when) {
      const held = tags.get(attrs[item.when.dimension]) || [];
      if (held.some((t) => item.when.tags.includes(t))) assert.equal(attrs[item.dimension], null, item.why);
    }
  }
});
