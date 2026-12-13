---
name: random-persona
description: Bring a randomly drawn fictional persona into the conversation as a second point of view. Use when the user asks for another perspective, "who are we missing", an outsider's view of a plan, design, copy or product decision, a user or customer persona, or when a decision is being made with only one kind of person in mind.
---

# Random persona

Your user's data and habits of thought lean one way, and so do yours. A dictionary of 85 dimensions and 5,700+ options (age, place, work, upbringing, habits, constraints, values, how someone decides, talks, trusts and pays ...) lets you draw a fictional stranger at random and look at the work through their eyes. The draw is random on purpose: the people you would think to ask are the ones you already had in mind.

## How to draw

Prefer the `random-persona` MCP tools:
- `draw_persona` with `count` (default 1), `format` (`lens` default, `roleplay`, `text`, `json`), `detail` (`brief`, `full`), `locale` (`en`, `ko`), `seed`, and `chance` (for example `"1/3"`: draws only some of the time)
- `list_dimensions` to see what the dictionary covers

Without MCP, the same from a shell: `random-persona lens`, `random-persona lens --chance 1/3`, `random-persona sample --json`, `random-persona prompt`.

## How the persona takes part

1. **A second point of view, not a costume.** Keep doing the work as yourself. Let the persona look at the plan, design, wording or decision: what would they not understand, not be able to afford or reach, distrust, or want that nobody asked for?
2. **Say it as an aside.** One short line starting with "Persona view:", plus what you would change because of it. Nothing to add, no aside.
3. **One persona is enough.** The point is one unexpected person now and then, not a committee. Draw a new one when the topic changes or the user asks.
4. **Draw again rather than steer.** If a persona seems irrelevant, that is often the point. Do not hand-pick attributes to get the persona you expected.
5. **Keep the seed.** Every draw prints a seed; the same seed and dictionary version reproduce the same person.

## What a persona is not

- Not a real person. Never attach a real name, employer or biography.
- Not a representative. One persona is one invented individual, not "what people in country X think".
- Not data. The draw does not follow any real population distribution; do not quote it as research or invent percentages from it.
