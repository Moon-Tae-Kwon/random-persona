import re

import pytest

import random_persona as rp
from random_persona.catalog import BUNDLED_CATALOGS

HANGUL = re.compile("[가-힣]")


@pytest.fixture(scope="module", params=["full", "starter"])
def catalog(request):
    return rp.load_catalog(request.param)


def test_bundled_dictionaries_are_valid_and_sized():
    assert set(BUNDLED_CATALOGS) == {"full", "starter"}
    for name in BUNDLED_CATALOGS:
        assert rp.validate_dir(name) == []
    full, starter = rp.load_catalog("full"), rp.load_catalog("starter")
    assert (len(full.dimensions), len(full.options)) == (85, 5762)
    assert (len(starter.dimensions), len(starter.options)) == (8, 51)


def test_default_dictionary_is_full_and_env_can_change_it(monkeypatch):
    assert rp.load_catalog().root == BUNDLED_CATALOGS["full"]
    monkeypatch.setenv("RANDOM_PERSONA_CATALOG", "starter")
    assert rp.load_catalog().root == BUNDLED_CATALOGS["starter"]
    assert rp.load_catalog("full").root == BUNDLED_CATALOGS["full"]


def test_same_seed_same_people_and_other_seed_other_people(catalog):
    a, b = rp.draw(catalog, seed=42, count=3, locale="en"), rp.draw(catalog, seed=42, count=3, locale="en")
    assert a == b
    assert rp.draw(catalog, seed=43, count=3, locale="en")["personas"] != a["personas"]


def test_no_seed_means_a_new_seed_that_reproduces_the_draw(catalog):
    first, second = rp.draw(catalog, locale="en"), rp.draw(catalog, locale="en")
    assert first["seed"] != second["seed"]
    assert rp.draw(catalog, seed=first["seed"], locale="en") == first


def test_drawn_personas_never_violate_the_dictionary(catalog):
    for seed in range(1, 121):
        for persona in rp.draw(catalog, seed=seed, locale="en")["personas"]:
            assert rp.check_constraints(persona, catalog) == [], seed


def test_every_active_dimension_has_a_value_or_is_not_applicable(catalog):
    persona = rp.draw(catalog, seed=7, locale="en")["personas"][0]
    ids = [d["dimension_id"] for d in catalog.active_dimensions()]
    assert sorted(persona["attributes"]) == sorted(ids) and sorted(persona["labels"]) == sorted(ids)
    assert set(persona["prompt_attributes"]) <= set(ids)


def test_a_cohort_of_eight_is_spread_out():
    catalog = rp.load_catalog("full")
    for seed in (1, 2, 3):
        cohort = rp.draw(catalog, seed=seed, count=8, locale="en")
        assert len({p["persona_id"] for p in cohort["personas"]}) == 8
        assert cohort["diversity"]["met"], cohort["diversity"]
        assert len({p["attributes"]["country"] for p in cohort["personas"]}) >= 5


def test_labels_follow_the_locale(catalog):
    en = rp.draw(catalog, seed=5, locale="en")["personas"][0]
    ko = rp.draw(catalog, seed=5, locale="ko")["personas"][0]
    assert en["attributes"] == ko["attributes"]          # same person, different language
    assert not HANGUL.search(" ".join(en["labels"].values()))
    assert HANGUL.search(" ".join(ko["labels"].values()))


def test_seeds_beyond_64_bits_work(catalog):
    seed = 2 ** 80 + 12345
    assert rp.draw(catalog, seed=seed, locale="en") == rp.draw(catalog, seed=seed, locale="en")


def test_default_locale_reads_the_environment():
    assert rp.default_locale({}) == "en"
    assert rp.default_locale({"LANG": "ko_KR.UTF-8"}) == "ko"
    assert rp.default_locale({"LANG": "ko_KR.UTF-8", "RANDOM_PERSONA_LOCALE": "en"}) == "en"
    assert rp.default_locale({"LC_ALL": "de_DE.UTF-8", "LANG": "ko_KR.UTF-8"}) == "en"


def test_a_broken_dictionary_is_refused_with_file_item_reason(starter_copy):
    from conftest import read_json, write_json
    path = starter_copy / "options" / "hobby.json"
    data = read_json(path)
    data["options"][0]["dimension_id"] = "no_such_dimension"
    write_json(path, data)
    issues = rp.validate_dir(starter_copy)
    assert issues and all(i.file and i.reason for i in issues)
    with pytest.raises(rp.CatalogError):
        rp.load_catalog(starter_copy)


def test_blocklist_rejects_a_real_person_style_label(starter_copy):
    from conftest import read_json, write_json
    path = starter_copy / "options" / "hobby.json"
    data = read_json(path)
    data["options"][0]["labels_by_locale"]["en"] = "Fan of Dr. John Smith"
    write_json(path, data)
    assert rp.validate_dir(starter_copy)
