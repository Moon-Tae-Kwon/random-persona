import re

import pytest

import random_persona as rp

HANGUL = re.compile("[가-힣]")
FULL = rp.load_catalog("full")


def cards(text):
    return [line for line in text.splitlines() if line.startswith("- ")]


def test_lens_is_a_second_point_of_view_not_a_role():
    cohort = rp.draw(FULL, seed=3, locale="en")
    text = rp.render_lens(cohort, FULL, "en")
    assert text.startswith("# Random persona  (seed 3 · dictionary ")
    assert "joins this session as a second point of view" in text and "Persona view:" in text
    assert "you do not imitate" in text and "panel" not in text.lower()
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
    assert text.count("## 페르소나 ") == 3 and "FOOTER" in text and "페르소나 시각:" in text
    for persona in cohort["personas"]:
        assert persona["persona_id"] in text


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
    lambda c: rp.render_lens(c, FULL, "fr"), lambda c: rp.persona_card(c["personas"][0], FULL, "fr"),
    lambda c: rp.render_lens(c, FULL, "en", "everything"),
])
def test_unsupported_locale_or_detail_is_an_error(call):
    with pytest.raises(ValueError):
        call(rp.draw(FULL, seed=1, locale="en"))


def test_the_panel_discussion_is_gone():
    """0.3.0: the product is one persona joining a conversation, not personas debating each other."""
    assert not hasattr(rp, "render_panel") and not hasattr(rp, "panelists")
    several = rp.render_lens(rp.draw(FULL, seed=9, count=3, locale="en"), FULL, "en")
    assert "3 fictional people were drawn at random and join this session" in several
