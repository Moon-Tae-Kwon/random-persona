// The JavaScript engine against the golden vectors made by the Python engine (scripts/gen_vectors.py).
import assert from 'node:assert/strict';
import test from 'node:test';

import {
  checkConstraints, draw, dumps, meaningfulRelaxations, renderAgentPrompt, renderLens, renderPanel, renderText,
  sampleCohort,
} from '../src/index.mjs';
import { catalog, runCli, sha256, vectors } from './helpers.mjs';

const comparable = (cohort) => ({
  seed: String(cohort.seed), dictionary_version: cohort.dictionary_version,
  relaxations: meaningfulRelaxations(cohort),
  personas: cohort.personas.map((p) => ({
    persona_id: p.persona_id, attributes: p.attributes, labels: p.labels, prompt_attributes: p.prompt_attributes,
  })),
});
const canonical = (value) => dumps(value, { sortKeys: true, compact: true });
const label = (c) => `${c.catalog} seed=${c.seed} count=${c.count} locale=${c.locale}`;

const cohortCases = vectors('cohorts.json').cases;
const historyCases = vectors('history.json').cases;

test('vector files cover both dictionaries, both locales, counts 1/3/8 and a seed beyond 2**53', () => {
  for (const name of ['full', 'starter']) {
    for (const locale of ['en', 'ko']) {
      const counts = new Set(cohortCases.filter((c) => c.catalog === name && c.locale === locale).map((c) => c.count));
      for (const n of [1, 3, 8]) assert.ok(counts.has(n), `${name}/${locale} count ${n}`);
    }
  }
  assert.ok(cohortCases.some((c) => BigInt(c.seed) > 2n ** 53n));
  assert.ok(historyCases.some((c) => c.modes.includes('revisit')));
});

for (const c of cohortCases) {
  test(`draw() equals Python: ${label(c)}`, () => {
    const cat = catalog(c.catalog);
    const cohort = draw(cat, { seed: c.seed, count: c.count, locale: c.locale });
    assert.equal(cohort.dictionary_version, c.dictionary_version);
    assert.equal(String(cohort.seed), c.seed);
    assert.deepEqual(cohort.personas.map((p) => p.persona_id), c.persona_ids);
    const first = cohort.personas[0];
    assert.deepEqual({ ...first, seed: String(first.seed) }, c.first_persona);
    assert.deepEqual(Object.keys(first.attributes), Object.keys(c.first_persona.attributes), 'attribute order');
    assert.equal(sha256(canonical(comparable(cohort))), c.cohort_sha256, 'comparable cohort fields');
    assert.equal(sha256(renderText(cohort, cat, c.locale)), c.text_sha256.text, 'renderText');
    assert.equal(sha256(renderLens(cohort, cat, c.locale, 'brief')), c.text_sha256.lens_brief, 'renderLens brief');
    assert.equal(sha256(renderLens(cohort, cat, c.locale, 'full')), c.text_sha256.lens_full, 'renderLens full');
    assert.equal(sha256(renderPanel(cohort, cat, c.topic, c.locale, 'brief')), c.text_sha256.panel, 'renderPanel');
    assert.equal(sha256(renderAgentPrompt(first, cat, c.locale)), c.text_sha256.agent_prompt, 'renderAgentPrompt');
    for (const p of cohort.personas) assert.deepEqual(checkConstraints(p, cat), []);
    const printed = { ...cohort, relaxations: meaningfulRelaxations(cohort) };
    assert.equal(sha256(`${dumps(printed, { indent: 1, cohort: true })}\n`), c.json_sha256, 'sample --json text');
  });
}

test('the CLI prints the JSON the vectors expect (number, bigint and text seeds agree)', () => {
  const c = cohortCases.find((x) => x.catalog === 'starter' && BigInt(x.seed) > 2n ** 53n);
  const run = runCli(['sample', '--json', '--catalog', c.catalog, '--seed', c.seed, '-n', String(c.count), '--locale', c.locale]);
  assert.equal(run.code, 0);
  assert.equal(sha256(run.stdout), c.json_sha256);
  const cat = catalog(c.catalog);
  const fromBigInt = draw(cat, { seed: BigInt(c.seed), count: c.count, locale: c.locale });
  assert.equal(sha256(canonical(comparable(fromBigInt))), c.cohort_sha256);
  assert.equal(typeof fromBigInt.seed, 'string');
  const small = cohortCases.find((x) => x.catalog === 'starter' && x.locale === c.locale && x.count === 3 && Number.isSafeInteger(Number(x.seed)));
  const fromNumber = draw(cat, { seed: Number(small.seed), count: small.count, locale: small.locale });
  assert.equal(fromNumber.seed, Number(small.seed));
  assert.equal(sha256(canonical(comparable(fromNumber))), small.cohort_sha256);
});

for (const c of historyCases) {
  test(`sampleCohort() with history equals Python: ${label(c)} history=${c.history.map((h) => h.seed).join('+')}`, () => {
    const cat = catalog(c.catalog);
    const history = c.history.map((h) => ({
      sampled_at: h.sampled_at,
      personas: draw(cat, { seed: h.seed, count: h.count, locale: c.locale }).personas,
    }));
    const cohort = sampleCohort(cat, c.seed, { history, now: c.now, policy: { cohort_size: c.count, locale: c.locale } });
    assert.equal(cohort.history_considered, c.history_considered);
    assert.deepEqual(cohort.sampling.map((s) => s.mode), c.modes);
    assert.deepEqual(cohort.sampling.map((s) => s.revisit_of), c.revisit_of);
    assert.equal(sha256(canonical(comparable(cohort))), c.cohort_sha256, 'comparable cohort fields');
    assert.equal(sha256(`${dumps(cohort, { indent: 1, cohort: true })}\n`), c.json_sha256, 'full cohort JSON');
  });
}
