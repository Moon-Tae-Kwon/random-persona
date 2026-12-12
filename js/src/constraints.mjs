// Required-constraint checker: validates one persona independently of the sampler.
//
// On top of the data rules (applicability_rules), the child / career prohibitions are hard-coded once more, so that a
// badly edited dictionary still cannot pass "a child with a university degree or a long career".
// A dictionary that declares sampling.age_guards in manifest.json gets its declared guards instead of the defaults.
import { ageDimension } from './catalog.mjs';
import { compareStrings, pyRepr } from './pyjson.mjs';
import { ageOf, rulesOk } from './rules.mjs';

export const CONTRACT_KEYS = ['persona_id', 'seed', 'dictionary_version', 'prompt_version', 'attributes', 'prompt_attributes', 'labels'];
const PROMPT_MIN = 12;
const PROMPT_MAX = 20;
const ADULT_AGE = 19;            // below this: no tertiary education (attending or completed), university or major
const WORKING_AGE = 16;          // below this: no career, industry, job family or job role
const CAREER_START_AGE = 15;     // a career of N years (tag years:N) needs age >= 15 + N
const LONG_CAREER_MIN_AGE = 30;
const TERTIARY_DIMENSIONS = ['university', 'major', 'minor'];
const CAREER_DIMENSIONS = ['career_stage', 'industry', 'job_family', 'job_role'];

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const text = (v) => (typeof v === 'string' ? v : pyRepr(v));
const isSeed = (v) => (typeof v === 'number' && Number.isInteger(v)) || typeof v === 'bigint' || (typeof v === 'string' && /^-?\d+$/.test(v));
const DIGITS = /^\d+$/;

/** Shape of one persona (the contract of draw()["personas"] elements). A seed beyond 2**53 is decimal text. */
export function checkContract(persona) {
  const errors = [];
  const keys = Object.keys(persona).sort(compareStrings);
  const expected = [...CONTRACT_KEYS].sort(compareStrings);
  if (keys.length !== expected.length || keys.some((k, i) => k !== expected[i])) {
    return [`contract: keys ${pyRepr(keys)} != ${pyRepr(expected)}`];
  }
  if (typeof persona.persona_id !== 'string' || !persona.persona_id) errors.push('contract: persona_id must be a non-empty string');
  if (!isSeed(persona.seed)) errors.push('contract: seed must be int');
  for (const key of ['dictionary_version', 'prompt_version']) {
    if (typeof persona[key] !== 'string' || !persona[key]) errors.push(`contract: ${key} must be a non-empty string`);
  }
  const { attributes: attrs, prompt_attributes: prompt, labels } = persona;
  if (!isObject(attrs) || !isObject(labels) || !Array.isArray(prompt)) {
    return [...errors, 'contract: attributes/labels must be objects and prompt_attributes a list'];
  }
  for (const [did, value] of Object.entries(attrs)) {
    const ok = value === null || typeof value === 'string' || (
      isObject(value) && Object.keys(value).length === 2 && Number.isInteger(value.min) && Number.isInteger(value.max));
    if (!ok) errors.push(`contract: attributes.${did} must be option_id | {min,max} | null`);
  }
  if (!(PROMPT_MIN <= prompt.length && prompt.length <= PROMPT_MAX)) {
    errors.push(`contract: prompt_attributes has ${prompt.length} items, expected ${PROMPT_MIN}~${PROMPT_MAX}`);
  }
  if (new Set(prompt).size !== prompt.length) errors.push('contract: prompt_attributes has duplicates');
  for (const did of prompt) {
    if (!Object.hasOwn(attrs, did)) errors.push(`contract: prompt attribute ${did} not in attributes`);
  }
  for (const did of Object.keys(attrs)) {
    if (typeof labels[did] !== 'string' || !labels[did]) errors.push(`contract: labels.${did} missing`);
  }
  return errors;
}

/** Required-constraint violations of one persona (empty list = none). */
export function checkConstraints(persona, catalog) {
  const attrs = persona.attributes || {};
  const errors = [];
  if (persona.dictionary_version !== catalog.dictionary_version) {
    errors.push(`dictionary_version ${text(persona.dictionary_version ?? null)} != catalog ${catalog.dictionary_version}`);
  }
  const age = ageOf(attrs, catalog);
  const ageId = ageDimension(catalog);
  const ageDim = catalog.hasDimension(ageId) ? catalog.dimension(ageId) : null;
  if (ageDim) errors.push(...rangeErrors(ageId, attrs[ageId], ageDim));

  for (const dim of catalog.activeDimensions()) {
    const did = dim.dimension_id;
    if (!Object.hasOwn(attrs, did)) {
      errors.push(`${did}: attribute missing`);
      continue;
    }
    const value = attrs[did];
    if (dim.value_type === 'range') {
      if (did !== ageId) errors.push(...rangeErrors(did, value, dim));     // the age dimension was checked above
      continue;
    }
    const applicable = rulesOk(dim.applicability_rules, attrs, catalog);
    if (value === null || value === undefined) {
      if (!dim.nullable) errors.push(`${did}: null on a non-nullable dimension`);
      continue;
    }
    if (!applicable) errors.push(`${did}: dimension not applicable but has value ${text(value)}`);
    const option = typeof value === 'string' ? catalog.option(value) : null;
    if (option === null || option.dimension_id !== did) {
      errors.push(`${did}: unknown option ${text(value)}`);
      continue;
    }
    if (!option.active) errors.push(`${did}: inactive option ${value}`);
    if (catalog.isGroupNode(value)) errors.push(`${did}: group node ${value} is not selectable`);
    if (!rulesOk(option.applicability_rules, attrs, catalog)) errors.push(`${did}: option ${value} violates its applicability_rules`);
    if (dim.parent_dimension && option.parent_id !== (attrs[dim.parent_dimension] ?? null)) {
      errors.push(`${did}: parent ${text(option.parent_id)} != selected ${dim.parent_dimension}=${text(attrs[dim.parent_dimension] ?? null)}`);
    }
  }
  for (const did of Object.keys(attrs)) {
    if (!catalog.hasDimension(did)) errors.push(`${did}: not a dictionary dimension`);
  }
  errors.push(...hardGuards(attrs, age, catalog));
  return errors;
}

