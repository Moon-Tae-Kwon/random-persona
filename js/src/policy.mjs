// Sampling policy (all of it is configuration; 60/30/10 are the initial mode weights).
import { compareStrings, pyRepr } from './pyjson.mjs';
import { ValueError } from './errors.mjs';

export const MODES = ['under_explored', 'uniform', 'revisit'];
export const DIVERSITY_AXES = {   // axis name -> dimension
  country: 'country', age_band: 'age', job_family: 'job_family', thinking_style: 'thinking_style',
};
// Axes added to the four defaults when the dictionary declares none — measured only if the dictionary has the dimension.
export const EXTENDED_DIVERSITY_AXES = {
  world_region: 'world_region', upbringing: 'upbringing_settlement',
  occupation_group: 'main_occupation_group', ethnocultural: 'ethnocultural_background',
};
// Combination signature: personas with the same values in these dimensions count as "the same combination".
// Used only when the dictionary has at least two of them.
export const SIGNATURE_DIMENSIONS = ['world_region', 'generation', 'main_occupation_group', 'upbringing_settlement'];
export const WIDE_COHORT = 8;     // from this many personas the default diversity bar is 5 axes x 5 distinct values (below: 3 x 3)

const DEFAULTS = () => ({
  mode_weights: { under_explored: 0.6, uniform: 0.3, revisit: 0.1 },
  cohort_size: 5,
  history_window_days: 30,
  exposure_alpha: 1.0,              // under-explored weight = 1 / (1 + exposure count) ** alpha
  similarity_threshold: 0.5,        // candidates at least this similar (Jaccard) to a recent combination are pushed back
  candidates_per_slot: 6,
  min_axes: null,                   // minimum number of satisfied axes (default depends on cohort_size)
  min_distinct: null,               // distinct values an axis needs to count as diverse (default depends on cohort_size)
  max_cohort_attempts: 4,
  max_persona_attempts: 50,
  prompt_min: 12,
  prompt_max: 20,
  language_country_affinity: 0.7,   // probability of picking a language the country's lang: tags point to
  locale: 'ko',
});

/** Build a policy object (same field names as Python's SamplingPolicy; unknown fields are rejected). */
export function samplingPolicy(overrides = {}) {
  const policy = DEFAULTS();
  const unknownFields = Object.keys(overrides).filter((k) => !Object.hasOwn(policy, k)).sort(compareStrings);
  if (unknownFields.length) throw new ValueError(`unknown policy field(s): ${pyRepr(unknownFields)}`);
  for (const [key, value] of Object.entries(overrides)) {
    if (value !== undefined) policy[key] = key === 'mode_weights' ? { ...value } : value;
  }
  const wide = policy.cohort_size >= WIDE_COHORT;
  if (policy.min_axes === null) policy.min_axes = wide ? 5 : 3;
  if (policy.min_distinct === null) policy.min_distinct = wide ? 5 : 3;
  const unknown = Object.keys(policy.mode_weights).filter((m) => !MODES.includes(m)).sort(compareStrings);
  if (unknown.length) throw new ValueError(`unknown sampling mode(s): ${pyRepr(unknown)}`);
  const weights = Object.values(policy.mode_weights);
  if (weights.some((w) => w < 0) || !(weights.reduce((a, b) => a + b, 0) > 0)) {
    throw new ValueError('mode_weights must be non-negative and sum to > 0');
  }
  if (!(policy.prompt_min >= 1 && policy.prompt_min <= policy.prompt_max)) throw new ValueError('prompt_min/prompt_max out of order');
  if (!Number.isInteger(policy.cohort_size) || !Number.isInteger(policy.candidates_per_slot)
      || policy.cohort_size < 1 || policy.candidates_per_slot < 1) {
    throw new ValueError('cohort_size and candidates_per_slot must be >= 1');
  }
  return policy;
}
