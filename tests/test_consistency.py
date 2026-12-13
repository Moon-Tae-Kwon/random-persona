"""Combinations that do not fit together are never drawn (contract: tests/vectors/consistency.json, shared with js/test)."""
import re

import pytest
from conftest import REPO, read_json

import random_persona as rp
from random_persona.rules import age_of, rules_ok

CONTRACT = read_json(REPO / "tests" / "vectors" / "consistency.json")
COHORTS = 240      # x 5 personas


@pytest.fixture(scope="module")
def catalog():
    return rp.load_catalog("full")


@pytest.fixture(scope="module")
def personas(catalog):
    drawn = []
    for seed in range(1, COHORTS + 1):
        cohort = rp.draw(catalog, count=5, seed=seed, locale="en")
        assert rp.sampler.meaningful_relaxations(cohort) == []
        drawn.extend(p["attributes"] for p in cohort["personas"])
    return drawn


def matching(catalog, spec):
    options = catalog.options_for(spec["dimension"])
    if "options" in spec:
        found = [o for o in options if o["option_id"] in spec["options"]]
        assert len(found) == len(spec["options"]), spec
    else:
        found = [o for o in options if set(o["tags"]) & set(spec["tags"]) and not catalog.is_group_node(o["option_id"])]
        assert found, spec
    return found


def without_age(rules):
    return {k: v for k, v in rules.items() if k not in ("age_min", "age_max")}


def merged_rules(catalog, option):
    """Rules of the option together with those of its dimension, age limits aside."""
    return [without_age(option["applicability_rules"]), without_age(catalog.dimension(option["dimension_id"])["applicability_rules"])]


def test_the_contract_lists_real_dimensions_and_options(catalog):
    assert len(CONTRACT["never"]) >= 20 and len(CONTRACT["requires"]) >= 25 and len(CONTRACT["age"]) >= 15
    for pair in CONTRACT["never"]:
        assert pair["why"] and matching(catalog, pair["a"]) and matching(catalog, pair["b"])
        orders = [catalog.dimension(pair[side]["dimension"])["sampling_order"] for side in "ab"]
        assert orders[0] < orders[1], pair["why"]            # b is drawn after a, so b's rules can see a


def test_rules_make_every_forbidden_pair_impossible(catalog):
    for pair in CONTRACT["never"]:
        for a in matching(catalog, pair["a"]):
            for b in matching(catalog, pair["b"]):
                attrs = {a["dimension_id"]: a["option_id"]}
                allowed = all(rules_ok(rules, attrs, catalog) for rules in merged_rules(catalog, b))
                assert not allowed, f"{a['option_id']} + {b['option_id']}: {pair['why']}"


def test_rules_enforce_every_requirement_and_age_limit(catalog):
    for item in CONTRACT["requires"]:
        rules = catalog.option(item["option"])["applicability_rules"]
        assert set(rules["requires_tags"][item["dimension"]]) <= set(item["tags"]), item
        assert any(set(o["tags"]) & set(item["tags"]) for o in catalog.options_for(item["dimension"])), item      # someone can meet it
    for item in CONTRACT["age"]:
        rules = catalog.option(item["option"])["applicability_rules"]
        if "min" in item:
            assert rules["age_min"] >= item["min"], item
        if "max" in item:
            assert rules["age_max"] <= item["max"], item
        assert rules.get("age_min", 0) <= rules.get("age_max", 200), item
    for item in CONTRACT["not_applicable_below"]:
        assert catalog.dimension(item["dimension"])["applicability_rules"]["age_min"] >= item["age"]
    for item in CONTRACT["not_applicable_when"]:
        dim, when = catalog.dimension(item["dimension"]), item["when"]
        assert dim["nullable"] and set(when["tags"]) <= set(dim["applicability_rules"]["excludes_tags"][when["dimension"]]), item
        assert catalog.dimension(when["dimension"])["sampling_order"] < dim["sampling_order"]


