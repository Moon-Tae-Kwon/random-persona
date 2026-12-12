"""Combination and diversity engine: a sampler of N people (5 by default), reproducible from seed + dictionary version.

- The only source of randomness is a single random.Random(f"{seed}:{dictionary_version}") (no wall clock, no global random state).
- Conditional sampling: dimensions are filled in sampling_order (age → education → university/major → occupation → …),
  and applicability_rules and parent_id are filtered using the attributes already decided. Not applicable is null.
- It does not model any real population distribution. The weights exist only to 'draw less-drawn combinations more often'.
"""
from __future__ import annotations

import hashlib
import json
import random
from collections import Counter

from .blocklist import check_text
from .catalog import Catalog

from .constraints import check_constraints, declared_guard_errors
from .history import exposure_counts, feature_set, max_similarity, recent_personas
from .diversity import cohort_metrics, signature_of
from .policy import DIVERSITY_AXES, EXTENDED_DIVERSITY_AXES, MODES, SamplingPolicy
from .prompt_rules import DISCLAIMER, PROMPT_RULES, PROMPT_VERSION
from .rules import NULL_LABEL, age_of, rules_ok, value_key

# The affinity used when the dictionary does not declare sampling.tag_affinity in manifest.json: language follows the country's lang: tag.
TAG_AFFINITY = ({"dimension": "language", "follows": "country", "tag_prefix": "lang:"},)
RANGE_FORMAT = {"ko": "{value}세", "en": "{value} years old"}   # used when a range-type dimension does not specify value_format_by_locale


class SamplingError(RuntimeError):
    pass


def sample_cohort(catalog: Catalog, seed: int, history: list | None = None, policy: SamplingPolicy | None = None,
                  now=None, prompt_version: str = PROMPT_VERSION) -> dict:
    """Build the set of personas for one cohort.

    Returns: {"seed", "dictionary_version", "prompt_version", "personas": [Persona contract dict ...],
              "sampling": [...cohort metadata], "diversity": {...}, "relaxations": [...], "policy", "disclaimer", "prompt_rules"}
    """
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed must be int")
    policy = policy or SamplingPolicy()
    rng = random.Random(f"{seed}:{catalog.dictionary_version}")
    recent = recent_personas(history, now, policy.history_window_days)
    recent_features = [feature_set(p["attributes"], catalog) for p in recent]
    base_exposure = exposure_counts(recent, catalog)
    # Combination signatures: combinations already drawn in the recent window — for newly drawn people, candidates that do not overlap
    # with these are preferred (empty set for a dictionary without signatures).
    recent_signatures = {s for s in (signature_of(p["attributes"], catalog) for p in recent) if s is not None}

    best = best_score = None
    attempts = 0
    for attempts in range(1, policy.max_cohort_attempts + 1):
        drafts = _draw_cohort(catalog, rng, policy, recent, recent_features, base_exposure, bool(history), recent_signatures)
        diversity = evaluate_diversity([d["attributes"] for d in drafts], catalog, policy.min_axes, policy.min_distinct)
        violations = sum(len(declared_guard_errors(d["attributes"], catalog)) for d in drafts)
        score = (violations, -diversity["satisfied_axes"] if not violations else 0)
        if best_score is None or score < best_score:
            best, best_score = (drafts, diversity), score
        if diversity["met"] and not violations:
            break
    drafts, diversity = best
    relaxations: list[dict] = []
    # if fewer people are drawn than 'min_distinct distinct values', the criterion could never be met in the first place, so it is not recorded
    if not diversity["met"] and len(drafts) >= policy.min_distinct:
        relaxations.append(_relax_diversity(drafts, diversity, catalog, policy, attempts))

    personas, sampling = [], []
    for index, draft in enumerate(drafts):
        persona = _finalize(catalog, rng, policy, seed, index, draft["attributes"], prompt_version)
        personas.append(persona)
        sampling.append({
            "persona_id": persona["persona_id"], "index": index, "mode": draft["mode"],
            "requested_mode": draft["requested_mode"], "revisit_of": draft.get("revisit_of"),
            "max_similarity_to_recent": round(draft["similarity"], 4),
            "candidates_considered": draft["candidates"], "suppressed_as_similar": draft["suppressed"],
            # only for dictionaries with combination signatures (otherwise the field itself is absent): whether this person's combination
            # overlapped with one from the recent window · the same cohort
            **({"signature_repeat": draft["signature_repeat"]} if "signature_repeat" in draft else {}),
        })
        for note in draft["notes"]:
            relaxations.append({**note, "persona_id": persona["persona_id"]})
    metrics = cohort_metrics([p["attributes"] for p in personas], catalog, recent, diversity)
    return {
        "seed": seed, "dictionary_version": catalog.dictionary_version, "prompt_version": prompt_version,
        "personas": personas, "sampling": sampling, "diversity": diversity, "relaxations": relaxations,
        "cohort_attempts": attempts, "history_considered": len(recent),
        "policy": policy.to_dict(), "disclaimer": DISCLAIMER, "prompt_rules": list(PROMPT_RULES),
        # cohort diversity metrics (only for dictionaries with combination signatures — otherwise the field itself is absent)
        **({"diversity_metrics": metrics} if metrics else {}),
    }


