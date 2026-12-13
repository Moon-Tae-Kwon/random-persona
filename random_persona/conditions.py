"""Conditions on a draw: "this time, someone who is ..." (pin or rule out a few axes, leave the rest to chance).

    age>=60                     a range dimension: >=  <=  =  !=
    generation=gen_z            a categorical dimension: the option's name, full id, a tag, or its exact label
    country!=kr,us              != rules values out; several values separated by commas mean "any of these"

A condition never builds a persona by hand. Personas are still drawn whole, with every consistency rule applied;
the draw is simply repeated with the next seed (seed, seed + 1, seed + 2 ...) until one fits, and the seed reported
is the one that fitted - so that seed alone reproduces the persona, with or without the conditions.
"""
from __future__ import annotations

import re

from .catalog import Catalog

# How many seeds are tried before giving up. One try costs about 20 ms, so this is at most about 20 seconds. A
# condition met by 1 draw in 200 (one country out of 200) is found within 1,000 tries 99% of the time; a combination
# of conditions nobody can meet has to stop somewhere. (A single condition outside a dimension's range is refused
# at once, before any draw.)
MAX_TRIES = 1000
_CONDITION = re.compile(r" *([a-z][a-z0-9_]*) *(>=|<=|!=|=) *([^\n\r]*?) *")
_INTEGER = re.compile(r"-?[0-9]{1,6}")


def _lookup(catalog: Catalog, dimension_id: str) -> dict:
    """Lower-cased name, full id, tag or label -> the option ids it stands for (built once per dimension)."""
    cache = catalog.__dict__.setdefault("_condition_lookup", {})
    if dimension_id not in cache:
        table: dict = {}
        for option in catalog.options_for(dimension_id):
            oid = option["option_id"]
            keys = {oid.lower(), oid.split(".", 1)[1].lower(), *(t.lower() for t in option["tags"]),
                    *(label.lower() for label in option["labels_by_locale"].values())}
            for key in keys:
                table.setdefault(key, set()).add(oid)
        cache[dimension_id] = table
    return cache[dimension_id]


def parse_condition(text: str, catalog: Catalog) -> dict:
    """"age>=60" -> {"dimension", "op", "numbers" | "options", "text"}. ValueError when it cannot be understood.

    "text" is the condition written out again in a fixed form (it is what error messages quote).
    """
    shown = str(text)[:80]
    match = _CONDITION.fullmatch(str(text))
    if not match:
        raise ValueError(f"condition {shown!r} is not understood (examples: age>=60, generation=gen_z, country!=kr,us)")
    dimension_id, op, raw = match.groups()
    if not catalog.has_dimension(dimension_id):
        raise ValueError(f"condition {shown!r}: the dictionary has no dimension {dimension_id!r}")
    values = list(dict.fromkeys(v.strip(" ") for v in raw.split(",") if v.strip(" ")))
    if not values:
        raise ValueError(f"condition {shown!r} has no value")
    dim = catalog.dimension(dimension_id)
    if dim["value_type"] == "range":
        if not all(_INTEGER.fullmatch(v) for v in values) or (op in (">=", "<=") and len(values) != 1):
            raise ValueError(f"condition {shown!r}: {dimension_id} takes whole numbers (for example {dimension_id}>=60)")
        numbers = sorted({int(v) for v in values})
        low, high = dim["range"]["min"], dim["range"]["max"]
        possible = {">=": numbers[0] <= high, "<=": numbers[0] >= low, "=": any(low <= n <= high for n in numbers),
                    "!=": True}[op]
        if not possible:
            raise ValueError(f"condition {shown!r} can never be met: {dimension_id} goes from {low} to {high}")
        return {"dimension": dimension_id, "op": op, "numbers": numbers,
                "text": f"{dimension_id}{op}{','.join(map(str, numbers))}"}
    if op in (">=", "<="):
        raise ValueError(f"condition {shown!r}: {dimension_id} is not a number - use = or !=")
    table, options = _lookup(catalog, dimension_id), set()
    for value in values:
        found = table.get(value.lower())
        if not found:
            raise ValueError(f"condition {shown!r}: {dimension_id} has no option, tag or label {value[:40]!r} "
                             f"(see: random-persona options {dimension_id})")
        options |= found
    names = ",".join(sorted(o.split(".", 1)[1] for o in options))
    return {"dimension": dimension_id, "op": op, "options": sorted(options),
            "text": f"{dimension_id}{op}{names if len(names) <= 60 else names[:57] + '...'}"}


def parse_conditions(texts, catalog: Catalog) -> list[dict]:
    return [parse_condition(text, catalog) for text in dict.fromkeys(texts or [])]


def matches(persona: dict, conditions: list[dict]) -> bool:
    for condition in conditions:
        value = persona["attributes"].get(condition["dimension"])
        if "numbers" in condition:
            number = value["min"] if isinstance(value, dict) else None
            op, numbers = condition["op"], condition["numbers"]
            ok = (number is not None and ((op == ">=" and number >= numbers[0]) or (op == "<=" and number <= numbers[0])
                                          or (op == "=" and number in numbers))) or (op == "!=" and number not in numbers)
        else:
            ok = (value in condition["options"]) == (condition["op"] == "=")      # "not applicable" passes a !=
        if not ok:
            return False
    return True