def test_no_drawn_persona_contains_a_forbidden_combination(catalog, personas):
    assert len(personas) == COHORTS * 5
    tags = {o["option_id"]: set(o["tags"]) for o in catalog.options}
    for pair in CONTRACT["never"]:
        a_ids = {o["option_id"] for o in matching(catalog, pair["a"])}
        b_ids = {o["option_id"] for o in matching(catalog, pair["b"])}
        da, db = pair["a"]["dimension"], pair["b"]["dimension"]
        hits = [p for p in personas if p.get(da) in a_ids and p.get(db) in b_ids]
        assert not hits, pair["why"]
    seen = set()
    for attrs in personas:
        age = age_of(attrs, catalog)
        for item in CONTRACT["requires"]:
            if attrs.get(item["option"].split(".")[0]) == item["option"]:
                seen.add(item["option"])
                assert tags[attrs[item["dimension"]]] & set(item["tags"]), item
        for item in CONTRACT["age"]:
            if attrs.get(item["option"].split(".")[0]) == item["option"]:
                seen.add(item["option"])
                assert item.get("min", 0) <= age <= item.get("max", 200), item
        for item in CONTRACT["not_applicable_below"]:
            if age < item["age"]:
                assert attrs[item["dimension"]] is None, item
        for item in CONTRACT["not_applicable_when"]:
            if tags[attrs[item["when"]["dimension"]]] & set(item["when"]["tags"]):
                assert attrs[item["dimension"]] is None, item["why"]
            else:
                seen.add(item["dimension"] + ":applies")
    assert any(a["residence_city"] is None for a in personas) and "residence_city:applies" in seen
    listed = {i["option"] for i in CONTRACT["requires"] + CONTRACT["age"]}
    assert len(seen) >= len(listed) * 0.9          # the check above was exercised, not vacuous


def test_every_new_option_can_actually_be_drawn(catalog, personas):
    """A rule that fits nobody would silently delete an option."""
    new_dims = CONTRACT["new_dimensions"]
    assert len(new_dims) == 19 and all(catalog.has_dimension(d) for d in new_dims)
    drawn = {v for p in personas for v in p.values() if isinstance(v, str)}
    missing = [o["option_id"] for d in new_dims for o in catalog.options_for(d) if o["option_id"] not in drawn]
    assert len(missing) <= 8, missing              # 1,200 people over ~25 options per dimension: nearly all appear
    for option in (o for d in new_dims for o in catalog.options_for(d)):      # and none is ruled out by its own rules
        rules = option["applicability_rules"]
        assert rules.get("age_min", 0) <= rules.get("age_max", 200), option["option_id"]
        for dim, tags in (rules.get("requires_tags") or {}).items():
            holders = [o for o in catalog.options_for(dim) if set(o["tags"]) & set(tags)]
            assert holders, (option["option_id"], dim, tags)
            banned = set((rules.get("excludes_tags") or {}).get(dim, []))
            assert any(not (set(o["tags"]) & banned) for o in holders), (option["option_id"], dim)


# --- stereotypes -----------------------------------------------------------------------------------------------------

# Dimensions that say who a person is or where they come from. A trait (how someone decides, talks, trusts, pays ...)
# must never be made more or less likely by one of these: that would write a stereotype into the dictionary.
IDENTITY = {"country", "residence_city", "origin_region", "language", "migration_experience", "migration_generation",
            "ethnocultural_background", "continent", "world_region", "multilingualism", "disability_status",
            "accessibility_need", "generation", "upbringing_settlement", "childhood_economic_status",
            "childhood_family_structure", "parental_education", "parental_occupation_group", "city_size"}
# The only rules allowed to look at an identity dimension: geography and identity facts that describe each other.
IDENTITY_COHERENCE = {("continent", "country"), ("world_region", "country"), ("migration_generation", "origin_region"),
                      ("migration_generation", "migration_experience"), ("upbringing_settlement", "origin_region"),
                      ("disability_status", "accessibility_need"),
                      # a recent move to or from another country is itself a migration fact, not a trait
                      ("life_event", "migration_experience")}