def meaningful_relaxations(cohort: dict) -> list[dict]:
    """cohort["relaxations"] minus the records for 'criteria that could never be met in the first place' (cohort is not modified).

    draw() and sample_cohort() no longer include those two records at all, so for a freshly drawn result this equals relaxations as is.
    Use it to filter (stored) results produced by an earlier version or by a different sampler.

    - diversity_axes: if fewer people are drawn than 'min_distinct distinct values', it cannot be met no matter how many times the draw is repeated.
    - prompt_attributes_min: this record only appears when the dictionary has fewer active dimensions than the minimum count, so it is unrelated to the draw.
    Records where several people were drawn and the diversity criterion was genuinely not met, and all other records, are left as they are.
    """
    too_few_people = len(cohort["personas"]) < cohort["policy"]["min_distinct"]
    return [r for r in cohort["relaxations"]
            if r["constraint"] != "prompt_attributes_min" and not (r["constraint"] == "diversity_axes" and too_few_people)]


def diversity_axes(catalog: Catalog) -> dict:
    """The axes on which diversity is assessed (axis name -> dimension ID).
    The dimensions declared via sampling.diversity_axes if the dictionary declares them, otherwise the 4 default axes."""
    declared = catalog.sampling.get("diversity_axes")
    if declared is not None:
        return {dimension_id: dimension_id for dimension_id in declared}
    # dictionary without a declaration: the 4 default axes + the extended axes present in the dictionary
    # (world region · upbringing environment · lifetime occupation group · cultural background)
    return {**DIVERSITY_AXES, **{axis: d for axis, d in EXTENDED_DIVERSITY_AXES.items() if catalog.has_dimension(d)}}


# ---- drawing a cohort ------------------------------------------------------
def _draw_cohort(catalog, rng, policy, recent, recent_features, base_exposure, has_history, recent_signatures=frozenset()) -> list[dict]:
    chosen: list[dict] = []
    exposure = Counter(base_exposure)
    modes = [m for m in MODES if policy.mode_weights.get(m, 0) > 0]
    weights = [policy.mode_weights[m] for m in modes]
    used_revisits: set[int] = set()
    for _ in range(policy.cohort_size):
        requested = rng.choices(modes, weights)[0]
        notes: list[dict] = []
        draft = None
        if requested == "revisit":
            draft = _revisit(catalog, rng, recent, used_revisits)
            if draft is None and has_history:
                notes.append({"constraint": "revisit", "reason": "재방문할 유효한 최근 조합이 없어 균등 무작위로 대체"})
        if draft is None:
            mode = "uniform" if requested == "revisit" else requested
            draft = _best_candidate(catalog, rng, policy, mode, exposure, recent_features, chosen, recent_signatures)
        guard_errors = declared_guard_errors(draft["attributes"], catalog)
        if guard_errors:                     # still not satisfied after redrawing: do not pass over it silently
            notes.append({"constraint": "age_guards", "violations": guard_errors, "attempts": policy.max_persona_attempts,
                          "reason": f"{policy.max_persona_attempts}회 다시 뽑아도 사전이 선언한 나이 안전장치(sampling.age_guards)를 지키는 조합을 얻지 못함"})
        draft.update(requested_mode=requested, notes=notes)
        signature = signature_of(draft["attributes"], catalog)
        if signature is not None:
            used = recent_signatures | {s for s in (signature_of(c["attributes"], catalog) for c in chosen) if s is not None}
            draft["signature_repeat"] = signature in used and draft["mode"] != "revisit"
        chosen.append(draft)
        exposure.update(feature_set(draft["attributes"], catalog))
    return chosen


