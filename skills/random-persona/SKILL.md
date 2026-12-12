---
name: random-persona
description: Draw random fictional personas to widen the perspectives considered. Use when the user asks for other points of view, "who are we missing", user or customer personas, an outsider review of a plan, design, copy or product decision, or a multi-persona discussion; also when a decision is being made with only one kind of user in mind.
---

# Random persona

A dictionary of 66 dimensions and 5,000+ options (age, place, work, upbringing, habits, constraints, values ...) from which fictional people are drawn at random. The draw is random on purpose: the people you would think to ask are the ones you already had in mind.

## How to draw

Prefer the `random-persona` MCP tools:
- `draw_persona` with `count`, `format` (`lens` default, `roleplay`, `text`, `json`), `detail` (`brief`, `full`), `locale` (`en`, `ko`), `seed`
- `persona_panel` with `topic`, `count` for a moderated discussion brief
- `list_dimensions` to see what the dictionary covers

Without MCP, the same from a shell: `random-persona lens -n 3`, `random-persona panel -n 5 "<topic>"`, `random-persona sample --json`, `random-persona prompt`.

## How to use what you draw

1. **Lens, not costume.** Keep working as yourself. Check the plan, design, wording or decision against each persona: what would they not understand, not be able to afford or reach, distrust, or want that nobody asked for?
2. **Report only what changes something.** One line per finding ("Persona check: ..."). No finding, no line.
3. **Draw again rather than steer.** If a persona seems irrelevant, that is often the point. Do not hand-pick attributes to get the persona you expected; redraw, or draw several.
4. **Several beats one.** For decisions that matter, draw 5-8 and look at where they disagree. For a full discussion use `persona_panel` (or `/persona-panel`), ideally one `persona-panelist` sub-agent per persona so the takes are independent.
5. **Keep the seed.** Every draw prints a seed; the same seed and dictionary version reproduce the same people.

## What a persona is not

- Not a real person. Never attach a real name, employer or biography.
- Not a representative. One persona is one invented individual, not "what people in country X think".
- Not data. The draw does not follow any real population distribution; do not quote it as research or invent percentages from it.