TRAIT_GROUPS = {"tech_cognition", "values_context", "mindset", "interaction", "trust_money", "situation"}
GROUP_WORDS = re.compile(
    r"(?i)\b(women|woman|men|man|girls?|boys?|female|male|elderly|old people|seniors?|boomers?|millennials?|gen ?z|"
    r"asians?|africans?|europeans?|americans?|westerners?|foreigners?|immigrants?|muslims?|christians?|jews?|jewish|"
    r"hindus?|buddhists?|typical|like most|as usual for)\b"
    r"|여자|남자|여성|남성|노인|어르신|요즘 애들|젊은 것들|외국인|이민자|동양인|서양인|흑인|백인|답게|치고는"
)


def rule_references(rules):
    return set(rules.get("requires_tags") or {}) | set(rules.get("excludes_tags") or {})


def test_no_trait_depends_on_who_someone_is(catalog):
    found = set()
    for dim in catalog.dimensions:
        refs = set(rule_references(dim["applicability_rules"]))
        for option in catalog.options_for(dim["dimension_id"]):
            refs |= rule_references(option["applicability_rules"])
        found |= {(dim["dimension_id"], ref) for ref in refs & IDENTITY}
    assert found == IDENTITY_COHERENCE, found ^ IDENTITY_COHERENCE
    moves = {"life_event.moved_country", "life_event.returned_home_country"}        # the only life events that may look at it
    for option in catalog.options_for("life_event"):
        if "migration_experience" in rule_references(option["applicability_rules"]):
            assert option["option_id"] in moves, option["option_id"]


# Attitudes may not be limited by age. The only age rules allowed in the attitude dimensions are the ones a law, an
# account, a payment or a device makes necessary; each is listed here with the reason, so adding one is a decision.
ATTITUDE_DIMENSIONS = ("cognitive_tendency", "uncertainty_response", "time_orientation", "motivation_driver", "stress_response",
                       "change_attitude", "communication_style", "conflict_style", "collaboration_style", "feedback_preference",
                       "help_seeking", "trust_basis", "privacy_attitude", "money_attitude")
NO_UPPER_AGE_LIMIT_EXCEPT = {"privacy_attitude.guardian_manages_accounts", "money_attitude.asks_guardian_to_pay"}     # minors


def test_attitudes_are_not_limited_by_age(catalog):
    for dim in ATTITUDE_DIMENSIONS:
        assert not {"age_min", "age_max"} & set(catalog.dimension(dim)["applicability_rules"]), dim
        for option in catalog.options_for(dim):
            rules = option["applicability_rules"]
            if "age_max" in rules:
                assert option["option_id"] in NO_UPPER_AGE_LIMIT_EXCEPT, option["option_id"]
            assert rules.get("age_min", 0) <= 19, option["option_id"]      # nothing here waits for middle age
    for dim in ("cognitive_tendency", "uncertainty_response", "motivation_driver", "stress_response", "feedback_preference"):
        limited = [o["option_id"] for o in catalog.options_for(dim) if {"age_min", "age_max"} & set(o["applicability_rules"])]
        assert limited in ([], ["uncertainty_response.wants_guarantees"]), limited      # a refund presumes a purchase


def test_trait_labels_do_not_name_groups_of_people(catalog):
    trait_dims = [d["dimension_id"] for d in catalog.dimensions if d["group_id"] in TRAIT_GROUPS]
    assert len(trait_dims) >= 35
    hits = []
    for dim in trait_dims:
        for option in catalog.options_for(dim):
            for locale, label in option["labels_by_locale"].items():
                if GROUP_WORDS.search(label):
                    hits.append(f"{option['option_id']} [{locale}] {label}")
    assert hits == []