def _revisit(catalog, rng, recent, used: set[int]) -> dict | None:
    order = [i for i in range(len(recent)) if i not in used]
    rng.shuffle(order)
    for i in order:
        attrs = recent[i]["attributes"]
        probe = {"attributes": attrs, "dictionary_version": catalog.dictionary_version}
        if not check_constraints(probe, catalog):  # revisit only combinations that are still valid in the current dictionary version
            used.add(i)
            return {"attributes": json.loads(json.dumps(attrs)), "mode": "revisit", "revisit_of": recent[i].get("persona_id"),
                    "similarity": 1.0, "candidates": 1, "suppressed": 0}
    return None


def _best_candidate(catalog, rng, policy, mode, exposure, recent_features, chosen, recent_signatures=frozenset()) -> dict:
    chosen_attrs = [c["attributes"] for c in chosen]
    others = recent_features + [feature_set(a, catalog) for a in chosen_attrs]
    used_signatures = set(recent_signatures) | {s for s in (signature_of(a, catalog) for a in chosen_attrs) if s is not None}
    scored = []
    for order in range(policy.candidates_per_slot):
        attrs = _draw_persona(catalog, rng, policy, mode, exposure)
        similarity = max_similarity(feature_set(attrs, catalog), others)
        gain = _diversity_gain(attrs, chosen_attrs, catalog)
        # Pick 'the first candidate that clears the bar', not the highest score. Maximising would systematically push out combinations with few
        # axis values, such as children and students whose job family is null (the diversity mechanism must not create a bias).
        # Guard violations take priority; ties among violating candidates keep draw order.
        violations = len(declared_guard_errors(attrs, catalog))
        # Candidates whose combination signature has already appeared go to the back (after the guards) — always False for a dictionary without signatures.
        repeat = signature_of(attrs, catalog) in used_signatures if used_signatures and not violations else False
        scored.append((violations, repeat, similarity >= policy.similarity_threshold if not violations else False,
                       gain < min(policy.min_axes, len(diversity_axes(catalog))) if not violations else False,
                       order, similarity, attrs))
    scored.sort(key=lambda s: s[:5])
    _, _, _, _, _, similarity, attrs = scored[0]
    return {"attributes": attrs, "mode": mode, "similarity": similarity, "candidates": len(scored),
            "suppressed": sum(1 for s in scored if s[5] >= policy.similarity_threshold) - int(similarity >= policy.similarity_threshold)}


def _diversity_gain(attrs: dict, chosen_attrs: list[dict], catalog: Catalog) -> int:
    gain = 0
    for dimension_id in diversity_axes(catalog).values():
        key = value_key(dimension_id, attrs.get(dimension_id), catalog)
        if key is not None and all(value_key(dimension_id, c.get(dimension_id), catalog) != key for c in chosen_attrs):
            gain += 1
    return gain


# ---- drawing one person ----------------------------------------------------
def _draw_persona(catalog: Catalog, rng: random.Random, policy: SamplingPolicy, mode: str, exposure: Counter) -> dict:
    last_error = guard_breaking = fewest_violations = None
    for _ in range(policy.max_persona_attempts):
        try:
            attrs = _draw_once(catalog, rng, policy, mode, exposure)
        except SamplingError as exc:
            last_error = exc
            continue
        violations = len(declared_guard_errors(attrs, catalog))
        if not violations:    # a dictionary that declares no guards always ends here
            return attrs
        if fewest_violations is None or violations < fewest_violations:
            guard_breaking, fewest_violations = attrs, violations
    if guard_breaking is not None:
        return guard_breaking                            # limit exceeded — _draw_cohort records it in relaxations
    raise SamplingError(f"could not satisfy required constraints in {policy.max_persona_attempts} attempts: {last_error}")


def _pick(rng: random.Random, options: list[dict], mode: str, exposure: Counter, alpha: float) -> dict:
    if mode == "under_explored":
        get = exposure.get    # same counts as exposure[...] without Counter.__missing__ per unseen option (hot path)
        weights = [1.0 / (1 + get((o["dimension_id"], o["option_id"]), 0)) ** alpha for o in options]
        return rng.choices(options, weights)[0]
    return options[rng.randrange(len(options))]


