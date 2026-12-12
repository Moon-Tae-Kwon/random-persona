// Combination + diversity engine: a reproducible sampler of N personas from seed + dictionary version.
//
// - One random generator only: PyRandom(`${seed}:${dictionary_version}`) — the same stream as Python's
//   random.Random(f"{seed}:{dictionary_version}"). No wall clock, no global randomness.
// - Conditional sampling: dimensions are filled in sampling_order (age -> education -> university/major -> job -> ...);
//   applicability_rules and parent_id are filtered by the attributes decided so far. Not applicable = null.
// - It does not model real population distributions. Weights only serve "draw less-seen combinations more often".
//
// Every step here consumes random numbers in the same order as random_persona/sampler.py; keep the two in step.
import { createHash } from 'node:crypto';

import { checkText } from './blocklist.mjs';
import { afterFirstDot } from './catalog.mjs';
import { checkConstraints, declaredGuardErrors } from './constraints.mjs';
import { cohortMetrics, signatureKey } from './diversity.mjs';
import { SamplingError } from './errors.mjs';
import { addExposure, exposureCounts, featureKey, featureSet, maxSimilarity, recentPersonas } from './history.mjs';
import { DIVERSITY_AXES, EXTENDED_DIVERSITY_AXES, MODES, samplingPolicy } from './policy.mjs';
import { DISCLAIMER, PROMPT_RULES, PROMPT_VERSION } from './prompt_rules.mjs';
import { compareStrings, dumps, pyRepr, round4 } from './pyjson.mjs';
import { PyRandom } from './pyrandom.mjs';
import { NULL_LABEL, ageOf, rulesOk, valueKey } from './rules.mjs';

// Used when the dictionary does not declare sampling.tag_affinity: language follows the country's lang: tags.
const TAG_AFFINITY = [{ dimension: 'language', follows: 'country', tag_prefix: 'lang:' }];
const RANGE_FORMAT = { ko: '{value}세', en: '{value} years old' };   // for range dimensions without value_format_by_locale

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

/**
 * Normalise a seed. Accepts an integer number (safe integers only), a bigint, or decimal text.
 * Returns { text, value }: the exact decimal text (what the generator and the persona ids are built from) and the
 * value stored in results — a number when it is a safe integer, otherwise the decimal text.
 */
export function normalizeSeed(seed) {
  let big;
  if (typeof seed === 'bigint') {
    big = seed;
  } else if (typeof seed === 'number') {
    if (!Number.isInteger(seed)) throw new TypeError('seed must be int');
    if (!Number.isSafeInteger(seed)) {
      throw new RangeError('seed is beyond the safe integer range of a JavaScript number; pass it as a bigint or as decimal text');
    }
    big = BigInt(seed);
  } else if (typeof seed === 'string' && /^\s*[+-]?\d+(_\d+)*\s*$/.test(seed)) {
    big = BigInt(seed.trim().replace(/_/g, '').replace(/^\+/, ''));
  } else {
    throw new TypeError('seed must be int');
  }
  const text = big.toString();
  const safe = big >= BigInt(Number.MIN_SAFE_INTEGER) && big <= BigInt(Number.MAX_SAFE_INTEGER);
  return { text, value: safe ? Number(big) : text };
}

/**
 * Draw one cohort of personas.
 *
 * Returns { seed, dictionary_version, prompt_version, personas: [...], sampling: [...per-persona metadata],
 *           diversity, relaxations, cohort_attempts, history_considered, policy, disclaimer, prompt_rules,
 *           diversity_metrics? }
 * options: { history, policy (plain object with SamplingPolicy field names), now, promptVersion }
 */
