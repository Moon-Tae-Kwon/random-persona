import re

import pytest

import random_persona as rp
from random_persona.agent_prompt import PROMPT_RULES_EN
from random_persona.prompt_rules import PROMPT_RULES

HANGUL = re.compile("[가-힣]")
FULL = rp.load_catalog("full")


def cards(text):
    return [line for line in text.splitlines() if line.startswith("- ")]


def test_lens_is_a_perspective_not_a_role():
    cohort = rp.draw(FULL, seed=3, locale="en")
    text = rp.render_lens(cohort, FULL, "en")
    assert text.startswith("# Random persona lens  (seed 3 · dictionary ")
    assert "not a role to play" in text and "Persona check:" in text
    assert "From now on, you converse as" not in text
    assert not HANGUL.search(text)
    assert rp.render_lens(cohort, FULL, "en") == text


def test_brief_card_is_the_prompt_subset_and_full_card_is_everything_applicable():
    cohort = rp.draw(FULL, seed=3, locale="en")
    persona = cohort["personas"][0]
    brief, full = rp.persona_card(persona, FULL, "en", "brief"), rp.persona_card(persona, FULL, "en", "full")
    applicable = [d for d, v in persona["attributes"].items() if v is not None]
    assert len(full) == len(applicable)
    assert len(brief) == len([d for d in persona["prompt_attributes"] if persona["attributes"][d] is not None])
    assert 8 <= len(brief) <= 20 < len(full)
    assert set(brief) <= set(full)
    for line in full:
        assert not line.endswith(": Not applicable")


def test_lens_with_several_personas_and_korean():
    cohort = rp.draw(FULL, seed=9, count=3, locale="ko")
    text = rp.render_lens(cohort, FULL, "ko", footer="FOOTER")
    assert text.count("## 페르소나 ") == 3 and "FOOTER" in text and "페르소나 점검:" in text
    for persona in cohort["personas"]:
        assert persona["persona_id"] in text


def test_panel_brief_has_every_panelist_the_topic_and_the_rules():
    cohort = rp.draw(FULL, seed=5, count=4, locale="en")
    text = rp.render_panel(cohort, FULL, "Should onboarding ask for a phone number?", "en")
    assert "**Topic:** Should onboarding ask for a phone number?" in text
    for number, persona in enumerate(cohort["personas"], 1):
        assert f"### P{number}  [{persona['persona_id']}]" in text
    for rule in PROMPT_RULES_EN:
        assert rule in text
    assert "do not average them away" in text
    members = rp.panelists(cohort, FULL, "en")
    assert [m["label"] for m in members] == ["P1", "P2", "P3", "P4"]
    assert all(m["card"] for m in members)


def test_panel_without_topic_and_in_korean():
    cohort = rp.draw(FULL, seed=5, count=2, locale="ko")
    text = rp.render_panel(cohort, FULL, "", "ko")
    assert "(지금 대화의 주제를 쓴다)" in text
    for rule in PROMPT_RULES:
        assert rule in text


def test_roleplay_prompt_lists_every_active_dimension():
    persona = rp.draw(FULL, seed=2, locale="en")["personas"][0]
    text = rp.render_agent_prompt(persona, FULL, "en")
    assert len(cards(text)) == len(FULL.active_dimensions())
    assert "do not hide that you are a fictional person played by an AI" in text
    assert not HANGUL.search(text)


def test_text_rendering_ends_with_the_disclaimer_in_the_same_language():
    cohort = rp.draw(FULL, seed=2, locale="en")
    assert not HANGUL.search(rp.render_text(cohort, FULL, "en"))
    assert "does not reproduce any real person" in rp.render_text(cohort, FULL, "en")


@pytest.mark.parametrize("call", [
    lambda c: rp.render_lens(c, FULL, "fr"), lambda c: rp.render_panel(c, FULL, "x", "fr"),
    lambda c: rp.render_lens(c, FULL, "en", "everything"),
])
def test_unsupported_locale_or_detail_is_an_error(call):
    with pytest.raises(ValueError):
        call(rp.draw(FULL, seed=1, locale="en"))
