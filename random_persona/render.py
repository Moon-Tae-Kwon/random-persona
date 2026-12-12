"""Turn drawn personas into human-readable text."""
from __future__ import annotations

from .catalog import Catalog
from .prompt_rules import DISCLAIMER, DISCLAIMER_EN


def render_text(cohort: dict, catalog: Catalog, locale: str = "ko") -> str:
    """Turn a sample_cohort()/draw() result into human-readable text.
    'Not applicable' (null) attributes are not listed line by line; only their count is given."""
    ko = locale == "ko"
    total = len(cohort["personas"])
    lines = []
    for number, persona in enumerate(cohort["personas"], 1):
        lines.append((f"가상 페르소나 {number}/{total}" if ko else f"Fictional persona {number}/{total}") + f"  [{persona['persona_id']}]")
        skipped = 0
        for dim in catalog.active_dimensions():
            did = dim["dimension_id"]
            if persona["attributes"].get(did) is None:
                skipped += 1
                continue
            name = dim["labels_by_locale"].get(locale) or dim["labels_by_locale"]["en"]
            lines.append(f"  - {name}: {persona['labels'][did]}")
        if skipped:
            lines.append(f"  (해당 없음 {skipped}개 분류 생략)" if ko else f"  ({skipped} not-applicable dimension(s) omitted)")
        lines.append("")
    lines.append(f"seed {cohort['seed']} · " + (f"사전 버전 {cohort['dictionary_version']}" if ko else f"dictionary {cohort['dictionary_version']}"))
    lines.append(DISCLAIMER if ko else DISCLAIMER_EN)
    return "\n".join(lines)
