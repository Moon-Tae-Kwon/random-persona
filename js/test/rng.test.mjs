// The JavaScript port of CPython's random.Random and of Python's number formatting, against tests/vectors/.
import assert from 'node:assert/strict';
import test from 'node:test';

import { PyRandom } from '../src/pyrandom.mjs';
import { dumps, floatRepr, round4 } from '../src/pyjson.mjs';
import { vectors } from './helpers.mjs';

test('PyRandom reproduces random.Random for every vector', () => {
  const { cases } = vectors('rng.json');
  assert.ok(cases.length >= 10);
  for (const { seed, seed_type: seedType, ops, results } of cases) {
    const rng = new PyRandom(seedType === 'int' ? BigInt(seed) : seed);
    ops.forEach((op, i) => {
      const [name, a, b] = op;
      let got;
      if (name === 'random') got = rng.random();
      else if (name === 'randrange') got = rng.randrange(a);
      else if (name === 'randint') got = rng.randint(a, b);
      else if (name === 'shuffle') got = rng.shuffle(Array.from({ length: a }, (_, k) => k));
      else if (name === 'choices') got = rng.choices(a.map((_, k) => k), a)[0];
      else if (name === 'choices_uniform') got = rng.choices(Array.from({ length: a }, (_, k) => k))[0];
      else if (name === 'getrandbits') got = String(rng.getrandbits(a));
      else throw new Error(`unknown op ${name}`);
      assert.deepEqual(got, results[i], `seed ${JSON.stringify(seed)} (${seedType}) op #${i} ${JSON.stringify(op)}`);
    });
  }
});

test('a number seed and the same bigint seed give the same stream', () => {
  const a = new PyRandom(12345);
  const b = new PyRandom(12345n);
  for (let i = 0; i < 5; i += 1) assert.equal(a.random(), b.random());
});

test('round4 equals Python round(x, 4), ties included', () => {
  const { round4: cases } = vectors('numeric.json');
  assert.ok(cases.length > 100);
  for (const [x, expected] of cases) assert.equal(round4(x), expected, `round(${x}, 4)`);
});

test('floatRepr equals Python repr(float)', () => {
  for (const [x, expected] of vectors('numeric.json').float_repr) assert.equal(floatRepr(x), expected);
});

test('dumps writes JSON like json.dumps', () => {
  const value = { b: [1, 2.5, null, true], a: { 'é': 'x"y\n', z: [] }, c: {} };
  assert.equal(dumps(value), '{"b": [1, 2.5, null, true], "a": {"é": "x\\"y\\n", "z": []}, "c": {}}');
  assert.equal(dumps(value, { sortKeys: true, compact: true }), '{"a":{"z":[],"é":"x\\"y\\n"},"b":[1,2.5,null,true],"c":{}}');
  assert.equal(dumps(value, { indent: 1 }),
    '{\n "b": [\n  1,\n  2.5,\n  null,\n  true\n ],\n "a": {\n  "é": "x\\"y\\n",\n  "z": []\n },\n "c": {}\n}');
  assert.equal(dumps({ seed: '9007199254740993', exposure_alpha: 1, mode_weights: { uniform: 1 }, n: 1 }, { cohort: true }),
    '{"seed": 9007199254740993, "exposure_alpha": 1.0, "mode_weights": {"uniform": 1.0}, "n": 1}');
});
