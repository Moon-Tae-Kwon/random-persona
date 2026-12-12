// Evaluation of applicability_rules (shared by the sampler and the constraint checker).
import { ageDimension } from './catalog.mjs';

export const NULL_LABEL = { ko: '해당 없음', en: 'Not applicable' };

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

export function ageOf(attributes, catalog) {
  const value = attributes[ageDimension(catalog)];
  if (isObject(value) && Number.isInteger(value.min)) return value.min;
  return null;
}

function selectedTags(dimensionId, attributes, catalog) {
  const value = attributes[dimensionId];
  if (typeof value !== 'string') return null;
  const option = catalog.option(value);
  return option ? option.tags : null;
}

/**
 * Are `rules` met by the attributes decided so far? Age rules are unmet while there is no age yet.
 * age: optional precomputed ageOf(attributes, catalog) — the sampler checks many options against the same attributes.
 */
export function rulesOk(rules, attributes, catalog, age = undefined) {
  if (!rules) return true;
  const hasMin = Object.hasOwn(rules, 'age_min');
  const hasMax = Object.hasOwn(rules, 'age_max');
  if (hasMin || hasMax) {
    const years = age === undefined ? ageOf(attributes, catalog) : age;
    if (hasMin && (years === null || years < rules.age_min)) return false;
    if (hasMax && (years === null || years > rules.age_max)) return false;
  }
  if (rules.requires_tags) {
    for (const [dimensionId, tags] of Object.entries(rules.requires_tags)) {
      const selected = selectedTags(dimensionId, attributes, catalog);
      if (selected === null || !tags.some((t) => selected.includes(t))) return false;
    }
  }
  if (rules.excludes_tags) {
    for (const [dimensionId, tags] of Object.entries(rules.excludes_tags)) {
      const selected = selectedTags(dimensionId, attributes, catalog);
      if (selected !== null && tags.some((t) => selected.includes(t))) return false;
    }
  }
  return true;
}

/** The band option of a range dimension that `number` falls into. */
export function rangeBand(dimensionId, number, catalog) {
  for (const option of catalog.optionsFor(dimensionId)) {
    const range = option.range;
    if (range && range.min <= number && number <= range.max) return option;
  }
  return null;
}

/** Key for exposure counts and similarity. A range value folds into the id of its band option. */
export function valueKey(dimensionId, value, catalog) {
  if (value === null || value === undefined) return null;
  if (isObject(value)) {
    const band = Number.isInteger(value.min) ? rangeBand(dimensionId, value.min, catalog) : null;
    return band ? band.option_id : `${dimensionId}:${pyStr(value.min)}-${pyStr(value.max)}`;
  }
  return value;
}

function pyStr(value) {
  return value === null || value === undefined ? 'None' : String(value);
}
