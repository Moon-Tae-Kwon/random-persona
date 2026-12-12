"""Persona panel ("agent mode"): several drawn personas discuss one topic, then the differences are kept, not averaged.

This module builds the brief for whatever runs the discussion — one model playing a moderated panel, or one
sub-agent per panelist. No model is called here.
"""
from __future__ import annotations

from .agent_prompt import PROMPT_RULES_EN
from .catalog import Catalog
from .lens import _check_locale, persona_card
from .prompt_rules import DISCLAIMER, DISCLAIMER_EN, PROMPT_RULES

_TEXT = {
    "en": {
        "title": "Persona panel", "topic": "Topic", "no_topic": "(use the topic of the current conversation)",
        "intro": ("{n} fictional people were drawn at random. Run a panel discussion among them on the topic, then "
                  "report what the panel exposes. The aim is to find what a like-minded team would miss."),
        "panelists": "Panelists", "procedure": "Procedure", "rules": "Rules for every panelist", "panelist": "Panelist",
        "steps": [
            "Round 1 - independent takes. Each panelist speaks in the first person, 3-5 sentences: their first reaction, "
            "their biggest concern, and what they would need before saying yes. Write each take without looking at the others.",
            "Round 2 - cross-talk. Each panelist answers the one they disagree with most, by label (P1, P2, ...), in 2-3 "
            "sentences. Panelists may change their mind, and say so when they do.",
            "Synthesis - as yourself, not as a panelist: (a) where the panel agrees, (b) disagreements that are still "
            "live - do not average them away, (c) blind spots in the original framing that no panelist was asked about "
            "but one of them raised, (d) concrete changes to make, most valuable first, each traced to the panelist(s) "
            "who motivated it.",
        ],
        "extra": [
            "Let the persona show in what each panelist notices and worries about, not in recited attributes.",
            "A panelist who has nothing at stake in the topic says so instead of inventing an opinion.",
            "Every panelist speaks in the language of the topic, whatever languages the persona lists.",
        ],
        "dictionary": "dictionary",
    },
    "ko": {
        "title": "페르소나 패널", "topic": "주제", "no_topic": "(지금 대화의 주제를 쓴다)",
        "intro": ("가상 인물 {n}명이 무작위로 뽑혔다. 이들이 주제를 두고 패널 토론을 하게 한 뒤, 토론에서 드러난 것을 보고한다. "
                  "목표는 생각이 비슷한 팀이라면 놓쳤을 것을 찾는 것이다."),
        "panelists": "패널", "procedure": "진행", "rules": "모든 패널이 지킬 것", "panelist": "패널",
        "steps": [
            "1라운드 - 각자 의견. 패널마다 1인칭으로 3~5문장: 첫 반응, 가장 큰 걱정, 찬성하려면 필요한 것. 다른 패널의 의견을 보지 않고 쓴다.",
            "2라운드 - 서로 답하기. 패널마다 가장 생각이 다른 패널을 번호(P1, P2, ...)로 짚어 2~3문장으로 답한다. 생각이 바뀌면 바뀌었다고 말한다.",
            "종합 - 패널이 아니라 진행자 본인으로서: (가) 패널이 동의한 것, (나) 아직 남은 이견 - 평균 내어 지우지 않는다, "
            "(다) 처음 질문의 틀에는 없었는데 패널이 꺼낸 사각지대, (라) 바꿀 것을 가치 큰 순서로 - 각각 어느 패널에게서 나왔는지 적는다.",
        ],
        "extra": [
            "페르소나는 속성을 읊는 것이 아니라 무엇을 눈여겨보고 걱정하는지에서 드러나게 한다.",
            "주제와 이해관계가 없는 패널은 의견을 지어내지 않고 없다고 말한다.",
            "모든 패널은 페르소나의 사용 언어와 상관없이 주제가 쓰인 언어로 말한다.",
        ],
        "dictionary": "사전 버전",
    },
}


def panelists(cohort: dict, catalog: Catalog, locale: str = "en", detail: str = "brief") -> list[dict]:
    """One entry per persona: {"label": "P1", "persona_id", "card": [lines], "attributes", "labels"} — for callers
    that run one sub-agent per panelist."""
    return [{"label": f"P{number}", "persona_id": persona["persona_id"],
             "card": persona_card(persona, catalog, locale, detail),
             "attributes": persona["attributes"], "labels": persona["labels"]}
            for number, persona in enumerate(cohort["personas"], 1)]


def render_panel(cohort: dict, catalog: Catalog, topic: str | None = None, locale: str = "en", detail: str = "brief") -> str:
    """draw() result (count >= 2 recommended) + topic -> the panel brief (Markdown)."""
    _check_locale(locale)
    text = _TEXT[locale]
    members = panelists(cohort, catalog, locale, detail)
    rules = list(PROMPT_RULES if locale == "ko" else PROMPT_RULES_EN) + text["extra"]
    lines = [f"# {text['title']}  (seed {cohort['seed']} · {text['dictionary']} {cohort['dictionary_version']})", "",
             f"**{text['topic']}:** {(topic or '').strip() or text['no_topic']}", "",
             text["intro"].format(n=len(members)), "", f"## {text['panelists']}"]
    for member in members:
        lines += [f"### {member['label']}  [{member['persona_id']}]", *member["card"], ""]
    lines.append(f"## {text['procedure']}")
    lines += [f"{number}. {step}" for number, step in enumerate(text["steps"], 1)]
    lines += ["", f"## {text['rules']}"]
    lines += [f"{number}. {rule}" for number, rule in enumerate(rules, 1)]
    lines += ["", DISCLAIMER if locale == "ko" else DISCLAIMER_EN]
    return "\n".join(lines)