def _applicable(candidates, attrs, catalog, age, dimension_id=None):
    """The options that pass their conditions (applicability_rules) — in the original order.
    The draw result does not change by a single character (only the number of evaluations is reduced).

    Within one dimension the same condition is repeated across many options (e.g. a minimum age). attrs does not change while one dimension is being picked,
    so conditions with identical text are evaluated only once. If dimension_id is given (= when candidates is all the pickable options of that dimension), the
    'condition → option IDs' groups built once per dimension are used, and if no condition fails the list is not even rebuilt."""
    cache = catalog.__dict__.setdefault("_rule_groups", {})
    if dimension_id is not None:
        groups = cache.get(dimension_id)
        if groups is None:
            by_rule: dict = {}
            for o in candidates:
                if o["applicability_rules"]:
                    by_rule.setdefault(json.dumps(o["applicability_rules"], sort_keys=True), (o["applicability_rules"], set()))[1].add(o["option_id"])
            groups = cache[dimension_id] = list(by_rule.values())
        blocked = None
        for rules, ids in groups:
            if not rules_ok(rules, attrs, catalog, age):
                blocked = ids if blocked is None else blocked | ids
        return candidates if blocked is None else [o for o in candidates if o["option_id"] not in blocked]
    keys = cache.setdefault("", {})          # list filtered by parent (small): build each option's condition text once and evaluate identical text only once
    verdicts, kept = {}, []
    for o in candidates:
        rules = o["applicability_rules"]
        if not rules:
            kept.append(o)
            continue
        key = keys.get(o["option_id"])
        if key is None:
            key = keys[o["option_id"]] = json.dumps(rules, sort_keys=True)
        ok = verdicts.get(key)
        if ok is None:
            ok = verdicts[key] = rules_ok(rules, attrs, catalog, age)
        if ok:
            kept.append(o)
    return kept


def _draw_once(catalog, rng, policy, mode, exposure) -> dict:
    attrs: dict = {}
    for dim in catalog.active_dimensions():
        did = dim["dimension_id"]
        if dim["value_type"] == "range":
            bands = [o for o in catalog.options_for(did) if o.get("range")]
            if not bands:
                raise SamplingError(f"{did}: no active range band")
            band = _pick(rng, bands, mode, exposure, policy.exposure_alpha)
            value = rng.randint(band["range"]["min"], band["range"]["max"])
            attrs[did] = {"min": value, "max": value}
            continue
        attrs[did] = None
        if not rules_ok(dim["applicability_rules"], attrs, catalog):
            if not dim["nullable"]:
                raise SamplingError(f"{did}: not applicable but non-nullable")
            continue
        candidates = catalog.selectable_options(did)
        if dim["parent_dimension"]:
            parent = attrs.get(dim["parent_dimension"])
            candidates = [o for o in candidates if parent is not None and o["parent_id"] == parent]
        age = age_of(attrs, catalog)    # attrs does not change while the candidates are filtered
        candidates = _applicable(candidates, attrs, catalog, age, None if dim["parent_dimension"] else did)
        if not candidates:
            if not dim["nullable"]:
                raise SamplingError(f"{did}: no applicable option")
            continue
        if dim["nullable"] and dim.get("null_weight", 0) > 0 and rng.random() < dim["null_weight"]:
            continue
        affinity = next((a for a in catalog.sampling.get("tag_affinity", TAG_AFFINITY) if a["dimension"] == did), None)
        if affinity:
            candidates = _affinity_candidates(affinity, catalog, rng, policy, attrs, candidates)
        attrs[did] = _pick(rng, candidates, mode, exposure, policy.exposure_alpha)["option_id"]
    return attrs


def _affinity_candidates(affinity, catalog, rng, policy, attrs, candidates):
    """Prefer, 'probabilistically', the options pointed to by the tags of a previously drawn dimension (follows) — this is not a single fixed mapping.

    The default is the country's lang:ko tag → language.ko.
    It is a match when the tag's name with tag_prefix removed equals the part of the option ID after the dot.
    """
    followed = attrs.get(affinity["follows"])
    followed = catalog.option(followed) if isinstance(followed, str) else None
    prefix = affinity["tag_prefix"]
    codes = {t[len(prefix):] for t in (followed["tags"] if followed else []) if t.startswith(prefix)}
    local = [o for o in candidates if o["option_id"].split(".", 1)[1] in codes]
    if local and rng.random() < policy.language_country_affinity:
        return local
    return candidates


# ---- diversity -------------------------------------------------------------
def evaluate_diversity(attribute_sets: list[dict], catalog: Catalog, min_axes: int = 3, min_distinct: int = 3) -> dict:
    axes = {}
    declared = diversity_axes(catalog)
    for axis, dimension_id in declared.items():
        values = [value_key(dimension_id, a.get(dimension_id), catalog) for a in attribute_sets]
        distinct = sorted({v for v in values if v is not None})
        axes[axis] = {"dimension_id": dimension_id, "values": values, "distinct": len(distinct),
                      "satisfied": len(distinct) >= min_distinct}
    satisfied = sum(1 for a in axes.values() if a["satisfied"])
    # never require more axes than are measured (a dictionary that declares axes · a dictionary with only 4 axes when the 8-person criterion is 5 axes)
    min_axes = min(min_axes, len(declared))
    return {"axes": axes, "satisfied_axes": satisfied, "required_axes": min_axes, "min_distinct": min_distinct,
            "met": satisfied >= min_axes}


