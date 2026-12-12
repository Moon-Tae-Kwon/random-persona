"""random_persona — draw random fictional personas from an attribute dictionary (standard library only).

    from random_persona import draw, load_catalog, render_text, render_lens, render_panel
    catalog = load_catalog()                    # bundled full dictionary; "starter" or a directory path also work
    cohort = draw(catalog, seed=42, count=3)    # same seed -> same people; no seed -> different every time
    print(render_text(cohort, catalog, "en"))
    print(render_lens(cohort, catalog, "en"))   # hand it to an AI agent as a perspective to consult

Personas are random combinations. They do not model real population distributions and never reproduce real people.
"""
from __future__ import annotations

import secrets

from .agent_prompt import render_agent_prompt
from .catalog import Catalog, CatalogError, Issue, load_catalog, validate_dir
from .constraints import check_constraints
from .lens import persona_card, render_lens
from .locale import default_locale
from .panel import panelists, render_panel
from .policy import SamplingPolicy
from .render import render_text
from .sampler import SamplingError, meaningful_relaxations, sample_cohort

__version__ = "0.2.0"
__all__ = [
    "Catalog", "CatalogError", "Issue", "SamplingError", "SamplingPolicy", "check_constraints", "default_locale", "draw",
    "load_catalog", "meaningful_relaxations", "panelists", "persona_card", "render_agent_prompt", "render_lens",
    "render_panel", "render_text", "sample_cohort", "validate_dir",
]


def draw(catalog: Catalog, seed: int | None = None, count: int = 1, locale: str | None = None) -> dict:
    """Draw `count` personas from the dictionary.

    Without a seed a new one is made and written to the result's "seed" — pass it back in to get the same people.
    Without a locale, default_locale() decides ("en" unless the environment says Korean).
    """
    if seed is None:
        seed = secrets.randbits(63)
    return sample_cohort(catalog, seed, policy=SamplingPolicy(cohort_size=count, locale=locale or default_locale()))
