"""Persona "lens": a drawn persona handed to an AI agent as a second point of view in the conversation.

The point is to offset the lean of one's own data and habits of thought. The agent keeps working as itself; the
randomly drawn fictional person looks at plans, designs and wording with it and says what it sees.
No model is called here; this only builds text.
"""
from __future__ import annotations

from .catalog import Catalog
from .prompt_rules import DISCLAIMER, DISCLAIMER_EN

DETAILS = ("brief", "full")

_TEXT = {
    "en": {
        "title": "Random persona",
        "why": ("{who} drawn at random and {joins} this session as a second point of view. Purpose: the data and the "
                "habits of thought behind this work lean one way; a stranger's view shows what they leave out."),
        "one": "One fictional person was", "many": "{n} fictional people were", "joins_one": "joins", "joins_many": "join",
        "persona": "Persona", "how": "How this persona takes part",
        "rules": [
            "Keep doing the work as yourself. The persona does not take over the conversation, and you do not imitate "
            "how they would speak.",
            "In your first reply after this persona arrives, tell the user in one short line who has joined: age, place "
            "and two or three attributes that stand out.",
            "When there is a plan, a design, a name, a text for an audience or a choice between options, let this person "
            "look at it: what would they not understand, be unable to afford or reach, distrust, or want that nobody "
            "asked for? Say it as a short aside that starts with \"Persona view:\" and add what you would change because of it.",
            "Speak for the persona only when it adds something. Nothing to add, no aside; never repeat a point already made.",
            "Each persona is one invented individual, not a spokesperson for a country, age group, job or any other group. "
            "Do not generalise from it, do not invent statistics, and do not attach a real person's name or career to it.",
        ],
        "dictionary": "dictionary",
    },
    "ko": {
        "title": "랜덤 페르소나",
        "why": ("{who} 무작위로 뽑혀 이번 세션에 또 하나의 시각으로 함께한다. 목적: 이 작업 뒤에 있는 데이터와 생각의 습관은 "
                "한쪽으로 기울어 있다. 낯선 사람의 시각이 거기서 빠진 것을 드러낸다."),
        "one": "가상 인물 한 명이", "many": "가상 인물 {n}명이", "joins_one": "", "joins_many": "",
        "persona": "페르소나", "how": "이 페르소나가 함께하는 방식",
        "rules": [
            "일은 평소대로 본인으로서 한다. 페르소나가 대화를 넘겨받지 않으며, 이 인물의 말투를 흉내 내지 않는다.",
            "이 페르소나가 온 뒤 첫 답변에서 누가 함께하게 됐는지 한 줄로 알린다: 나이, 사는 곳, 눈에 띄는 속성 두세 가지.",
            "계획·설계·이름·독자가 있는 글·선택지 고르기가 나오면 이 사람이 그것을 보게 한다: 무엇을 이해하지 못하고, 감당하거나 "
            "접근하지 못하고, 믿지 않고, 아무도 묻지 않았지만 원할까. \"페르소나 시각:\" 으로 시작하는 짧은 곁말로 말하고, "
            "그래서 무엇을 바꿀지 덧붙인다.",
            "보탤 것이 있을 때만 페르소나의 시각을 말한다. 보탤 것이 없으면 곁말도 없다. 이미 한 지적을 되풀이하지 않는다.",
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
    joins = text["joins_one"] if len(personas) == 1 else text["joins_many"]
    lines = [f"# {text['title']}  (seed {cohort['seed']} · {text['dictionary']} {cohort['dictionary_version']})", "",
             text["why"].format(who=who, joins=joins), ""]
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