export function sampleCohort(catalog, seed, options = {}) {
  const { history = null, now = null, promptVersion = PROMPT_VERSION } = options;
  const { text: seedText, value: seedValue } = normalizeSeed(seed);
  const policy = samplingPolicy(options.policy || {});
  const rng = new PyRandom(`${seedText}:${catalog.dictionary_version}`);
  const recent = recentPersonas(history, now, policy.history_window_days);
  const recentFeatures = recent.map((p) => featureSet(p.attributes, catalog));
  const baseExposure = exposureCounts(recent, catalog);
  // Signatures already seen in the recent window — new personas prefer candidates that do not repeat them.
  const recentSignatures = new Set(recent.map((p) => signatureKey(p.attributes, catalog)).filter((s) => s !== null));
  const hasHistory = Array.isArray(history) ? history.length > 0 : Boolean(history);

  let best = null;
  let bestScore = null;
  let attempts = 0;
  for (attempts = 1; attempts <= policy.max_cohort_attempts; attempts += 1) {
    const drafts = drawCohort(catalog, rng, policy, recent, recentFeatures, baseExposure, hasHistory, recentSignatures);
    const diversity = evaluateDiversity(drafts.map((d) => d.attributes), catalog, policy.min_axes, policy.min_distinct);
    const violations = drafts.reduce((n, d) => n + declaredGuardErrors(d.attributes, catalog).length, 0);
    const score = [violations, violations ? 0 : -diversity.satisfied_axes];
    if (bestScore === null || score[0] < bestScore[0] || (score[0] === bestScore[0] && score[1] < bestScore[1])) {
      best = [drafts, diversity];
      bestScore = score;
    }
    if (diversity.met && !violations) break;
  }
  if (attempts > policy.max_cohort_attempts) attempts = policy.max_cohort_attempts;
  if (best === null) throw new SamplingError('max_cohort_attempts must be >= 1');
  const [drafts, diversity] = best;
  const relaxations = [];
  // With fewer personas than min_distinct the criterion can never be met, so it is not recorded.
  if (!diversity.met && drafts.length >= policy.min_distinct) {
    relaxations.push(relaxDiversity(drafts, diversity, catalog, policy, attempts));
  }

  const personas = [];
  const sampling = [];
  drafts.forEach((draft, index) => {
    const persona = finalize(catalog, rng, policy, seedText, seedValue, index, draft.attributes, promptVersion);
    personas.push(persona);
    const meta = {
      persona_id: persona.persona_id, index, mode: draft.mode,
      requested_mode: draft.requested_mode, revisit_of: draft.revisit_of ?? null,
      max_similarity_to_recent: round4(draft.similarity),
      candidates_considered: draft.candidates, suppressed_as_similar: draft.suppressed,
    };
    // Only for dictionaries with signatures: did this persona's combination repeat one of the window or the cohort?
    if (Object.hasOwn(draft, 'signature_repeat')) meta.signature_repeat = draft.signature_repeat;
    sampling.push(meta);
    for (const note of draft.notes) relaxations.push({ ...note, persona_id: persona.persona_id });
  });
  const metrics = cohortMetrics(personas.map((p) => p.attributes), catalog, recent, diversity);
  const cohort = {
    seed: seedValue, dictionary_version: catalog.dictionary_version, prompt_version: promptVersion,
    personas, sampling, diversity, relaxations,
    cohort_attempts: attempts, history_considered: recent.length,
    policy, disclaimer: DISCLAIMER, prompt_rules: [...PROMPT_RULES],
  };
  if (metrics) cohort.diversity_metrics = metrics;    // only for dictionaries with signatures
  return cohort;
}

/**
 * cohort.relaxations without the records for criteria that could never be met (the cohort is not modified).
 *
 * draw() / sampleCohort() no longer write those two records, so for a fresh result this is relaxations as it is.
 * Use it to filter stored results made by an earlier version or by another sampler.
 * - diversity_axes: with fewer personas than min_distinct, no amount of redrawing can meet it.
 * - prompt_attributes_min: only arises when the dictionary has fewer active dimensions than the minimum.
 */
export function meaningfulRelaxations(cohort) {
  const tooFewPeople = cohort.personas.length < cohort.policy.min_distinct;
  return cohort.relaxations.filter(
    (r) => r.constraint !== 'prompt_attributes_min' && !(r.constraint === 'diversity_axes' && tooFewPeople));
}

/** Diversity axes (axis name -> dimension id): what the dictionary declares in sampling.diversity_axes, else the defaults. */
export function diversityAxes(catalog) {
  if (catalog._diversityAxes === undefined) {
    const declared = catalog.sampling.diversity_axes;
    let axes;
    if (declared !== undefined && declared !== null) {
      axes = Object.fromEntries(declared.map((d) => [d, d]));
    } else {
      axes = { ...DIVERSITY_AXES };
      for (const [axis, d] of Object.entries(EXTENDED_DIVERSITY_AXES)) if (catalog.hasDimension(d)) axes[axis] = d;
    }
    catalog._diversityAxes = axes;
  }
  return catalog._diversityAxes;
}

