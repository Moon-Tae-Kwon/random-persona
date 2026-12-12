"""Evaluation of applicability_rules (shared by the sampler and the constraint checker)."""
from __future__ import annotations

from .catalog import Catalog, age_dimension

NULL_LABEL = {"ko": "해당 없음", "en": "Not applicable"}


def age_of(attributes: dict, catalog: Catalog) -> int | None:
    try:
        age_id = catalog._age_dimension_id       # remembered by age_dimension(); read directly on this hot path
    except AttributeError:
        age_id = age_dimension(catalog)
    value = attributes.get(age_id)
    if isinstance(value, dict) and isinstance(value.get("min"), int):
        return value["min"]
    return None


def _selected_tags(dimension_id: str, attributes: dict, catalog: Catalog) -> set[str] | None:
    value = attributes.get(dimension_id)
    if not isinstance(value, str):
        return None
    option = catalog.option(value)
    return set(option["tags"]) if option else None


_UNSET = object()


def rules_ok(rules: dict, attributes: dict, catalog: Catalog, age=_UNSET) -> bool:
    """Whether rules are satisfied by the attributes decided so far. If there is no age yet, age rules are not satisfied.

    age: optional precomputed age_of(attributes, catalog) — the sampler checks many options against the same attributes.
    """
    if not rules:
        return True
    if "age_min" in rules or "age_max" in rules:    # look the age up only when a rule needs it (hot path of the sampler)
        if age is _UNSET:
            age = age_of(attributes, catalog)
        if "age_min" in rules and (age is None or age < rules["age_min"]):
            return False
        if "age_max" in rules and (age is None or age > rules["age_max"]):
            return False
    for dimension_id, tags in (rules.get("requires_tags") or {}).items():
        selected = _selected_tags(dimension_id, attributes, catalog)
        if selected is None or not selected.intersection(tags):
            return False
    for dimension_id, tags in (rules.get("excludes_tags") or {}).items():
        selected = _selected_tags(dimension_id, attributes, catalog)
        if selected is not None and selected.intersection(tags):
            return False
    return True


def range_band(dimension_id: str, number: int, catalog: Catalog) -> dict | None:
    """The band option that number falls into, in a range-type dimension."""
    for option in catalog.options_for(dimension_id):
        rng = option.get("range")
        if rng and rng["min"] <= number <= rng["max"]:
            return option
    return None


def value_key(dimension_id: str, value, catalog: Catalog) -> str | None:
    """Key used for exposure-frequency and similarity calculations. A range value is folded into the ID of that dimension's band option."""
    if value is None:
        return None
    if isinstance(value, dict):
        band = range_band(dimension_id, value.get("min"), catalog) if isinstance(value.get("min"), int) else None
        return band["option_id"] if band else f"{dimension_id}:{value.get('min')}-{value.get('max')}"
    return value
