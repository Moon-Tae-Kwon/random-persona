// random-persona — draw random fictional personas from an attribute dictionary (no dependencies).
//
//   import { draw, loadCatalog, renderText, renderLens } from 'random-persona';
//   const catalog = loadCatalog();                         // bundled full dictionary; "starter" or a directory path also work
//   const cohort = draw(catalog, { seed: 42, count: 3 });  // same seed -> same people; no seed -> different every time
//   console.log(renderText(cohort, catalog, 'en'));
//   console.log(renderLens(cohort, catalog, 'en'));        // hand it to an AI agent as a perspective to consult
//
// This is the same engine as the Python package `random_persona`: the same dictionary, seed, count and locale give
// the same personas and the same rendered texts in both languages.
// Personas are random combinations. They do not model real population distributions and never reproduce real people.
import { randomBytes } from 'node:crypto';

import { defaultLocale } from './locale.mjs';
import { sampleCohort } from './sampler.mjs';

export { renderAgentPrompt } from './agent_prompt.mjs';
export { Catalog, CatalogError, Issue, loadCatalog, resolveCatalogDir, validateDir } from './catalog.mjs';
export { checkConstraints, checkContract } from './constraints.mjs';
export { SamplingError, ValueError } from './errors.mjs';
export { personaCard, renderLens } from './lens.mjs';
export { LOCALES, defaultLocale } from './locale.mjs';
export { panelists, renderPanel } from './panel.mjs';
export { samplingPolicy } from './policy.mjs';
export { dumps } from './pyjson.mjs';
export { PyRandom } from './pyrandom.mjs';
export { renderText } from './render.mjs';
export { meaningfulRelaxations, normalizeSeed, sampleCohort } from './sampler.mjs';

export const VERSION = '0.2.0';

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
 * options: { seed, count = 1, locale }
 * - seed: an integer as a number (safe integers only), a bigint or decimal text. Without a seed a new one is made and
 *   written to the result's "seed" — pass it back in to get the same people. In the result, a seed beyond 2**53 is
 *   kept as decimal text (cohort.seed and persona.seed) so that no digit is lost.
 * - locale: "en" or "ko". Without it, defaultLocale() decides ("en" unless the environment says Korean).
 */
export function draw(catalog, options = {}) {
  const { seed = null, count = 1, locale = null } = options;
  return sampleCohort(catalog, seed === null || seed === undefined ? newSeed() : seed,
    { policy: { cohort_size: count, locale: locale || defaultLocale() } });
}
