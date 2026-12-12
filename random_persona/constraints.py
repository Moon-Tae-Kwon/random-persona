"""Required-constraint checker — validates a single Persona independently of the sampler.

In addition to the data rules (applicability_rules), the prohibitions concerning children and careers are hard-coded here a second time.
This is so that 'a child with a university degree or a long career' cannot pass even if the dictionary data is edited incorrectly.
If the dictionary declares sampling.age_guards in manifest.json, the declared guards are used instead of the default guards below.
"""
from __future__ import annotations

from .catalog import Catalog, declared_age_guards

from .rules import age_dimension, age_of, rules_ok

CONTRACT_KEYS = {"persona_id", "seed", "dictionary_version", "prompt_version", "attributes", "prompt_attributes", "labels"}
PROMPT_MIN, PROMPT_MAX = 12, 20
ADULT_AGE = 19            # below this age, no higher education (enrolled or graduated), university or major is assigned
WORKING_AGE = 16          # below this age, no career, industry, job family or job role is assigned
CAREER_START_AGE = 15     # N years of career (years:N tag) requires age >= 15 + N
LONG_CAREER_MIN_AGE = 30
TERTIARY_DIMENSIONS = ("university", "major", "minor")
CAREER_DIMENSIONS = ("career_stage", "industry", "job_family", "job_role")


def check_contract(persona: dict) -> list[str]:
    errors = []
    if set(persona) != CONTRACT_KEYS:
        errors.append(f"contract: keys {sorted(persona)} != {sorted(CONTRACT_KEYS)}")
        return errors
    if not isinstance(persona["persona_id"], str) or not persona["persona_id"]:
        errors.append("contract: persona_id must be a non-empty string")
    if not isinstance(persona["seed"], int) or isinstance(persona["seed"], bool):
        errors.append("contract: seed must be int")
    for key in ("dictionary_version", "prompt_version"):
        if not isinstance(persona[key], str) or not persona[key]:
            errors.append(f"contract: {key} must be a non-empty string")
    attrs, prompt, labels = persona["attributes"], persona["prompt_attributes"], persona["labels"]
    if not isinstance(attrs, dict) or not isinstance(labels, dict) or not isinstance(prompt, list):
        return errors + ["contract: attributes/labels must be objects and prompt_attributes a list"]
    for did, value in attrs.items():
        ok = value is None or isinstance(value, str) or (
            isinstance(value, dict) and set(value) == {"min", "max"} and all(isinstance(value[k], int) for k in value))
        if not ok:
            errors.append(f"contract: attributes.{did} must be option_id | {{min,max}} | null")
    if not (PROMPT_MIN <= len(prompt) <= PROMPT_MAX):
        errors.append(f"contract: prompt_attributes has {len(prompt)} items, expected {PROMPT_MIN}~{PROMPT_MAX}")
    if len(set(prompt)) != len(prompt):
        errors.append("contract: prompt_attributes has duplicates")
    for did in prompt:
        if did not in attrs:
            errors.append(f"contract: prompt attribute {did} not in attributes")
    for did in attrs:
        if not isinstance(labels.get(did), str) or not labels[did]:
            errors.append(f"contract: labels.{did} missing")
    return errors


def check_constraints(persona: dict, catalog: Catalog) -> list[str]:
    """List of required-constraint violations (empty list = no violations)."""
    attrs = persona.get("attributes") or {}
    errors: list[str] = []
    if persona.get("dictionary_version") != catalog.dictionary_version:
        errors.append(f"dictionary_version {persona.get('dictionary_version')} != catalog {catalog.dictionary_version}")
    age = age_of(attrs, catalog)
    age_id = age_dimension(catalog)
    age_dim = catalog.dimension(age_id) if catalog.has_dimension(age_id) else None
    if age_dim:
        errors.extend(_range_errors(age_id, attrs.get(age_id), age_dim))

    for dim in catalog.active_dimensions():
        did = dim["dimension_id"]
        if did not in attrs:
            errors.append(f"{did}: attribute missing")
            continue
        value = attrs[did]
        if dim["value_type"] == "range":
            if did != age_id:                    # the age dimension was already checked above
                errors.extend(_range_errors(did, value, dim))
            continue
        applicable = rules_ok(dim["applicability_rules"], attrs, catalog)
        if value is None:
            if not dim["nullable"]:
                errors.append(f"{did}: null on a non-nullable dimension")
            continue
        if not applicable:
            errors.append(f"{did}: dimension not applicable but has value {value}")
        option = catalog.option(value) if isinstance(value, str) else None
        if option is None or option["dimension_id"] != did:
            errors.append(f"{did}: unknown option {value}")
            continue
        if not option["active"]:
            errors.append(f"{did}: inactive option {value}")
        if catalog.is_group_node(value):
            errors.append(f"{did}: group node {value} is not selectable")
        if not rules_ok(option["applicability_rules"], attrs, catalog):
            errors.append(f"{did}: option {value} violates its applicability_rules")
        if dim["parent_dimension"] and option["parent_id"] != attrs.get(dim["parent_dimension"]):
            errors.append(f"{did}: parent {option['parent_id']} != selected {dim['parent_dimension']}={attrs.get(dim['parent_dimension'])}")
    for did in attrs:
        if not catalog.has_dimension(did):
            errors.append(f"{did}: not a dictionary dimension")

    errors.extend(_hard_guards(attrs, age, catalog))
    return errors


