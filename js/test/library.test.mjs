// Library and CLI behaviour that does not need Python.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';

import * as api from '../src/index.mjs';
import { REPO, catalog, runCli } from './helpers.mjs';

const { CatalogError, checkConstraints, defaultLocale, draw, loadCatalog, panelists, personaCard, validateDir } = api;

/** A copy of the starter dictionary in a temporary directory, changed by `edit(dir)`. */
function brokenStarter(t, edit) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'random-persona-test-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  fs.cpSync(path.join(REPO, 'random_persona', 'starter_catalog'), dir, { recursive: true });
  edit(dir);
  return dir;
}
const editJson = (file, change) => {
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  change(data);
  fs.writeFileSync(file, JSON.stringify(data));
};

test('the package exports the documented names', () => {
  for (const name of ['loadCatalog', 'validateDir', 'draw', 'checkConstraints', 'renderText', 'renderLens', 'renderPanel',
    'panelists', 'personaCard', 'renderAgentPrompt', 'defaultLocale', 'meaningfulRelaxations']) {
    assert.equal(typeof api[name], 'function', name);
  }
  assert.equal(api.VERSION, '0.2.1');
  const pkg = JSON.parse(fs.readFileSync(path.join(REPO, 'package.json'), 'utf8'));
  assert.equal(pkg.version, api.VERSION);
  assert.equal(pkg.dependencies, undefined);
});

test('both bundled dictionaries are valid', () => {
  assert.deepEqual(validateDir('full'), []);
  assert.deepEqual(validateDir('starter'), []);
  assert.deepEqual(validateDir(), []);
  assert.equal(catalog('full').activeDimensions().length, 66);
  assert.equal(catalog('full').options.length, 5269);
});

test('broken dictionaries are rejected with the file, the item and the reason', async (t) => {
  await t.test('missing directory', () => {
    const issues = validateDir(path.join(os.tmpdir(), 'random-persona-no-such-directory'));
    assert.equal(issues.length, 1);
    assert.equal(issues[0].reason, 'dictionary directory not found');
  });
  await t.test('wrong record shape', (tt) => {
    const dir = brokenStarter(tt, (d) => editJson(path.join(d, 'dimensions.json'), (data) => {
      delete data.dimensions[0].nullable;
      data.dimensions[1].prompt_priority = 9;
      data.dimensions[1].surprise = true;
    }));
    const reasons = validateDir(dir).map(String);
    assert.ok(reasons.some((r) => r.includes("missing required field 'nullable'")), reasons.join('\n'));
    assert.ok(reasons.some((r) => r.includes('prompt_priority: 9 > maximum 3')), reasons.join('\n'));
    assert.ok(reasons.some((r) => r.includes("unexpected field 'surprise'")), reasons.join('\n'));
    assert.throws(() => loadCatalog(dir), CatalogError);
  });
  await t.test('broken references', (tt) => {
    const dir = brokenStarter(tt, (d) => {
      const file = fs.readdirSync(path.join(d, 'options')).filter((n) => n !== 'age.json').sort()[0];
      editJson(path.join(d, 'options', file), (data) => {
        data.options[0].applicability_rules = { requires_tags: { no_such_dimension: ['x'] } };
        data.options[1].labels_by_locale.en = 'based on the life of someone';
      });
    });
    const reasons = validateDir(dir).map(String);
    assert.ok(reasons.some((r) => r.includes('references unknown dimension no_such_dimension')), reasons.join('\n'));
    assert.ok(reasons.some((r) => r.includes('hits the blocklist')), reasons.join('\n'));
  });
  await t.test('invalid JSON and a missing file', (tt) => {
    const dir = brokenStarter(tt, (d) => {
      fs.writeFileSync(path.join(d, 'manifest.json'), '{ not json');
      fs.rmSync(path.join(d, 'dimensions.json'));
    });
    const issues = validateDir(dir);
    assert.ok(issues.some((i) => i.file === 'manifest.json' && i.reason.startsWith('invalid JSON')));
    assert.ok(issues.some((i) => i.file === 'dimensions.json' && i.reason === 'file not found'));
    const run = runCli(['validate', '--catalog', dir]);
    assert.equal(run.code, 1);
    assert.match(run.stdout, /FAIL: \d+ problem\(s\)\n$/);
  });
});

test('draw(): same seed, same people; no seed, a new safe-integer seed that reproduces the draw', () => {
  const cat = catalog('full');
  const a = draw(cat, { seed: 7, count: 3, locale: 'en' });
  const b = draw(cat, { seed: '7', count: 3, locale: 'en' });
  const c = draw(cat, { seed: 7n, count: 3, locale: 'en' });
  assert.deepEqual(a, b);
  assert.deepEqual(a, c);
  const fresh = draw(cat, { locale: 'en' });
  assert.ok(Number.isSafeInteger(fresh.seed) && fresh.seed >= 0);
  assert.equal(fresh.personas.length, 1);
  assert.deepEqual(draw(cat, { seed: fresh.seed, locale: 'en' }), fresh);
  for (const p of fresh.personas) assert.deepEqual(checkConstraints(p, cat), []);
  assert.doesNotThrow(() => JSON.stringify(draw(cat, { seed: 2n ** 60n, locale: 'en' })));
});