// ---- drawing a cohort ---------------------------------------------------------
function drawCohort(catalog, rng, policy, recent, recentFeatures, baseExposure, hasHistory, recentSignatures) {
  const chosen = [];
  const exposure = new Map(baseExposure);
  const modes = MODES.filter((m) => (policy.mode_weights[m] ?? 0) > 0);
  const weights = modes.map((m) => policy.mode_weights[m]);
  const usedRevisits = new Set();
  for (let slot = 0; slot < policy.cohort_size; slot += 1) {
    const requested = rng.choice1(modes, weights);
    const notes = [];
    let draft = null;
    if (requested === 'revisit') {
      draft = revisit(catalog, rng, recent, usedRevisits);
      if (draft === null && hasHistory) {
        notes.push({ constraint: 'revisit', reason: '재방문할 유효한 최근 조합이 없어 균등 무작위로 대체' });
      }
    }
    if (draft === null) {
      const mode = requested === 'revisit' ? 'uniform' : requested;
      draft = bestCandidate(catalog, rng, policy, mode, exposure, recentFeatures, chosen, recentSignatures);
    }
    const guardErrors = declaredGuardErrors(draft.attributes, catalog);
    if (guardErrors.length) {     // still violated after redrawing: never pass silently
      notes.push({
        constraint: 'age_guards', violations: guardErrors, attempts: policy.max_persona_attempts,
        reason: `${policy.max_persona_attempts}회 다시 뽑아도 사전이 선언한 나이 안전장치(sampling.age_guards)를 지키는 조합을 얻지 못함`,
      });
    }
    draft.requested_mode = requested;
    draft.notes = notes;
    const signature = signatureKey(draft.attributes, catalog);
    if (signature !== null) {
      const used = recentSignatures.has(signature)
        || chosen.some((c) => signatureKey(c.attributes, catalog) === signature);
      draft.signature_repeat = used && draft.mode !== 'revisit';
    }
    chosen.push(draft);
    addExposure(exposure, featureSet(draft.attributes, catalog));
  }
  return chosen;
}

function revisit(catalog, rng, recent, used) {
  const order = [];
  for (let i = 0; i < recent.length; i += 1) if (!used.has(i)) order.push(i);
  rng.shuffle(order);
  for (const i of order) {
    const attrs = recent[i].attributes;
    const probe = { attributes: attrs, dictionary_version: catalog.dictionary_version };
    if (!checkConstraints(probe, catalog).length) {     // only combinations still valid in this dictionary version
      used.add(i);
      return {
        attributes: JSON.parse(JSON.stringify(attrs)), mode: 'revisit', revisit_of: recent[i].persona_id ?? null,
        similarity: 1.0, candidates: 1, suppressed: 0,
      };
    }
  }
  return null;
}

function bestCandidate(catalog, rng, policy, mode, exposure, recentFeatures, chosen, recentSignatures) {
  const chosenAttrs = chosen.map((c) => c.attributes);
  const others = recentFeatures.concat(chosenAttrs.map((a) => featureSet(a, catalog)));
  const usedSignatures = new Set(recentSignatures);
  for (const a of chosenAttrs) {
    const s = signatureKey(a, catalog);
    if (s !== null) usedSignatures.add(s);
  }
  const requiredGain = Math.min(policy.min_axes, Object.keys(diversityAxes(catalog)).length);
  const scored = [];
  for (let order = 0; order < policy.candidates_per_slot; order += 1) {
    const attrs = drawPersona(catalog, rng, policy, mode, exposure);
    const similarity = maxSimilarity(featureSet(attrs, catalog), others);
    const gain = diversityGain(attrs, chosenAttrs, catalog);
    // Not "maximise a score" but "the first candidate that clears the bar": maximising would systematically push
    // back combinations with few axis values (children, students with no job family) — the diversity device must
    // not create a bias. Guard violations take priority; ties among violating candidates keep draw order.
    const violations = declaredGuardErrors(attrs, catalog).length;
    // A candidate whose signature was already used goes back (after the guards) — always false without signatures.
    const repeat = usedSignatures.size && !violations ? usedSignatures.has(signatureKey(attrs, catalog)) : false;
    scored.push({
      key: [violations, Number(repeat), Number(violations ? false : similarity >= policy.similarity_threshold),
        Number(violations ? false : gain < requiredGain), order],
      similarity, attrs,
    });
  }
  scored.sort((a, b) => {
    for (let i = 0; i < 5; i += 1) if (a.key[i] !== b.key[i]) return a.key[i] - b.key[i];
    return 0;
  });
  const { similarity, attrs } = scored[0];
  const similar = scored.filter((s) => s.similarity >= policy.similarity_threshold).length;
  return {
    attributes: attrs, mode, similarity, candidates: scored.length,
    suppressed: similar - Number(similarity >= policy.similarity_threshold),
  };
}