def _range_errors(dimension_id: str, value, dim: dict) -> list[str]:
    """A range-type dimension's value must be {min,max} with min == max, and must lie within the dimension's range."""
    number = value.get("min") if isinstance(value, dict) and isinstance(value.get("min"), int) else None
    if number is None or value.get("min") != value.get("max"):
        return [f"{dimension_id}: must be {{min,max}} with min == max"]
    if not (dim["range"]["min"] <= number <= dim["range"]["max"]):
        return [f"{dimension_id}: {number} outside {dim['range']}"]
    return []


def _tags(attrs: dict, dimension_id: str, catalog: Catalog) -> set[str]:
    value = attrs.get(dimension_id)
    option = catalog.option(value) if isinstance(value, str) else None
    return set(option["tags"]) if option else set()


def _hard_guards(attrs: dict, age: int | None, catalog: Catalog) -> list[str]:
    if age is None:
        return []
    try:
        declared = catalog._declared_age_guards   # remembered by declared_age_guards(); read directly on this hot path
    except AttributeError:
        declared = declared_age_guards(catalog)
    if declared is not None:
        return _declared_guards(declared, attrs, age, catalog)
    errors = []
    if age < ADULT_AGE:
        if _tags(attrs, "education_stage", catalog) & {"tertiary", "tertiary_completed"}:   # looked up only when it can matter
            errors.append(f"guard: age {age} with tertiary education stage")
        for did in TERTIARY_DIMENSIONS:
            if attrs.get(did) is not None:
                errors.append(f"guard: age {age} with {did}={attrs[did]}")
    if age < WORKING_AGE:
        for did in CAREER_DIMENSIONS:
            if attrs.get(did) is not None:
                errors.append(f"guard: age {age} with {did}={attrs[did]}")
    career = _tags(attrs, "career_stage", catalog)
    for tag in career:
        if tag.startswith("years:") and tag[6:].isdigit() and age < CAREER_START_AGE + int(tag[6:]):
            errors.append(f"guard: age {age} with career of {tag[6:]}+ years")
    if "long_career" in career and age < LONG_CAREER_MIN_AGE:
        errors.append(f"guard: age {age} with long career")
    return errors


def declared_guard_errors(attrs: dict, catalog: Catalog) -> list[str]:
    """List of violations of the age guards declared by the dictionary (sampling.age_guards).
    Always an empty list when nothing is declared (the sampler uses this while drawing)."""
    declared = declared_age_guards(catalog)
    age = age_of(attrs, catalog)
    return [] if declared is None or age is None else _declared_guards(declared, attrs, age, catalog)


def _declared_guards(guards: list[dict], attrs: dict, age: int, catalog: Catalog) -> list[str]:
    """Age guards declared by the dictionary. Each entry is about one dimension and takes one of three forms.

    {"dimension", "min_age"}                 if the age is below min_age, that dimension must be 'not applicable'
    {"dimension", "min_age", "tags"}         if the age is below min_age, options carrying these tags are not allowed in that dimension
    {"dimension", "years_tag_start_age"}     a years:N tag on that dimension's option requires age >= years_tag_start_age + N
    """
    errors = []
    for guard in guards:
        did = guard["dimension"]
        if "years_tag_start_age" in guard:
            for tag in sorted(_tags(attrs, did, catalog)):
                if tag.startswith("years:") and tag[6:].isdigit() and age < guard["years_tag_start_age"] + int(tag[6:]):
                    errors.append(f"guard: age {age} with {did} of {tag[6:]}+ years")
        elif age < guard["min_age"]:
            if "tags" not in guard:
                if attrs.get(did) is not None:
                    errors.append(f"guard: age {age} with {did}={attrs[did]}")
            else:
                errors.extend(f"guard: age {age} with {did} tag {tag}" for tag in guard["tags"] if tag in _tags(attrs, did, catalog))
    return errors