/** A range value is {min,max} with min == max, inside the range of its dimension. */
function rangeErrors(dimensionId, value, dim) {
  const number = isObject(value) && Number.isInteger(value.min) ? value.min : null;
  if (number === null || value.min !== value.max) return [`${dimensionId}: must be {min,max} with min == max`];
  if (!(dim.range.min <= number && number <= dim.range.max)) return [`${dimensionId}: ${number} outside ${pyRepr(dim.range)}`];
  return [];
}

function tagsOf(attrs, dimensionId, catalog) {
  const value = attrs[dimensionId];
  const option = typeof value === 'string' ? catalog.option(value) : null;
  return option ? option.tags : [];
}

const present = (attrs, did) => attrs[did] !== null && attrs[did] !== undefined;

function hardGuards(attrs, age, catalog) {
  if (age === null) return [];
  const declared = catalog.sampling.age_guards;
  if (declared !== undefined && declared !== null) return declaredGuards(declared, attrs, age, catalog);
  const errors = [];
  const edu = tagsOf(attrs, 'education_stage', catalog);
  if (age < ADULT_AGE) {
    if (edu.includes('tertiary') || edu.includes('tertiary_completed')) errors.push(`guard: age ${age} with tertiary education stage`);
    for (const did of TERTIARY_DIMENSIONS) {
      if (present(attrs, did)) errors.push(`guard: age ${age} with ${did}=${text(attrs[did])}`);
    }
  }
  if (age < WORKING_AGE) {
    for (const did of CAREER_DIMENSIONS) {
      if (present(attrs, did)) errors.push(`guard: age ${age} with ${did}=${text(attrs[did])}`);
    }
  }
  const career = [...new Set(tagsOf(attrs, 'career_stage', catalog))];
  // Python iterates a set here, so the order of these messages is not fixed there; here it is the order of the option's tags.
  for (const tag of career) {
    if (tag.startsWith('years:') && DIGITS.test(tag.slice(6)) && age < CAREER_START_AGE + Number(tag.slice(6))) {
      errors.push(`guard: age ${age} with career of ${tag.slice(6)}+ years`);
    }
  }
  if (career.includes('long_career') && age < LONG_CAREER_MIN_AGE) errors.push(`guard: age ${age} with long career`);
  return errors;
}

/** Violations of the age guards the dictionary declares (sampling.age_guards). Always empty when it declares none. */
export function declaredGuardErrors(attrs, catalog) {
  const declared = catalog.sampling.age_guards;
  if (declared === undefined || declared === null) return [];
  const age = ageOf(attrs, catalog);
  return age === null ? [] : declaredGuards(declared, attrs, age, catalog);
}

/**
 * Age guards declared by the dictionary. One entry is about one dimension and has one of three forms:
 *   {dimension, min_age}                 below min_age the dimension must be "not applicable"
 *   {dimension, min_age, tags}           below min_age no option of the dimension carrying one of these tags
 *   {dimension, years_tag_start_age}     a years:N tag of the selected option needs age >= years_tag_start_age + N
 */
function declaredGuards(guards, attrs, age, catalog) {
  const errors = [];
  for (const guard of guards) {
    const did = guard.dimension;
    if (Object.hasOwn(guard, 'years_tag_start_age')) {
      for (const tag of [...new Set(tagsOf(attrs, did, catalog))].sort(compareStrings)) {
        if (tag.startsWith('years:') && DIGITS.test(tag.slice(6)) && age < guard.years_tag_start_age + Number(tag.slice(6))) {
          errors.push(`guard: age ${age} with ${did} of ${tag.slice(6)}+ years`);
        }
      }
    } else if (age < guard.min_age) {
      if (!Object.hasOwn(guard, 'tags')) {
        if (present(attrs, did)) errors.push(`guard: age ${age} with ${did}=${text(attrs[did])}`);
      } else {
        const tags = tagsOf(attrs, did, catalog);
        for (const tag of guard.tags) {
          if (tags.includes(tag)) errors.push(`guard: age ${age} with ${did} tag ${tag}`);
        }
      }
    }
  }
  return errors;
}
