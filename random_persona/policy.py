"""Sampling policy (everything is a setting — 60/30/10 is an initial suggested value)."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

MODES = ("under_explored", "uniform", "revisit")
DIVERSITY_AXES = {  # axis name -> dimension
    "country": "country", "age_band": "age", "job_family": "job_family", "thinking_style": "thinking_style",
}
# Axes added to the 4 default axes when the dictionary declares no axes — measured only if the dictionary has that dimension
# (a dictionary without it keeps the 4 default axes).
EXTENDED_DIVERSITY_AXES = {
    "world_region": "world_region", "upbringing": "upbringing_settlement",
    "occupation_group": "main_occupation_group", "ethnocultural": "ethnocultural_background",
}
# Combination signature: people with the same tuple of values for these dimensions count as 'the same combination' — candidates that do not
# overlap within one cohort · within the recent window are preferred (diversity.py). Used only when the dictionary has two or more of these dimensions.
SIGNATURE_DIMENSIONS = ("world_region", "generation", "main_occupation_group", "upbringing_settlement")
WIDE_COHORT = 8     # at this many people or more, the default diversity criterion is 5 axes · 5 distinct values (fewer people: 3 axes · 3 values)


@dataclass
class SamplingPolicy:
    mode_weights: dict = field(default_factory=lambda: {"under_explored": 0.6, "uniform": 0.3, "revisit": 0.1})
    cohort_size: int = 5
    history_window_days: int = 30
    exposure_alpha: float = 1.0          # under-explored weight = 1 / (1 + exposure count) ** alpha
    similarity_threshold: float = 0.5    # a candidate whose Jaccard similarity to recent combinations is at or above this value is pushed out
    candidates_per_slot: int = 6
    # Diversity criterion. If not specified it follows the head count: 8 people or more = 5 axes · 5 distinct values, fewer = 3 axes · 3 values.
    # In a dictionary with fewer measured axes than min_axes, all existing axes are required (sampler.evaluate_diversity).
    min_axes: int | None = None          # minimum number of axes that must be satisfied
    min_distinct: int | None = None      # minimum number of distinct values for one axis to count as 'diverse'
    max_cohort_attempts: int = 4
    max_persona_attempts: int = 50
    prompt_min: int = 12
    prompt_max: int = 20
    language_country_affinity: float = 0.7   # probability of picking the language in the country's lang: tag (not a fixed mapping)
    locale: str = "ko"

    def __post_init__(self) -> None:
        wide = self.cohort_size >= WIDE_COHORT
        if self.min_axes is None:
            self.min_axes = 5 if wide else 3
        if self.min_distinct is None:
            self.min_distinct = 5 if wide else 3
        unknown = set(self.mode_weights) - set(MODES)
        if unknown:
            raise ValueError(f"unknown sampling mode(s): {sorted(unknown)}")
        if any(w < 0 for w in self.mode_weights.values()) or sum(self.mode_weights.values()) <= 0:
            raise ValueError("mode_weights must be non-negative and sum to > 0")
        if not (1 <= self.prompt_min <= self.prompt_max):
            raise ValueError("prompt_min/prompt_max out of order")
        if self.cohort_size < 1 or self.candidates_per_slot < 1:
            raise ValueError("cohort_size and candidates_per_slot must be >= 1")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "SamplingPolicy":
        known = set(cls.__dataclass_fields__)
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"unknown policy field(s): {sorted(unknown)}")
        return cls(**data)

    @classmethod
    def from_file(cls, path: str | Path) -> "SamplingPolicy":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