function diversityGain(attrs, chosenAttrs, catalog) {
  let gain = 0;
  for (const dimensionId of Object.values(diversityAxes(catalog))) {
    const key = valueKey(dimensionId, attrs[dimensionId], catalog);
    if (key !== null && chosenAttrs.every((c) => valueKey(dimensionId, c[dimensionId], catalog) !== key)) gain += 1;
  }
  return gain;
}

// ---- drawing one persona ------------------------------------------------------
function drawPersona(catalog, rng, policy, mode, exposure) {
  let lastError = null;
  let guardBreaking = null;
  let fewestViolations = null;
  for (let attempt = 0; attempt < policy.max_persona_attempts; attempt += 1) {
    let attrs;
    try {
      attrs = drawOnce(catalog, rng, policy, mode, exposure);
    } catch (error) {
      if (!(error instanceof SamplingError)) throw error;
      lastError = error;
      continue;
    }
    const violations = declaredGuardErrors(attrs, catalog).length;
    if (!violations) return attrs;     // a dictionary without declared guards always ends here
    if (fewestViolations === null || violations < fewestViolations) {
      guardBreaking = attrs;
      fewestViolations = violations;
    }
  }
  if (guardBreaking !== null) return guardBreaking;     // limit reached — drawCohort records it in relaxations
  throw new SamplingError(
    `could not satisfy required constraints in ${policy.max_persona_attempts} attempts: ${lastError ? lastError.message : 'None'}`);
}

function pick(rng, options, mode, exposure, alpha) {
  if (mode === 'under_explored') {
    const weights = new Array(options.length);
    for (let i = 0; i < options.length; i += 1) {
      const o = options[i];
      const seen = exposure.size ? (exposure.get(featureKey(o.dimension_id, o.option_id)) || 0) : 0;
      // Python: 1.0 / (1 + seen) ** alpha. With the default alpha of 1.0 the power is exact on both sides.
      weights[i] = 1 / (alpha === 1 ? 1 + seen : (1 + seen) ** alpha);
    }
    return rng.choice1(options, weights);
  }
  return options[rng.randrange(options.length)];
}

/**
 * The candidates that pass their applicability_rules — in the same order. Only the number of rule evaluations is
 * reduced: inside one dimension the same rule text repeats on many options and the attributes do not change while one
 * dimension is being picked, so equal rule texts are evaluated once.
 */
function applicable(candidates, attrs, catalog, age, dimensionId = null) {
  if (dimensionId !== null) {
    let groups = catalog._ruleGroups.get(dimensionId);
    if (groups === undefined) {
      const byRule = new Map();
      for (const o of candidates) {
        if (Object.keys(o.applicability_rules).length) {
          const key = dumps(o.applicability_rules, { sortKeys: true });
          if (!byRule.has(key)) byRule.set(key, [o.applicability_rules, new Set()]);
          byRule.get(key)[1].add(o.option_id);
        }
      }
      groups = [...byRule.values()];
      catalog._ruleGroups.set(dimensionId, groups);
    }
    let blocked = null;
    for (const [rules, ids] of groups) {
      if (!rulesOk(rules, attrs, catalog, age)) {
        if (blocked === null) blocked = new Set();
        for (const id of ids) blocked.add(id);
      }
    }
    return blocked === null ? candidates : candidates.filter((o) => !blocked.has(o.option_id));
  }
  const keys = catalog._ruleKeys;      // parent-filtered lists (small): one rule text per option, equal texts evaluated once
  const verdicts = new Map();
  const kept = [];
  for (const o of candidates) {
    const rules = o.applicability_rules;
    if (!Object.keys(rules).length) {
      kept.push(o);
      continue;
    }
    let key = keys.get(o.option_id);
    if (key === undefined) {
      key = dumps(rules, { sortKeys: true });
      keys.set(o.option_id, key);
    }
    let ok = verdicts.get(key);
    if (ok === undefined) {
      ok = rulesOk(rules, attrs, catalog, age);
      verdicts.set(key, ok);
    }
    if (ok) kept.push(o);
  }
  return kept;
}

