"""random_persona — draw random fictional personas from an attribute dictionary (standard library only).

    from random_persona import draw, load_catalog, render_text, render_lens
    catalog = load_catalog()                    # bundled full dictionary; "starter" or a directory path also work
    cohort = draw(catalog, seed=42, count=3)    # same seed -> same people; no seed -> different every time
    print(render_text(cohort, catalog, "en"))
    print(render_lens(cohort, catalog, "en"))   # hand it to an AI agent as a second point of view

Personas are random combinations. They do not model real population distributions and never reproduce real people.
"""
from __future__ import annotations

import datetime
import secrets

from .agent_prompt import render_agent_prompt
from .card import render_card_markdown, render_card_svg
from .catalog import Catalog, CatalogError, Issue, load_catalog, validate_dir
from .conditions import MAX_TRIES, matches, parse_conditions
from .constraints import check_constraints
from .lens import persona_card, render_lens
from .locale import default_locale
from .policy import SamplingPolicy
from .render import render_text
from .sampler import SamplingError, meaningful_relaxations, sample_cohort

__version__ = "0.3.0"
__all__ = [
    "Catalog", "CatalogError", "Issue", "SamplingError", "SamplingPolicy", "check_constraints", "daily_seed",
    "default_locale", "draw", "load_catalog", "meaningful_relaxations", "parse_conditions", "persona_card",
    "render_agent_prompt", "render_card_markdown", "render_card_svg", "render_lens", "render_text", "sample_cohort",
    "validate_dir",
]


def draw(catalog: Catalog, seed: int | None = None, count: int = 1, locale: str | None = None, where=None) -> dict:
    """Draw `count` personas from the dictionary.

    Without a seed a new one is made and written to the result's "seed" — pass it back in to get the same people.
    Without a locale, default_locale() decides ("en" unless the environment says Korean).
    where: conditions such as ["age>=60", "generation!=gen_z"] (see conditions.py). One persona at a time; the draw is
    repeated with seed, seed + 1 ... until a persona fits, and the result's "seed" is the one that fitted.
    """
    if seed is None:
        seed = secrets.randbits(63)
    conditions = parse_conditions(where, catalog)
    if conditions and count != 1:
        raise ValueError("conditions pick one persona at a time (count must be 1)")
    policy = SamplingPolicy(cohort_size=count, locale=locale or default_locale())
    if not conditions:
        return sample_cohort(catalog, seed, policy=policy)
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed must be int")
    for tried in range(MAX_TRIES):
        cohort = sample_cohort(catalog, seed + tried, policy=policy)
        if matches(cohort["personas"][0], conditions):
            return cohort
    raise SamplingError(f"no persona met {' and '.join(c['text'] for c in conditions)} in {MAX_TRIES} draws "
                        "- loosen the conditions")


def daily_seed(today=None) -> int:
    """The seed of the persona of the day: the local date as a number (13 December 2026 -> 20261213)."""
    today = today or datetime.date.today()
    return today.year * 10000 + today.month * 100 + today.day
