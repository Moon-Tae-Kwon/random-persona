#!/usr/bin/env python3
"""Regenerate the golden vectors in tests/vectors/ from the Python engine.

    python3 scripts/gen_vectors.py            # rewrite tests/vectors/*.json
    python3 scripts/gen_vectors.py --check    # exit 1 if the files on disk differ from what the engine produces now

The vectors pin the behaviour that the Python package and the JavaScript port (js/) must share: for the same
dictionary, seed, count and locale both must draw the same personas and render the same texts. js/test/ reads these
files; a Python test can read the same files to detect an unintended change of the engine. Regenerate them (and say
so in the change) whenever the engine or a bundled dictionary changes on purpose.

Every file is a JSON object with "format": 1. Integers that may exceed 2**53 (seeds, getrandbits results) are stored
as decimal strings, because JavaScript's JSON.parse cannot hold them exactly.

The seeds in the files are not exactly the ones listed below: the repository hygiene test (tests/test_hygiene.py)
rejects any run of exactly 12 digits, and hex hashes and persona ids contain one now and then. For each case the
generator starts at the listed seed and moves it by SEED_STEP until the case has no such run, so always read the seed from
the case itself.

Hashes
------
sha256(text) always means the hex SHA-256 of the UTF-8 bytes of the text.
canonical(obj) = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).
comparable(cohort) = {"seed": str(cohort["seed"]), "dictionary_version": cohort["dictionary_version"],
                      "relaxations": meaningful_relaxations(cohort),
                      "personas": [{"persona_id", "attributes", "labels", "prompt_attributes"} for each persona]}

tests/vectors/cohorts.json — draw(catalog, seed, count, locale)
    {"format": 1, "cases": [{
        "catalog": "full" | "starter",        bundled dictionary name
        "seed": "<decimal string>", "count": <int>, "locale": "en" | "ko",
        "topic": "<panel topic>",
        "dictionary_version": "<str>",
        "cohort_sha256": sha256(canonical(comparable(cohort))),
        "json_sha256": sha256 of the stdout of `random-persona sample --json` for these arguments, i.e.
                       json.dumps(cohort with relaxations = meaningful_relaxations(cohort), ensure_ascii=False, indent=1) + "\n",
        "persona_ids": [persona_id, ...],
        "first_persona": the first persona in full, with "seed" as a decimal string,
        "text_sha256": {"text": render_text(cohort, catalog, locale),
                        "lens_brief": render_lens(..., "brief"), "lens_full": render_lens(..., "full"),
                        "panel": render_panel(cohort, catalog, topic, locale, "brief"),
                        "agent_prompt": render_agent_prompt(first persona, catalog, locale)}   (each value is a sha256)
    }, ...]}

tests/vectors/history.json — sample_cohort(catalog, seed, history=..., policy=SamplingPolicy(cohort_size=count, locale=locale), now=now)
    {"format": 1, "cases": [{
        "catalog", "seed", "count", "locale"   as above
        "history": [{"seed": "<decimal string>", "count": <int>, "sampled_at": "<ISO time>" | null}, ...]
                   each entry stands for the bundle {"sampled_at": sampled_at, "personas": draw(catalog, seed, count, locale)["personas"]}
        "now": "<ISO time>" | null,
        "history_considered": cohort["history_considered"],
        "modes": [sampling[i]["mode"], ...], "revisit_of": [sampling[i]["revisit_of"], ...],
        "cohort_sha256": as above,
        "json_sha256": sha256(json.dumps(cohort, ensure_ascii=False, indent=1) + "\n")     (relaxations untouched)
    }, ...]}

tests/vectors/rng.json — random.Random(seed) method results
    {"format": 1, "cases": [{
        "seed": "<str>", "seed_type": "str" | "int"      ("int": the seed is int(seed))
        "ops": [[name, args...], ...], "results": [...]  one result per op, in order, on one generator:
            ["random"]              -> float
            ["randrange", n]        -> int               randrange(n)
            ["randint", a, b]       -> int
            ["shuffle", n]          -> list              list(range(n)) after shuffle()
            ["choices", [w, ...]]   -> int               choices(range(len(w)), w)[0]
            ["choices_uniform", n]  -> int               choices(range(n))[0]
            ["getrandbits", k]      -> "<decimal string>"
    }, ...]}

tests/vectors/numeric.json — number formatting the JSON output depends on
    {"format": 1, "round4": [[x, round(x, 4)], ...], "float_repr": [[x, repr(x)], ...]}
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from random_persona import (  # noqa: E402
    SamplingPolicy, draw, load_catalog, meaningful_relaxations, render_agent_prompt, render_lens, render_panel,
    render_text, sample_cohort,
)

VECTOR_DIR = ROOT / "tests" / "vectors"
FORMAT = 1
BIG_SEED = 2 ** 53 + 1                      # not representable as a JavaScript number
HUGE_SEED = 2 ** 63 - 25                    # the size of a seedless draw's seed (63 random bits)
COHORT_ARGS = [(1, 1), (7, 1), (42, 3), (2026, 8), (BIG_SEED, 3), (HUGE_SEED, 1), (-5, 2)]     # (seed, count)
SEED_STEP = 1000
TWELVE_DIGITS = re.compile(r"(?<![\d.])\d{12}(?![\d.])")     # what tests/test_hygiene.py takes for an account number
TOPIC = "Should the sign-up form ask for a phone number?"
HISTORY_CASES = [   # (catalog, seed, count, locale, [(history seed, history count, sampled_at)], now)
    ("full", 3, 5, "en", [(100, 5, None)], None),
    ("full", 4, 5, "ko", [(101, 3, None), (102, 3, None)], None),
    ("full", 5, 8, "en", [(103, 8, None)], None),
    ("full", 6, 5, "en", [(104, 5, "2026-01-10T00:00:00Z"), (105, 5, "2025-11-01T00:00:00")], "2026-01-20T12:00:00+09:00"),
    ("full", 8, 5, "en", [(3, 5, None)], None),
    ("full", 10, 12, "ko", [(106, 2, None)], None),
    ("starter", 3, 5, "en", [(100, 5, None)], None),
    ("starter", 4, 8, "ko", [(101, 4, None), (102, 4, "2026-01-19T23:59:59.500000+00:00")], "2026-01-20T00:00:00"),
    ("starter", 9, 5, "en", [(107, 1, None)], None),
    ("starter", 12, 3, "ko", [(108, 6, None)], None),
]


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def first_clean(build_case, seed: int) -> dict:
    """build_case(seed), moving the seed by SEED_STEP until the case holds no run of exactly 12 digits."""
    for attempt in range(200):
        case = build_case(seed + attempt * (SEED_STEP if seed >= 0 else -SEED_STEP))     # a negative seed stays negative
        if not TWELVE_DIGITS.search(json.dumps(case, ensure_ascii=False, indent=1)):
            return case
    raise RuntimeError(f"no seed near {seed} gives a case without a 12-digit run")


def comparable(cohort: dict) -> dict:
    return {
        "seed": str(cohort["seed"]), "dictionary_version": cohort["dictionary_version"],
        "relaxations": meaningful_relaxations(cohort),
        "personas": [{k: p[k] for k in ("persona_id", "attributes", "labels", "prompt_attributes")} for p in cohort["personas"]],
    }


def cohort_vectors(catalogs: dict) -> dict:
    cases = []
    for name, catalog in catalogs.items():
        for locale in ("en", "ko"):
            for base_seed, count in COHORT_ARGS:
                def build_case(seed, name=name, catalog=catalog, locale=locale, count=count):
                    cohort = draw(catalog, seed, count, locale)
                    first = cohort["personas"][0]
                    printed = dict(cohort, relaxations=meaningful_relaxations(cohort))
                    return {
                        "catalog": name, "seed": str(seed), "count": count, "locale": locale, "topic": TOPIC,
                        "dictionary_version": cohort["dictionary_version"],
                        "cohort_sha256": sha256(canonical(comparable(cohort))),
                        "json_sha256": sha256(json.dumps(printed, ensure_ascii=False, indent=1) + "\n"),
                        "persona_ids": [p["persona_id"] for p in cohort["personas"]],
                        "first_persona": dict(first, seed=str(first["seed"])),
                        "text_sha256": {
                            "text": sha256(render_text(cohort, catalog, locale)),
                            "lens_brief": sha256(render_lens(cohort, catalog, locale, "brief")),
                            "lens_full": sha256(render_lens(cohort, catalog, locale, "full")),
                            "panel": sha256(render_panel(cohort, catalog, TOPIC, locale, "brief")),
                            "agent_prompt": sha256(render_agent_prompt(first, catalog, locale)),
                        },
                    }
                cases.append(first_clean(build_case, base_seed))
    return {"format": FORMAT, "cases": cases}


def history_vectors(catalogs: dict) -> dict:
    cases = []
    for name, base_seed, count, locale, bundles, now in HISTORY_CASES:
        catalog = catalogs[name]
        history = [{"sampled_at": at, "personas": draw(catalog, h_seed, h_count, locale)["personas"]}
                   for h_seed, h_count, at in bundles]

        def build_case(seed, name=name, catalog=catalog, count=count, locale=locale, bundles=bundles, now=now, history=history):
            cohort = sample_cohort(catalog, seed, history=history, policy=SamplingPolicy(cohort_size=count, locale=locale), now=now)
            return {
                "catalog": name, "seed": str(seed), "count": count, "locale": locale,
                "history": [{"seed": str(h_seed), "count": h_count, "sampled_at": at} for h_seed, h_count, at in bundles],
                "now": now,
                "history_considered": cohort["history_considered"],
                "modes": [s["mode"] for s in cohort["sampling"]],
                "revisit_of": [s["revisit_of"] for s in cohort["sampling"]],
                "cohort_sha256": sha256(canonical(comparable(cohort))),
                "json_sha256": sha256(json.dumps(cohort, ensure_ascii=False, indent=1) + "\n"),
            }
        cases.append(first_clean(build_case, base_seed))
    return {"format": FORMAT, "cases": cases}


def rng_vectors() -> dict:
    plan = random.Random(20260101)       # only integer draws: the plan is the same on every Python version
    seeds = [("7:0.2.0", "str"), ("42:0.1.0", "str"), (f"{BIG_SEED}:0.2.0", "str"), ("-5:0.2.0", "str"), ("", "str"),
             ("a", "str"), ("시드 seed é", "str"), ("x" * 131, "str"), ("0", "int"), ("12345", "int"),
             (str(-(2 ** 70) - 3), "int"), (str(2 ** 32), "int")]
    cases = []
    for seed, seed_type in seeds:
        ops = []
        for _ in range(40):
            kind = plan.randrange(7)
            if kind == 0:
                ops.append(["random"])
            elif kind == 1:
                ops.append(["randrange", plan.choice([1, 2, 3, 7, 100, 5269, 2 ** 16, 2 ** 31 + 5, 2 ** 32 - 1])])
            elif kind == 2:
                low = plan.randrange(-50, 50)
                ops.append(["randint", low, low + plan.randrange(0, 90)])
            elif kind == 3:
                ops.append(["shuffle", plan.randrange(0, 12)])
            elif kind == 4:
                ops.append(["choices", [plan.randrange(0, 5) / 4 + (1.0 / (1 + plan.randrange(4))) for _ in range(plan.randrange(1, 9))]])
            elif kind == 5:
                ops.append(["choices_uniform", plan.randrange(1, 1000)])
            else:
                ops.append(["getrandbits", plan.choice([1, 5, 31, 32, 33, 53, 63, 64, 100])])
        rng = random.Random(int(seed) if seed_type == "int" else seed)
        results = []
        for op in ops:
            name = op[0]
            if name == "random":
                results.append(rng.random())
            elif name == "randrange":
                results.append(rng.randrange(op[1]))
            elif name == "randint":
                results.append(rng.randint(op[1], op[2]))
            elif name == "shuffle":
                items = list(range(op[1]))
                rng.shuffle(items)
                results.append(items)
            elif name == "choices":
                results.append(rng.choices(range(len(op[1])), op[1])[0])
            elif name == "choices_uniform":
                results.append(rng.choices(range(op[1]))[0])
            else:
                results.append(str(rng.getrandbits(op[1])))
        cases.append({"seed": seed, "seed_type": seed_type, "ops": ops, "results": results})
    return {"format": FORMAT, "cases": cases}


def numeric_vectors() -> dict:
    plan = random.Random(20260102)
    xs = [m / 32 for m in range(-7, 40, 2)]                      # exact ties at the fifth decimal
    xs += [0.0, 1.0, 0.5, 0.00005, 0.00015, 0.12345, 0.12355, 2.675, 1e-05, 0.99995, 0.999949999]
    for _ in range(150):
        a, b = plan.randrange(0, 80), plan.randrange(1, 140)     # ratios of small integers, like Jaccard similarities
        xs.append(a / b)
    reprs = [0.0, 1.0, 0.6, 0.3, 0.1, 0.7, 0.5, 100.0, 1e-04, 1e-05, 1.5e-07, 1e15, 1e16, 1.2345e17, 123456789.125,
             0.0001234, 1 / 3, 2 / 3, 5e-324, 1.7976931348623157e308, -2.5, 0.30000000000000004]
    return {"format": FORMAT, "round4": [[x, round(x, 4)] for x in xs], "float_repr": [[x, repr(x)] for x in reprs]}


def build() -> dict:
    catalogs = {"full": load_catalog("full"), "starter": load_catalog("starter")}
    return {
        "cohorts.json": cohort_vectors(catalogs), "history.json": history_vectors(catalogs),
        "rng.json": rng_vectors(), "numeric.json": numeric_vectors(),
    }


def main(argv: list) -> int:
    check = "--check" in argv
    stale = []
    for name, data in build().items():
        text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
        if TWELVE_DIGITS.search(text):
            raise RuntimeError(f"{name} holds a run of exactly 12 digits (tests/test_hygiene.py rejects it) - change its inputs")
        path = VECTOR_DIR / name
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            VECTOR_DIR.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"wrote tests/vectors/{name} ({len(text.encode('utf-8'))} bytes)")
    if stale:
        print("stale vectors: " + ", ".join(stale) + " - run: python3 scripts/gen_vectors.py")
        return 1
    if check:
        print("vectors are up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
