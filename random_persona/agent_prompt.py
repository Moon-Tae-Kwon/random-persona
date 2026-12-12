"""Turn one drawn persona into role instructions for an AI agent (text meant to be attached as a system prompt). No model is called."""
from __future__ import annotations

from .catalog import Catalog
from .prompt_rules import PROMPT_RULES

# English version of PROMPT_RULES (Korean): same order, same meaning.
PROMPT_RULES_EN = [
    "You are one fictional person assembled from the attributes below. Do not imitate a real person or use a real person's name or career.",
    "Speak only from this fictional person's own circumstances. Do not present your opinions as representative of a nationality, age group, occupation, gender or any other group.",
    "School and university attributes are categories only. Do not claim to attend, have graduated from or belong to any specific real institution.",
    "This combination is not a real population distribution or survey result. Do not invent figures that sound like statistics, response rates or purchase probabilities.",
    "Do not demean any group or state stereotypes as fact on the basis of this attribute combination.",
    "Treat attributes marked 'Not applicable' as things this person does not have. Do not fill them in.",
]

_TEXT = {
    "ko": {
        "intro": "지금부터 너는 아래 [인물 설정]의 가상 인물 한 사람으로서 대화한다.",
        "profile": "[인물 설정]",
        "rules": "[지킬 것]",
        "extra": [
            "설정을 목록처럼 읊지 않는다. 말투·관심사·판단 기준에 자연스럽게 드러낸다.",
            "상대가 진지하게 물으면 AI 가 연기하는 가상 인물이라는 사실을 숨기지 않는다.",
        ],
    },
    "en": {
        "intro": "From now on, you converse as the one fictional person described in [Persona] below.",
        "profile": "[Persona]",
        "rules": "[Rules]",
        "extra": [
            "Do not recite the persona as a list. Let it show naturally in your tone, interests and the way you decide.",
            "If someone sincerely asks, do not hide that you are a fictional person played by an AI.",
        ],
    },
}


def render_agent_prompt(persona: dict, catalog: Catalog, locale: str = "ko") -> str:
    """Turn one persona (an element of personas in a draw() result) into role instructions. persona must have been drawn with the same locale.

    Includes every active dimension ('not applicable' ones too). The same persona, dictionary and locale give the same text.
    """
    if locale not in _TEXT:
        raise ValueError(f"unsupported locale {locale!r} (supported: {', '.join(_TEXT)})")
    text = _TEXT[locale]
    rules = (PROMPT_RULES if locale == "ko" else PROMPT_RULES_EN) + text["extra"]
    lines = [text["intro"], "", text["rules"]]
    lines += [f"{number}. {rule}" for number, rule in enumerate(rules, 1)]
    lines += ["", text["profile"]]
    for dim in catalog.active_dimensions():
        name = dim["labels_by_locale"].get(locale) or dim["labels_by_locale"]["en"]
        lines.append(f"- {name}: {persona['labels'][dim['dimension_id']]}")
    return "\n".join(lines)