def _relax_diversity(drafts, diversity, catalog, policy, attempts) -> dict:
    """When the 3 diversity axes are not met: lower the criterion one step at a time and record how far it is satisfied (the result is not discarded)."""
    attribute_sets = [d["attributes"] for d in drafts]
    relaxed_to = None
    min_axes = diversity["required_axes"]        # for a dictionary that declares no axes this is exactly policy.min_axes
    for min_distinct in range(policy.min_distinct - 1, 0, -1):
        if evaluate_diversity(attribute_sets, catalog, min_axes, min_distinct)["met"]:
            relaxed_to = {"min_axes": min_axes, "min_distinct": min_distinct}
            break
    if relaxed_to is None:
        relaxed_to = {"min_axes": diversity["satisfied_axes"], "min_distinct": policy.min_distinct}
    unmet = {axis: a["distinct"] for axis, a in diversity["axes"].items() if not a["satisfied"]}
    return {
        "constraint": "diversity_axes",
        "required": {"min_axes": min_axes, "min_distinct": policy.min_distinct},
        "achieved": {"satisfied_axes": diversity["satisfied_axes"], "unmet_axes": unmet},
        "relaxed_to": relaxed_to, "cohort_attempts": attempts,
        "reason": f"{attempts}회 재추출에도 {min_axes}개 축에서 서로 다른 값 {policy.min_distinct}개를 확보하지 못함"
                  "(사전 선택지 부족·재방문·null 속성 등)",
    }


# ---- finishing into the contract shape -------------------------------------
def _finalize(catalog, rng, policy, seed, index, attrs, prompt_version) -> dict:
    labels = {did: label_for(catalog, did, value, policy.locale) for did, value in attrs.items()}
    for did, text in labels.items():
        hits = check_text(text, catalog.blocklist)
        if hits:
            raise SamplingError(f"blocklist hit in label {did}: {hits}")
    prompt_attributes = _select_prompt_attributes(catalog, rng, policy, attrs)
    digest = hashlib.sha256(json.dumps([seed, catalog.dictionary_version, index, attrs], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    persona = {
        "persona_id": f"p_{digest[:16]}", "seed": seed, "dictionary_version": catalog.dictionary_version,
        "prompt_version": prompt_version, "attributes": attrs, "prompt_attributes": prompt_attributes, "labels": labels,
    }
    return persona


def label_for(catalog: Catalog, dimension_id: str, value, locale: str = "ko") -> str:
    if value is None:
        return NULL_LABEL.get(locale, NULL_LABEL["en"])
    if isinstance(value, dict):
        formats = catalog.dimension(dimension_id).get("value_format_by_locale") if catalog.has_dimension(dimension_id) else None
        formats = formats or RANGE_FORMAT
        text = str(value["min"]) if value["min"] == value["max"] else f"{value['min']}{'~' if locale == 'ko' else '-'}{value['max']}"
        return (formats.get(locale) or formats["en"]).replace("{value}", text)
    labels = catalog.option(value)["labels_by_locale"]
    return labels.get(locale) or labels["en"]


def _select_prompt_attributes(catalog, rng, policy, attrs) -> list[str]:
    dims = [d for d in catalog.active_dimensions() if d["dimension_id"] in attrs]
    present = [d for d in dims if attrs[d["dimension_id"]] is not None]
    absent = [d for d in dims if attrs[d["dimension_id"]] is None]
    target = rng.randint(policy.prompt_min, policy.prompt_max)
    picked: list[dict] = []
    for priority in (1, 2, 3):
        tier = [d for d in present if d["prompt_priority"] == priority]
        rng.shuffle(tier)
        picked.extend(tier[: max(0, target - len(picked))])
    if len(picked) < policy.prompt_min:      # if there are not enough applicable attributes, fill up with 'not applicable' attributes
        rng.shuffle(absent)
        picked.extend(absent[: policy.prompt_min - len(picked)])
    # if it is still short, the dictionary has fewer active dimensions than the minimum count — unrelated to the draw, so it is not written to relaxations
    picked.sort(key=lambda d: (d["sampling_order"], d["dimension_id"]))
    return [d["dimension_id"] for d in picked]
