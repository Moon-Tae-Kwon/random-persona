// random-persona — draw random fictional personas from an attribute dictionary (no dependencies).
//
//   import { draw, loadCatalog, renderText, renderLens } from 'random-persona';
//   const catalog = loadCatalog();                         // bundled full dictionary; "starter" or a directory path also work
//   const cohort = draw(catalog, { seed: 42, count: 3 });  // same seed -> same people; no seed -> different every time
//   console.log(renderText(cohort, catalog, 'en'));
//   console.log(renderLens(cohort, catalog, 'en'));        // hand it to an AI agent as a second point of view
//
// This is the same engine as the Python package `random_persona`: the same dictionary, seed, count and locale give
// the same personas and the same rendered texts in both languages.
// Personas are random combinations. They do not model real population distributions and never reproduce real people.
import { randomBytes } from 'node:crypto';

import { MAX_TRIES, matches, parseConditions } from './conditions.mjs';
import { SamplingError, ValueError } from './errors.mjs';
import { defaultLocale } from './locale.mjs';
import { normalizeSeed, sampleCohort } from './sampler.mjs';

export { renderAgentPrompt } from './agent_prompt.mjs';
export { Catalog, CatalogError, Issue, loadCatalog, resolveCatalogDir, validateDir } from './catalog.mjs';
export { MAX_TRIES, matches, parseCondition, parseConditions } from './conditions.mjs';
export { checkConstraints, checkContract } from './constraints.mjs';
export { DEFAULT_FREQUENCY, appears, parseFrequency } from './frequency.mjs';
export { SamplingError, ValueError };
export { personaCard, renderLens } from './lens.mjs';
export { LOCALES, defaultLocale } from './locale.mjs';
export { samplingPolicy } from './policy.mjs';
export { dumps } from './pyjson.mjs';
export { PyRandom } from './pyrandom.mjs';
export { renderText } from './render.mjs';
export { meaningfulRelaxations, normalizeSeed, sampleCohort } from './sampler.mjs';

export const VERSION = '0.3.0';

/** A new seed for a draw without one: 53 random bits, so it is always an exact JavaScript number. */
function newSeed() {
  const bytes = randomBytes(7);
  let seed = bytes[0] & 0x1f;
  for (let i = 1; i < 7; i += 1) seed = seed * 256 + bytes[i];
  return seed;
}

/**
 * Draw `count` personas from the dictionary.
 *
 * options: { seed, count = 1, locale, where }
 * - seed: an integer as a number (safe integers only), a bigint or decimal text. Without a seed a new one is made and
 *   written to the result's "seed" — pass it back in to get the same people. In the result, a seed beyond 2**53 is
 *   kept as decimal text (cohort.seed and persona.seed) so that no digit is lost.
 * - locale: "en" or "ko". Without it, defaultLocale() decides ("en" unless the environment says Korean).
 * - where: conditions such as ["age>=60", "generation!=gen_z"] (see conditions.mjs). One persona at a time; the draw is
 *   repeated with seed, seed + 1 ... until a persona fits, and the result's "seed" is the one that fitted.
 */
export function draw(catalog, options = {}) {
  const { seed = null, count = 1, locale = null, where = null } = options;
  const first = seed === null || seed === undefined ? newSeed() : seed;
  const policy = { cohort_size: count, locale: locale || defaultLocale() };
  const conditions = parseConditions(where, catalog);
  if (!conditions.length) return sampleCohort(catalog, first, { policy });
  if (count !== 1) throw new ValueError('conditions pick one persona at a time (count must be 1)');
  const start = BigInt(normalizeSeed(first).text);
  for (let tried = 0; tried < MAX_TRIES; tried += 1) {
    const cohort = sampleCohort(catalog, start + BigInt(tried), { policy });
    if (matches(cohort.personas[0], conditions)) return cohort;
  }
  throw new SamplingError(`no persona met ${conditions.map((c) => c.text).join(' and ')} in ${MAX_TRIES} draws - loosen the conditions`);
}

/** The seed of the persona of the day: the local date as a number (13 December 2026 -> 20261213). */
export function dailySeed(today = new Date()) {
  return today.getFullYear() * 10000 + (today.getMonth() + 1) * 100 + today.getDate();
}
