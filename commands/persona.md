---
description: Draw random fictional personas as a lens for this conversation (e.g. /persona, /persona 8, /persona 3 full ko)
argument-hint: "[count] [full] [en|ko] [seed N]"
---

Draw a random persona lens and apply it to what we are working on.

Arguments given: `$ARGUMENTS`

Read the arguments like this (all optional, any order):
- a bare number = how many personas (default 1)
- `full` = every attribute instead of the brief card
- `en` or `ko` = language of the persona card (default: the language the user is writing in, if it is one of these)
- `seed N` = reproduce an earlier draw

Then:
1. Call the `draw_persona` tool of the `random-persona` MCP server with `format: "lens"` and the `count`, `detail`, `locale`, `seed` you read. If the tool is not available, run `random-persona lens --count <n> [--detail full] [--locale ko] [--seed <n>]` in the shell instead. Pass only the parsed values, never the raw argument text.
2. Show the user the drawn persona card(s) with the seed, compactly. Do not paraphrase or embellish the attributes, and do not give the personas names.
3. These personas replace any persona lens from earlier in the session. From here on, follow the "How to use this lens" rules that came with the draw.
4. If there is work in progress in this conversation (a plan, a design, a draft, a decision), apply the lens to it right now: for each persona, one or two lines on what they would trip over, distrust, be unable to use or afford, or want that we did not consider. Mark anything that should change what we do. If nothing is in progress, stop after showing the cards.