function drawOnce(catalog, rng, policy, mode, exposure) {
  const attrs = {};
  const sampling = catalog.sampling;
  const affinities = Object.hasOwn(sampling, 'tag_affinity') ? sampling.tag_affinity : TAG_AFFINITY;
  for (const dim of catalog.activeDimensions()) {
    const did = dim.dimension_id;
    if (dim.value_type === 'range') {
      const bands = catalog.optionsFor(did).filter((o) => o.range);
      if (!bands.length) throw new SamplingError(`${did}: no active range band`);
      const band = pick(rng, bands, mode, exposure, policy.exposure_alpha);
      const value = rng.randint(band.range.min, band.range.max);
      attrs[did] = { min: value, max: value };
      continue;
    }
    attrs[did] = null;
    if (!rulesOk(dim.applicability_rules, attrs, catalog)) {
      if (!dim.nullable) throw new SamplingError(`${did}: not applicable but non-nullable`);
      continue;
    }
    let candidates = catalog.selectableOptions(did);
    if (dim.parent_dimension) {
      const parent = attrs[dim.parent_dimension] ?? null;
      candidates = candidates.filter((o) => parent !== null && o.parent_id === parent);
    }
    const age = ageOf(attrs, catalog);     // attrs does not change while the candidates are filtered
    candidates = applicable(candidates, attrs, catalog, age, dim.parent_dimension ? null : did);
    if (!candidates.length) {
      if (!dim.nullable) throw new SamplingError(`${did}: no applicable option`);
      continue;
    }
    if (dim.nullable && (dim.null_weight ?? 0) > 0 && rng.random() < dim.null_weight) continue;
    const affinity = affinities.find((a) => a.dimension === did);
    if (affinity) candidates = affinityCandidates(affinity, catalog, rng, policy, attrs, candidates);
    attrs[did] = pick(rng, candidates, mode, exposure, policy.exposure_alpha).option_id;
  }
  return attrs;
}

/**
 * Prefer — with a probability, not as a fixed mapping — the options that the tags of an earlier dimension (follows)
 * point to. Default: the country's tag lang:ko -> language.ko. A tag matches when its text after tag_prefix equals
 * the option id's text after the first dot.
 */
function affinityCandidates(affinity, catalog, rng, policy, attrs, candidates) {
  const followedId = attrs[affinity.follows];
  const followed = typeof followedId === 'string' ? catalog.option(followedId) : null;
  const prefix = affinity.tag_prefix;
  const codes = new Set();
  for (const t of (followed ? followed.tags : [])) if (t.startsWith(prefix)) codes.add(t.slice(prefix.length));
  const local = candidates.filter((o) => codes.has(afterFirstDot(o.option_id)));
  if (local.length && rng.random() < policy.language_country_affinity) return local;
  return candidates;
}

// ---- diversity ----------------------------------------------------------------
export function evaluateDiversity(attributeSets, catalog, minAxes = 3, minDistinct = 3) {
  const axes = {};
  const declared = diversityAxes(catalog);
  for (const [axis, dimensionId] of Object.entries(declared)) {
    const values = attributeSets.map((a) => valueKey(dimensionId, a[dimensionId], catalog));
    const distinct = new Set(values.filter((v) => v !== null)).size;
    axes[axis] = { dimension_id: dimensionId, values, distinct, satisfied: distinct >= minDistinct };
  }
  const satisfied = Object.values(axes).filter((a) => a.satisfied).length;
  const required = Math.min(minAxes, Object.keys(declared).length);     // never ask for more axes than are measured
  return { axes, satisfied_axes: satisfied, required_axes: required, min_distinct: minDistinct, met: satisfied >= required };
}

