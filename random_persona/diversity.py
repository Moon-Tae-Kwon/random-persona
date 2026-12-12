"""Combination signatures and cohort diversity metrics — keeping combinations from overlapping, managed through diversity metrics.

- Combination signature = the tuple of values of policy.SIGNATURE_DIMENSIONS (world region · generation ·
  main lifetime occupation group · settlement type while growing up).
  The sampler prefers candidates whose signature overlaps neither within one cohort nor with combinations
  drawn in the recent window (history_window_days) (sampler._best_candidate).
  Used only when the dictionary has two or more of these dimensions — older dictionaries (0.1.x) have no signature and are drawn as before (None).
- Cohort metrics (cohort_metrics): record as numbers how spread out the cohort actually turned out. The caller can put them
  into its own store — they are measurements of the drawn result, not a promise made at draw time.
No model calls · no random numbers (same input, same values).
"""
from __future__ import annotations

from itertools import combinations

from .catalog import Catalog

from .history import feature_set, jaccard, max_similarity
from .policy import SIGNATURE_DIMENSIONS
from .rules import value_key

METRICS_VERSION = "cohort-diversity/1"


def signature_dimensions(catalog: Catalog) -> tuple[str, ...]:
    present = tuple(d for d in SIGNATURE_DIMENSIONS if catalog.has_dimension(d))
    return present if len(present) >= 2 else ()


def signature_of(attributes: dict, catalog: Catalog) -> tuple | None:
    """Combination signature of one person. None (no signature) if the dictionary has fewer than two signature dimensions."""
    dims = signature_dimensions(catalog)
    if not dims:
        return None
    return tuple(value_key(d, (attributes or {}).get(d), catalog) for d in dims)


def cohort_metrics(attribute_sets: list[dict], catalog: Catalog, recent: list[dict], diversity: dict) -> dict | None:
    """Cohort metrics. recent = list of people from the recent window (history.recent_personas), diversity = result of sampler.evaluate_diversity.
    None for a dictionary without signatures."""
    dims = signature_dimensions(catalog)
    if not dims:
        return None
    features = [feature_set(a, catalog) for a in attribute_sets]
    pairs = [jaccard(a, b) for a, b in combinations(features, 2)]
    recent_features = [feature_set(p["attributes"], catalog) for p in recent]
    signatures = [signature_of(a, catalog) for a in attribute_sets]
    recent_signatures = [s for s in (signature_of(p["attributes"], catalog) for p in recent) if s is not None]
    seen_before = set(recent_signatures)
    exposed = set().union(*recent_features) if recent_features else set()
    cohort_exposed = set().union(*features) if features else set()
    total_options = sum(len([o for o in catalog.options_for(d["dimension_id"]) if o.get("range")]) if d["value_type"] == "range"
                        else len(catalog.selectable_options(d["dimension_id"])) for d in catalog.active_dimensions())
    return {
        "metrics_version": METRICS_VERSION,
        "cohort_size": len(attribute_sets),
        "signature_dimensions": list(dims),
        "signatures": [list(s) for s in signatures],
        # whether signatures are all distinct within the cohort · number of people whose signature already appeared in the recent window
        "distinct_signatures": len(set(signatures)),
        "signature_unique_in_cohort": len(set(signatures)) == len(signatures),
        "signature_repeats_in_window": sum(1 for s in signatures if s in seen_before),
        "window_personas": len(recent),
        "window_distinct_signatures": len(seen_before),
        # number of distinct values per axis (same values as sampler.evaluate_diversity)
        "axes_distinct": {axis: a["distinct"] for axis, a in (diversity.get("axes") or {}).items()},
        "axes_satisfied": diversity.get("satisfied_axes"), "axes_required": diversity.get("required_axes"),
        # attribute overlap (Jaccard) between pairs of people in the cohort: mean · max — lower means more different
        "pairwise_jaccard_mean": round(_plain_sum(pairs) / len(pairs), 4) if pairs else None,
        "pairwise_jaccard_max": round(max(pairs), 4) if pairs else None,
        # closest resemblance to people from the recent window (max over people of each person's max similarity)
        "max_similarity_to_window": round(max((max_similarity(f, recent_features) for f in features), default=0.0), 4)
        if recent_features else None,
        # option exposure: number of options this cohort surfaced for the first time · share of options surfaced by the window plus this cohort
        "new_options_exposed": len(cohort_exposed - exposed),
        "options_exposed_in_window": len(exposed | cohort_exposed),
        "options_total": total_options,
        "option_coverage": round(len(exposed | cohort_exposed) / total_options, 4) if total_options else None,
    }


def _plain_sum(values: list[float]) -> float:
    """Left-to-right float sum. The built-in sum() became compensated in Python 3.12, which can change the last bit;
    this keeps results identical across Python versions and with the JavaScript port."""
    total = 0.0
    for value in values:
        total += value
    return total