test('draw() rejects seeds that are not exact integers', () => {
  const cat = catalog('starter');
  assert.throws(() => draw(cat, { seed: 1.5 }), TypeError);
  assert.throws(() => draw(cat, { seed: 'abc' }), TypeError);
  assert.throws(() => draw(cat, { seed: 2 ** 60 }), RangeError);
  assert.throws(() => draw(cat, { seed: 1, count: 0 }), /cohort_size/);
});

test('checkConstraints() reports a persona that breaks the rules', () => {
  const cat = catalog('full');
  const persona = structuredClone(draw(cat, { seed: 1, locale: 'en' }).personas[0]);
  persona.attributes.age = { min: 8, max: 8 };
  persona.attributes.country = 'country.no_such_place';
  const errors = checkConstraints(persona, cat);
  assert.ok(errors.includes('country: unknown option country.no_such_place'), errors.join('\n'));
  assert.ok(errors.length >= 2, errors.join('\n'));
});

test('personaCard() and panelists()', () => {
  const cat = catalog('full');
  const cohort = draw(cat, { seed: 5, count: 3, locale: 'en' });
  const brief = personaCard(cohort.personas[0], cat, 'en');
  const full = personaCard(cohort.personas[0], cat, 'en', 'full');
  assert.ok(brief.length >= 1 && brief.length <= 20 && full.length >= brief.length);
  assert.ok(brief.every((line) => line.startsWith('- ') && full.includes(line)));
  assert.throws(() => personaCard(cohort.personas[0], cat, 'fr'), /unsupported locale 'fr'/);
  assert.throws(() => personaCard(cohort.personas[0], cat, 'en', 'long'), /unsupported detail 'long'/);
  const members = panelists(cohort, cat, 'en');
  assert.deepEqual(members.map((m) => m.label), ['P1', 'P2', 'P3']);
  assert.deepEqual(members[1].card, personaCard(cohort.personas[1], cat, 'en'));
});

test('defaultLocale()', () => {
  assert.equal(defaultLocale({}), 'en');
  assert.equal(defaultLocale({ LANG: 'ko_KR.UTF-8' }), 'ko');
  assert.equal(defaultLocale({ LANG: 'ko_KR.UTF-8', LC_ALL: 'C' }), 'en');
  assert.equal(defaultLocale({ LANG: 'en_US.UTF-8', RANDOM_PERSONA_LOCALE: ' KO ' }), 'ko');
  assert.equal(defaultLocale({ RANDOM_PERSONA_LOCALE: 'fr', LANG: 'ko' }), 'ko');
});

test('CLI: version, usage errors, Python-only commands', () => {
  assert.deepEqual(runCli(['--version']), { code: 0, stdout: 'random-persona 0.2.1\n', stderr: '' });
  assert.equal(runCli([]).code, 2);
  assert.equal(runCli(['nonsense']).code, 2);
  assert.equal(runCli(['sample', '--locale', 'fr']).code, 2);
  assert.equal(runCli(['sample', '--seed', 'x']).code, 2);
  assert.equal(runCli(['sample', 'stray']).code, 2);
  const zero = runCli(['sample', '--count', '0', '--catalog', 'starter']);
  assert.equal(zero.code, 2);
  assert.equal(zero.stderr, 'random-persona: ValueError: cohort_size and candidates_per_slot must be >= 1\n');
  for (const cmd of ['coverage', 'hook', 'mcp']) {
    const run = runCli([cmd]);
    assert.equal(run.code, 2);
    assert.equal(run.stdout, '');
    assert.equal(run.stderr.trim().split('\n').length, 1);
    assert.match(run.stderr, /Python package only/);
  }
  const validate = runCli(['validate', '--catalog', 'starter']);
  assert.deepEqual(validate, { code: 0, stdout: 'OK: dictionary is valid\n', stderr: '' });
  const prompt = runCli(['prompt', '--seed', '3', '--locale', 'en', '--catalog', 'starter']);
  assert.equal(prompt.code, 0);
  assert.equal(prompt.stderr, 'seed 3 · dictionary 0.1.0\n');
  assert.equal(runCli(['sample', '--seed=3', '-n2', '--catalog=starter', '--locale', 'en']).stdout,
    runCli(['sample', '--catalog-dir', 'starter', '--locale', 'en', '--count', '2', '--seed', '3']).stdout);
});
