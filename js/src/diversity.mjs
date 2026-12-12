// Combination signatures and cohort diversity metrics.
//
// - Signature = the values of policy.SIGNATURE_DIMENSIONS. The sampler prefers candidates whose signature has not
//   appeared in the same cohort or in the recent window. Dictionaries with fewer than two of those dimensions have
//   no signature (null) and are sampled as before.
// - cohortMetrics(): how spread out the drawn cohort actually is — a measurement of the result, not a promise.
// No model call, no randomness.
import { featureKey, featureSet, jaccard, maxSimilarity } from './history.mjs';
import { SIGNATURE_DIMENSIONS } from './policy.mjs';
import { round4 } from './pyjson.mjs';
import { valueKey } from './rules.mjs';

export const METRICS_VERSION = 'cohort-diversity/1';

export function signatureDimensions(catalog) {
  if (catalog._signatureDims === undefined) {
    const present = SIGNATURE_DIMENSIONS.filter((d) => catalog.hasDimension(d));
    catalog._signatureDims = present.length >= 2 ? present : [];
  }
  return catalog._signatureDims;
}

/** Signature of one persona as a list of value keys; null when the dictionary has no signature. */
export function signatureOf(attributes, catalog) {
  const dims = signatureDimensions(catalog);
  if (!dims.length) return null;
  const attrs = attributes || {};
  return dims.map((d) => valueKey(d, attrs[d], catalog));
}

/** Signature as one comparable string (for Set membership); null when there is no signature. */
export function signatureKey(attributes, catalog) {
  const signature = signatureOf(attributes, catalog);
  return signature === null ? null : JSON.stringify(signature);
}

/** Cohort metrics; null for a dictionary without signatures. recent = history.recentPersonas(), diversity = evaluateDiversity(). */
export function cohortMetrics(attributeSets, catalog, recent, diversity) {
  const dims = signatureDimensions(catalog);
  if (!dims.length) return null;
  const features = attributeSets.map((a) => featureSet(a, catalog));
  const pairs = [];
  for (let i = 0; i < features.length; i += 1) {
    for (let j = i + 1; j < features.length; j += 1) pairs.push(jaccard(features[i], features[j]));
  }
  const recentFeatures = recent.map((p) => featureSet(p.attributes, catalog));
  const signatures = attributeSets.map((a) => signatureOf(a, catalog));
  const signatureKeys = signatures.map((s) => JSON.stringify(s));
  const seenBefore = new Set(recent.map((p) => signatureKey(p.attributes, catalog)).filter((s) => s !== null));
  const collect = (sets) => {
    const all = new Set();
    for (const set of sets) for (const [did, key] of set) all.add(featureKey(did, key));
    return all;
  };
  const exposed = collect(recentFeatures);
  const cohortExposed = collect(features);
  let fresh = 0;
  for (const k of cohortExposed) if (!exposed.has(k)) fresh += 1;
  const union = exposed.size + fresh;
  let totalOptions = 0;
  for (const d of catalog.activeDimensions()) {
    totalOptions += d.value_type === 'range'
      ? catalog.optionsFor(d.dimension_id).filter((o) => o.range).length
      : catalog.selectableOptions(d.dimension_id).length;
  }
  const axes = diversity.axes || {};
  const sum = pairs.reduce((a, b) => a + b, 0);
  return {
    metrics_version: METRICS_VERSION,
    cohort_size: attributeSets.length,
    signature_dimensions: [...dims],
    signatures,
    // are the signatures distinct inside the cohort · how many personas repeat a signature of the recent window
    distinct_signatures: new Set(signatureKeys).size,
    signature_unique_in_cohort: new Set(signatureKeys).size === signatureKeys.length,
    signature_repeats_in_window: signatureKeys.filter((s) => seenBefore.has(s)).length,
    window_personas: recent.length,
    window_distinct_signatures: seenBefore.size,
    // distinct values per axis (same numbers as evaluateDiversity)
    axes_distinct: Object.fromEntries(Object.entries(axes).map(([axis, a]) => [axis, a.distinct])),
    axes_satisfied: diversity.satisfied_axes ?? null,
    axes_required: diversity.required_axes ?? null,
    // attribute overlap (Jaccard) between pairs of personas in the cohort: mean and max — lower means more different
    pairwise_jaccard_mean: pairs.length ? round4(sum / pairs.length) : null,
    pairwise_jaccard_max: pairs.length ? round4(pairs.reduce((a, b) => Math.max(a, b))) : null,
    // the closest any persona of the cohort comes to a persona of the recent window
    max_similarity_to_window: recentFeatures.length
      ? round4(features.reduce((best, f) => Math.max(best, maxSimilarity(f, recentFeatures)), 0)) : null,
    // option exposure: options this cohort showed for the first time · share of options shown by window + cohort
    new_options_exposed: fresh,
    options_exposed_in_window: union,
    options_total: totalOptions,
    option_coverage: totalOptions ? round4(union / totalOptions) : null,
  };
}
