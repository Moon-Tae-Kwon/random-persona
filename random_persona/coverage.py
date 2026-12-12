"""Count the number of options per dimension in the dictionary, and how many times each option appears when a range of seeds
is drawn (read-only — writes no files).

The numbers produced here are observations, not a quality verdict. They are also unrelated to any real population distribution.
"""
from __future__ import annotations

import unicodedata
from collections import Counter
from statistics import median

from . import draw
from .catalog import Catalog
from .constraints import check_constraints

TARGET_DIMENSIONS, TARGET_OPTIONS = 48, 2000   # targets (suggested values). Only shown side by side with the actual numbers; not used for any verdict
NOTE = "관측값이지 품질 판정이 아니다. 무작위 조합의 노출 횟수일 뿐 실제 인구 분포를 모사하지 않는다."


def measure(catalog: Catalog, seed_start: int = 1, runs: int = 1000) -> dict:
    """Result of drawing one person for each of runs seeds starting at seed_start (the same person as `sample --seed N`) and counting."""
    if runs < 1:
        raise ValueError("runs must be >= 1")
    dims = catalog.active_dimensions()
    seen: Counter = Counter()
    not_applicable: Counter = Counter()
    violations = personas_with_violations = 0
    for seed in range(seed_start, seed_start + runs):
        persona = draw(catalog, seed)["personas"][0]
        errors = check_constraints(persona, catalog)
        violations += len(errors)
        personas_with_violations += bool(errors)
        for dim in dims:
            did = dim["dimension_id"]
            value = persona["attributes"].get(did)
            if value is None:
                not_applicable[did] += 1
            elif isinstance(value, dict):      # range-type: count the band the value falls into
                seen.update(o["option_id"] for o in _drawable(catalog, dim) if o["range"]["min"] <= value["min"] <= o["range"]["max"])
            else:
                seen[value] += 1
    rows = []
    for dim in dims:
        did = dim["dimension_id"]
        counts = [seen[o["option_id"]] for o in _drawable(catalog, dim)]
        rows.append({
            "dimension_id": did,
            "label": dim["labels_by_locale"].get("ko") or dim["labels_by_locale"]["en"],
            "label_en": dim["labels_by_locale"]["en"],
            "options": len(catalog.options_for(did, active_only=False)),
            "drawable_options": len(counts),
            "exposure": {"min": min(counts), "median": median(counts), "max": max(counts)} if counts else None,
            "never_drawn": counts.count(0),
            "not_applicable": not_applicable[did],
        })
    return {
        "dictionary_version": catalog.dictionary_version,
        "seed_start": seed_start,
        "runs": runs,
        "target": {"dimensions": TARGET_DIMENSIONS, "options": TARGET_OPTIONS},
        "actual": {
            "dimensions": len(catalog.dimensions),
            "active_dimensions": len(dims),
            "options": len(catalog.options),
            "drawable_options": sum(row["drawable_options"] for row in rows),
        },
        "constraint_violations": violations,
        "personas_with_violations": personas_with_violations,
        "never_drawn": sum(row["never_drawn"] for row in rows),
        "dimensions": rows,
        "note": NOTE,
    }


def _drawable(catalog: Catalog, dim: dict) -> list[dict]:
    """Drawable options: active bands for a range-type dimension, otherwise active options excluding group headings (same criterion as the sampler)."""
    if dim["value_type"] == "range":
        return [o for o in catalog.options_for(dim["dimension_id"]) if o.get("range")]
    return catalog.selectable_options(dim["dimension_id"])


NOTE_EN = "Observed counts, not a quality verdict. They are how often random combinations came up, not a model of any real population."


def render_coverage(report: dict, locale: str = "ko") -> str:
    """Turn a measure() result into a human-readable table (locale "ko" or "en")."""
    actual, target = report["actual"], report["target"]
    last = report["seed_start"] + report["runs"] - 1
    if locale == "en":
        lines = [
            f"dictionary {report['dictionary_version']} · seeds {report['seed_start']}-{last} ({report['runs']} draws, one persona each)",
            f"dimensions  {actual['dimensions']} ({actual['active_dimensions']} used for drawing)",
            f"options     {actual['options']} ({actual['drawable_options']} drawable)",
            f"constraint violations {report['constraint_violations']} (personas with a violation: {report['personas_with_violations']})",
            f"options never drawn {report['never_drawn']}",
            "",
        ]
        header = ("dimension", "options", "drawable", "min", "median", "max", "never", "n/a", "name")
        footer = ["", "min / median / max = how often one drawable option of that dimension came up (per band for range dimensions). "
                      "n/a = how often the dimension came out not applicable.", NOTE_EN]
        return "\n".join(lines + _table(report, header, "label_en") + footer)
    lines = [
        f"사전 버전 {report['dictionary_version']} · seed {report['seed_start']}~{last} ({report['runs']}회, 한 번에 한 명)",
        f"분류     실제 {actual['dimensions']}개(뽑는 데 쓰는 것 {actual['active_dimensions']}개) · 목표 {target['dimensions']}개",
        f"선택지   실제 {actual['options']}개(뽑힐 수 있는 것 {actual['drawable_options']}개) · 목표 {target['options']}개 이상",
        f"필수 제약 위반 {report['constraint_violations']}건(위반이 있는 페르소나 {report['personas_with_violations']}명)",
        f"한 번도 안 나온 선택지 {report['never_drawn']}개",
        "",
    ]
    lines += _table(report, ("분류 ID", "선택지", "뽑힐 수 있음", "최소", "중앙", "최대", "안 나옴", "해당 없음", "분류 이름"), "label")
    lines += ["", "최소·중앙·최대 = 그 분류의 뽑힐 수 있는 선택지 하나가 나온 횟수(범위형 분류는 구간별). 해당 없음 = 그 분류가 비어 나온 횟수.",
              "목표는 제안값이다. " + report["note"]]
    return "\n".join(lines)


def _table(report: dict, header: tuple, label_key: str) -> list[str]:
    lines = []
    table = [header]
    for row in report["dimensions"]:
        exposure = row["exposure"] or {"min": "-", "median": "-", "max": "-"}
        table.append((row["dimension_id"], row["options"], row["drawable_options"], exposure["min"], f"{exposure['median']:g}"
                      if row["exposure"] else "-", exposure["max"], row["never_drawn"], row["not_applicable"], row.get(label_key) or row["label"]))
    table = [[str(cell) for cell in line] for line in table]
    widths = [max(_width(line[i]) for line in table) for i in range(len(table[0]) - 1)]
    for line in table:
        cells = [line[0] + " " * (widths[0] - _width(line[0]))]
        cells += [" " * (widths[i] - _width(line[i])) + line[i] for i in range(1, len(widths))]
        lines.append("  ".join(cells + [line[-1]]))
    return lines


def _width(text: str) -> int:
    """Number of terminal columns (Hangul takes two columns)."""
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)
