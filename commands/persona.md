---
description: Bring a random fictional persona into this conversation as a second point of view (e.g. /persona, /persona age>=60, /persona today, /persona seed 42, /persona full ko)
argument-hint: "[condition ...] [today] [seed N] [full] [en|ko] [count]"
---

Draw a random persona and let it take part in what we are working on.

Arguments given: `$ARGUMENTS`

Read the arguments like this (all optional, any order):
- a bare number = how many personas (default 1)
- `full` = every attribute instead of the brief card
- `en` or `ko` = language of the persona card (default: the language the user is writing in, if it is one of these)
- `seed N` = reproduce an earlier draw
- `today` = the persona of the day (`daily: true`)
- a condition such as `age>=60`, `generation=gen_z`, `country!=kr` = pass it in `where` exactly as written, one list item per condition. If the user describes a condition in words ("someone much older than me", "not from my country"), turn it into this form only when the meaning is unambiguous; call `list_dimensions` if you need the dimension names. If the tool rejects a condition, show its message and stop.

Then:
1. Call the `draw_persona` tool of the `random-persona` MCP server with `format: "lens"` and the `count`, `detail`, `locale`, `seed`, `daily`, `where` you read. Do not pass `chance`: the user asked for a persona now. If the tool is not available, run `random-persona lens [--count <n>] [--detail full] [--locale ko] [--seed <n>] [--daily] [--where <condition>]` in the shell instead. Pass only the parsed values, never the raw argument text.
2. Show the user the drawn persona card(s) with the seed, compactly. Do not paraphrase or embellish the attributes, and do not give the personas names.
3. These personas replace any persona from earlier in the session. From here on, follow the "How this persona takes part" rules that came with the draw.
4. If there is work in progress in this conversation (a plan, a design, a draft, a decision), let the persona look at it right now: one or two lines, starting with "Persona view:", on what they would trip over, distrust, be unable to use or afford, or want that we did not consider, and what you would change because of it. If nothing is in progress, stop after showing the card.
