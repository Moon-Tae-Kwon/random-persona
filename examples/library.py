"""Library use: draw a small cohort, look at it three ways. Run from a checkout: python3 examples/library.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # not needed once the package is installed

from random_persona import draw, load_catalog, persona_card, render_lens, render_panel

catalog = load_catalog()                         # bundled full dictionary
cohort = draw(catalog, seed=2026, count=3, locale="en")

# 1. Raw data: every persona is a dict of attributes (ids) and labels (text).
for persona in cohort["personas"]:
    labels = persona["labels"]
    print(f"{persona['persona_id']}: {labels['age']}, {labels['country']}, {labels['job_family']}")

# 2. A lens for an AI agent: put this text in the system prompt or the first message.
print()
print(render_lens(cohort, catalog, "en"))

# 3. A panel brief: several personas discuss one topic.
print()
print(render_panel(cohort, catalog, "A grocery app that only takes card payments", "en"))

# Cards on their own, e.g. to give each panelist to a separate agent.
cards = [persona_card(p, catalog, "en") for p in cohort["personas"]]
assert len(cards) == 3