/** Diversity bar missed: lower it step by step and record how far it is met (the result is kept, not thrown away). */
function relaxDiversity(drafts, diversity, catalog, policy, attempts) {
  const attributeSets = drafts.map((d) => d.attributes);
  let relaxedTo = null;
  const minAxes = diversity.required_axes;
  for (let minDistinct = policy.min_distinct - 1; minDistinct > 0; minDistinct -= 1) {
    if (evaluateDiversity(attributeSets, catalog, minAxes, minDistinct).met) {
      relaxedTo = { min_axes: minAxes, min_distinct: minDistinct };
      break;
    }
  }
  if (relaxedTo === null) relaxedTo = { min_axes: diversity.satisfied_axes, min_distinct: policy.min_distinct };
  const unmet = {};
  for (const [axis, a] of Object.entries(diversity.axes)) if (!a.satisfied) unmet[axis] = a.distinct;
  return {
    constraint: 'diversity_axes',
    required: { min_axes: minAxes, min_distinct: policy.min_distinct },
    achieved: { satisfied_axes: diversity.satisfied_axes, unmet_axes: unmet },
    relaxed_to: relaxedTo, cohort_attempts: attempts,
    reason: `${attempts}회 재추출에도 ${minAxes}개 축에서 서로 다른 값 ${policy.min_distinct}개를 확보하지 못함`
      + '(사전 선택지 부족·재방문·null 속성 등)',
  };
}

// ---- finishing into the contract shape ------------------------------------------
function finalize(catalog, rng, policy, seedText, seedValue, index, attrs, promptVersion) {
  const labels = {};
  for (const [did, value] of Object.entries(attrs)) labels[did] = labelFor(catalog, did, value, policy.locale);
  for (const [did, text] of Object.entries(labels)) {
    const hits = checkText(text, catalog.blocklist);
    if (hits.length) throw new SamplingError(`blocklist hit in label ${did}: ${pyRepr(hits)}`);
  }
  const promptAttributes = selectPromptAttributes(catalog, rng, policy, attrs);
  // Python: json.dumps([seed, dictionary_version, index, attrs], sort_keys=True, ensure_ascii=False)
  const identity = `[${seedText}, ${dumps(catalog.dictionary_version)}, ${index}, ${dumps(attrs, { sortKeys: true })}]`;
  const digest = createHash('sha256').update(identity, 'utf8').digest('hex');
  return {
    persona_id: `p_${digest.slice(0, 16)}`, seed: seedValue, dictionary_version: catalog.dictionary_version,
    prompt_version: promptVersion, attributes: attrs, prompt_attributes: promptAttributes, labels,
  };
}

export function labelFor(catalog, dimensionId, value, locale = 'ko') {
  if (value === null || value === undefined) return NULL_LABEL[locale] ?? NULL_LABEL.en;
  if (isObject(value)) {
    const declared = catalog.hasDimension(dimensionId) ? catalog.dimension(dimensionId).value_format_by_locale : null;
    const formats = declared && Object.keys(declared).length ? declared : RANGE_FORMAT;
    const text = value.min === value.max ? String(value.min) : `${value.min}${locale === 'ko' ? '~' : '-'}${value.max}`;
    return (formats[locale] || formats.en).split('{value}').join(text);
  }
  const labels = catalog.option(value).labels_by_locale;
  return labels[locale] || labels.en;
}

function selectPromptAttributes(catalog, rng, policy, attrs) {
  const dims = catalog.activeDimensions().filter((d) => Object.hasOwn(attrs, d.dimension_id));
  const present = dims.filter((d) => attrs[d.dimension_id] !== null);
  const absent = dims.filter((d) => attrs[d.dimension_id] === null);
  const target = rng.randint(policy.prompt_min, policy.prompt_max);
  const picked = [];
  for (const priority of [1, 2, 3]) {
    const tier = present.filter((d) => d.prompt_priority === priority);
    rng.shuffle(tier);
    picked.push(...tier.slice(0, Math.max(0, target - picked.length)));
  }
  if (picked.length < policy.prompt_min) {     // too few applicable attributes: fill up with "not applicable" ones
    rng.shuffle(absent);
    picked.push(...absent.slice(0, policy.prompt_min - picked.length));
  }
  // Still short means the dictionary has fewer active dimensions than the minimum — unrelated to the draw, not recorded.
  picked.sort((a, b) => (a.sampling_order - b.sampling_order) || compareStrings(a.dimension_id, b.dimension_id));
  return picked.map((d) => d.dimension_id);
}
