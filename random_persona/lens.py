"""Persona "lens": a drawn persona handed to an AI agent as a perspective to consult — not a role to play.

The point is to keep a working session from narrowing to the people it already has in mind. The agent keeps
working as itself and checks plans, designs and wording against one (or a few) randomly drawn fictional people.
No model is called here; this only builds text.
"""
from __future__ import annotations

from .catalog import Catalog
from .prompt_rules import DISCLAIMER, DISCLAIMER_EN

DETAILS = ("brief", "full")

_TEXT = {
    "en": {
        "title": "Random persona lens",
        "why": ("{who} drawn at random for this session. Purpose: keep our thinking from narrowing. "
                "This is a perspective to consult, not a role to play."),
        "one": "One fictional person was", "many": "{n} fictional people were",
        "persona": "Persona", "how": "How to use this lens",
        "rules": [
            "Keep working as yourself. Do not role-play, change your tone, or bring the persona up in routine replies.",
            "When you plan, design, name things, write for an audience or choose between options, stop once and ask how "
            "this person would meet it: what they would not understand, could not afford or access, would distrust, or "
            "would want that nobody asked for.",
            "If the lens changes your answer or exposes a blind spot, say so in one line starting with \"Persona check:\". "
            "If it changes nothing, say nothing.",
            "Each persona is one invented individual, not a spokesperson for a country, age group, job or any other group. "
            "Do not generalise from it, do not invent statistics, and do not attach a real person's name or career to it.",
        ],
        "dictionary": "dictionary",
    },
    "ko": {
        "title": "랜덤 페르소나 렌즈",
        "why": "{who} 이번 세션에 무작위로 뽑혔다. 목적은 사고가 좁아지는 것을 막는 것이다. 연기할 역할이 아니라 참고할 관점이다.",
        "one": "가상 인물 한 명이", "many": "가상 인물 {n}명이",
        "persona": "페르소나", "how": "이 렌즈를 쓰는 법",
        "rules": [
            "평소대로 일한다. 이 인물을 연기하거나 말투를 바꾸거나, 일상적인 답변에서 페르소나를 먼저 꺼내지 않는다.",
            "계획·설계·이름 짓기·독자가 있는 글·선택지 고르기를 할 때 한 번 멈추고 묻는다: 이 사람이라면 어떻게 받아들일까 — "
            "무엇을 이해하지 못하고, 감당하거나 접근하지 못하고, 믿지 않고, 아무도 묻지 않았지만 원할까.",
            "렌즈 때문에 답이 달라지거나 놓친 점이 드러나면 \"페르소나 점검:\" 으로 시작하는 한 줄로 알린다. 달라지는 것이 없으면 아무 말도 하지 않는다.",
            "페르소나는 지어낸 한 사람일 뿐 국가·연령대·직업 등 어떤 집단의 대표가 아니다. 일반화하지 않고, 통계를 지어내지 않고, "
            "실존 인물의 이름·경력을 붙이지 않는다.",
        ],
        "dictionary": "사전 버전",
    },
}


def _check_locale(locale: str) -> dict:
    if locale not in _TEXT:
        raise ValueError(f"unsupported locale {locale!r} (supported: {', '.join(_TEXT)})")
    return _TEXT[locale]


def persona_card(persona: dict, catalog: Catalog, locale: str = "en", detail: str = "brief") -> list[str]:
    """Lines "- <dimension>: <value>" for one persona (an element of draw()["personas"], drawn in the same locale).

    detail="brief": only the attributes the engine picked for prompts (persona["prompt_attributes"], about 12-20 on
    the full dictionary). detail="full": every applicable attribute. Not-applicable attributes are left out.
    """
    _check_locale(locale)
    if detail not in DETAILS:
        raise ValueError(f"unsupported detail {detail!r} (supported: {', '.join(DETAILS)})")
    chosen = set(persona.get("prompt_attributes") or []) if detail == "brief" else None
    lines = []
    for dim in catalog.active_dimensions():
        did = dim["dimension_id"]
        if persona["attributes"].get(did) is None or (chosen is not None and did not in chosen):
            continue
        name = dim["labels_by_locale"].get(locale) or dim["labels_by_locale"]["en"]
        lines.append(f"- {name}: {persona['labels'][did]}")
    return lines


def render_lens(cohort: dict, catalog: Catalog, locale: str = "en", detail: str = "brief", footer: str | None = None) -> str:
    """draw() result -> the lens text (Markdown). Same cohort, dictionary, locale and detail give the same text."""
    text = _check_locale(locale)
    personas = cohort["personas"]
    who = text["one"] if len(personas) == 1 else text["many"].format(n=len(personas))
    lines = [f"# {text['title']}  (seed {cohort['seed']} · {text['dictionary']} {cohort['dictionary_version']})", "",
             text["why"].format(who=who), ""]
    for number, persona in enumerate(personas, 1):
        head = text["persona"] if len(personas) == 1 else f"{text['persona']} {number}"
        lines.append(f"## {head}  [{persona['persona_id']}]")
        lines += persona_card(persona, catalog, locale, detail)
        lines.append("")
    lines.append(f"## {text['how']}")
    lines += [f"{number}. {rule}" for number, rule in enumerate(text["rules"], 1)]
    if footer:
        lines += ["", footer]
    lines += ["", DISCLAIMER if locale == "ko" else DISCLAIMER_EN]
    return "\n".join(lines)
