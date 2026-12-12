# random-persona

[한국어](README.ko.md)

**A randomly drawn fictional person in every new AI session, so your thinking does not narrow to the people you already had in mind.**

Teams, and the AI agents that work for them, keep designing for the same few imagined users. `random-persona` draws
people at random from a dictionary of **66 dimensions and 5,269 options** (age, country, work, upbringing, habits,
constraints, values ...) and hands them to your agent as a *lens*: a perspective to check plans, designs and wording
against. It is not a role to play, and it never calls a model.

- **Claude Code plugin**: a new persona is injected at every session start; `/persona`, `/persona 8`, `/persona-panel <topic>`
- **MCP server**: the same engine as tools for any agent
- **CLI and library**: Python (standard library only, 3.9+) and JavaScript (Node 18+, no dependencies), same seed, same people
- **Panel mode**: several personas discuss a topic, and the disagreements are kept rather than averaged away

```console
$ random-persona lens --seed 42
# Random persona lens  (seed 42 · dictionary 0.2.0)

One fictional person was drawn at random for this session. Purpose: keep our thinking from narrowing. This is a perspective to consult, not a role to play.

## Persona  [p_3ef3790796c2d0d9]
- Age: 55 years old
- Country / region: South Africa
- Household composition: Three-generation household
- Education stage: In short-cycle tertiary education
- Learning interest: Listening to classical music
- Employment type: On parental leave
- Industry: Social welfare services
- Job family: Social work counselling and case management
- Daily routine pattern: Includes an afternoon nap
- Hobby: Scale model building
- Decision style: Decides after long deliberation
- Thinking style: Strips away the unnecessary
- Value priority: Leaving a legacy
- Life goal: Mark personal milestones that might otherwise pass unnoticed
- Everyday pain point: Laundry will not dry
- Household finances while growing up: Tight but stable
- Migration generation: Second generation (parents migrated, born locally)
- Main lifetime occupation: sub-major group: Market-oriented skilled forestry, fishery and hunting workers

## How to use this lens
1. Keep working as yourself. Do not role-play, change your tone, or bring the persona up in routine replies.
2. When you plan, design, name things, write for an audience or choose between options, stop once and ask how this person would meet it: what they would not understand, could not afford or access, would distrust, or would want that nobody asked for.
3. If the lens changes your answer or exposes a blind spot, say so in one line starting with "Persona check:". If it changes nothing, say nothing.
4. Each persona is one invented individual, not a spokesperson for a country, age group, job or any other group. Do not generalise from it, do not invent statistics, and do not attach a real person's name or career to it.
```

> Personas are random combinations. They do **not** model any real population, are **not** survey data, and never
> reproduce a real person.

## Install

### Claude Code plugin

```
/plugin install random-persona --marketplace Moon-Tae-Kwon/random-persona
```

On older Claude Code versions: `/plugin marketplace add Moon-Tae-Kwon/random-persona`, then `/plugin install random-persona@random-persona`.
Needs `python3` (3.9+) on your PATH; nothing else is installed.

What you get:

| | |
|---|---|
| **Session start** | Every new session begins with one freshly drawn persona lens in context. Resuming or compacting a session keeps its persona; `/clear` draws a new one. |
| `/persona` | Redraw. `/persona 8` draws eight, `/persona 3 full ko` gives full cards in Korean, `/persona seed 42` reproduces a draw. If work is in progress, the lens is applied to it immediately. |
| `/persona-panel <topic>` | Panel discussion: one sub-agent per persona gives an independent take, then cross-talk, then a synthesis of agreement, live disagreements, blind spots and ranked changes. `/persona-panel 7 <topic>` for seven panelists. |
| `persona-panelist` agent | The sub-agent that speaks as one drawn persona. |
| `random-persona` skill | Tells the agent when and how to draw personas on its own. |
| MCP tools | `draw_persona`, `persona_panel`, `list_dimensions` |

Settings are environment variables, all optional:

| Variable | Default | Meaning |
|---|---|---|
| `RANDOM_PERSONA` | on | `off` disables the session-start injection |
| `RANDOM_PERSONA_COUNT` | `1` | personas injected at session start |
| `RANDOM_PERSONA_DETAIL` | `brief` | `brief` = 12-20 attributes picked for prompts, `full` = every attribute |
| `RANDOM_PERSONA_LOCALE` | `en` (`ko` on a Korean system) | language of cards and instructions |
| `RANDOM_PERSONA_CATALOG` | `full` | bundled dictionary name (`full`, `starter`) or a path to your own |
| `RANDOM_PERSONA_SEED` | new each session | fix the draw |

### MCP server (any agent)

```json
{
  "mcpServers": {
    "random-persona": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Moon-Tae-Kwon/random-persona", "random-persona", "mcp"]
    }
  }
}
```

With Claude Code: `claude mcp add random-persona -- uvx --from git+https://github.com/Moon-Tae-Kwon/random-persona random-persona mcp`.
If the package is already installed, the command is simply `random-persona mcp`. The server speaks MCP over stdio,
uses no network and calls no model.

| Tool | Arguments | Returns |
|---|---|---|
| `draw_persona` | `count`, `format` (`lens` · `roleplay` · `text` · `json`), `detail`, `locale`, `seed`, `catalog` | the drawn personas in the chosen form |
| `persona_panel` | `topic`, `count`, `detail`, `locale`, `seed`, `catalog` | the brief for a moderated panel discussion |
| `list_dimensions` | `locale`, `catalog` | what the dictionary covers |

Prompts `persona_lens` and `persona_panel` are also exposed for clients that surface MCP prompts.

### Python

```console
$ pip install git+https://github.com/Moon-Tae-Kwon/random-persona
$ random-persona sample            # or run without installing: uvx --from git+https://github.com/Moon-Tae-Kwon/random-persona random-persona sample
```

```python
from random_persona import draw, load_catalog, render_lens, render_panel, render_agent_prompt

catalog = load_catalog()                      # bundled full dictionary; "starter" or a directory also work
cohort = draw(catalog, count=5, locale="en")  # pass seed=... to reproduce; cohort["seed"] tells you what was used
for persona in cohort["personas"]:
    print(persona["persona_id"], persona["labels"]["country"], persona["labels"]["job_family"])

print(render_lens(cohort, catalog, "en"))                           # perspective to consult
print(render_panel(cohort, catalog, "Should signup need a phone number?", "en"))   # panel brief
print(render_agent_prompt(cohort["personas"][0], catalog, "en"))    # role-play system prompt
```

### JavaScript

```console
$ npx github:Moon-Tae-Kwon/random-persona lens
```

```js
import { loadCatalog, draw, renderLens } from "random-persona";

const catalog = loadCatalog();
const cohort = draw(catalog, { count: 3, locale: "en" });
console.log(renderLens(cohort, catalog, "en"));
```

The JavaScript engine is a port of the Python one, including Python's random number generator: the same seed and
dictionary give the same personas in both languages. Shared golden vectors in `tests/vectors/` hold the two together.

## Command line

| Command | What it does |
|---|---|
| `random-persona sample [-n N] [--json]` | draw personas and print every attribute |
| `random-persona lens [-n N] [--detail full]` | draw personas as a lens for an agent |
| `random-persona prompt` | draw one persona as a role-play system prompt (prompt on stdout, seed on stderr) |
| `random-persona panel [-n N] <topic>` | draw panelists and print the panel brief |
| `random-persona validate [--catalog DIR]` | check a dictionary; problems are reported as file, item, reason |
| `random-persona coverage` | count options per dimension and how often each is drawn |
| `random-persona mcp` | run the MCP server |

Common options: `--seed N` (same seed, same result), `--locale en|ko`, `--catalog full|starter|<dir>`.
Exit codes: `0` ok · `1` validation failed or a drawn persona broke a dictionary constraint · `2` the dictionary is not valid, nothing drawn.

## Panel mode

```console
$ random-persona panel -n 5 "Should the signup form require a phone number?"
```

prints a brief with five panelists and a procedure: independent first-person takes, one round of cross-talk, then a
synthesis that lists agreement, **disagreements that are still live**, blind spots in the original framing, and
concrete changes traced to the panelists who motivated them. Paste it into any model, or let the Claude Code plugin
run it with one sub-agent per panelist (`/persona-panel`), which keeps the takes independent.

## The dictionary

| Group | Dimensions | Examples |
|---|---|---|
| Demographics & environment | 8 | age, country / region, city of residence, living environment, language |
| Education | 8 | education stage, school type, major, vocational training, learning style |
| Economy & occupation | 8 | employment type, career stage, industry, job family, job role |
| Lifestyle | 8 | housing type, main transport mode, daily routine pattern, family care, hobby |
| Technology & cognition | 8 | digital proficiency, primary device, AI familiarity, decision style, thinking style |
| Values & context | 8 | value priority, time constraint, accessibility need, life goal, everyday pain point |
| Upbringing & background | 7 | settlement type and household finances while growing up, parental education, migration generation |
| Cultural background & region | 5 | continent, world region, size of place, ethnocultural background, range of languages |
| Occupation classification | 3 | main lifetime occupation at three levels (ISCO-08) |
| Generation & digital | 3 | generation, when digital use began, digital access conditions |

Every option has English and Korean labels. The engine is more than a dice roll per dimension:

- **Applicability rules** keep combinations coherent (a 9-year-old has no career stage; languages lean towards the drawn country).
- **Cohorts are spread out**: when you draw several people, candidates that repeat a country, age band, occupation group or upbringing already in the cohort lose to ones that do not.
- **Under-explored options are favoured** when you pass a history of earlier draws.
- **A blocklist** rejects fields and label patterns that would point at real people.
- **Reproducible**: seed + dictionary version fully determine the result.

Bring your own dictionary with `--catalog <dir>`: copy `random_persona/starter_catalog` (8 dimensions, 51 options) and
edit. Format: [docs/DICTIONARY-SCHEMA.md](docs/DICTIONARY-SCHEMA.md). Adding options or whole dimensions to the
bundled dictionary is the most useful contribution: [CONTRIBUTING.md](CONTRIBUTING.md).

## What this is not

- **Not a population sample.** A persona from "country X" says nothing about people in country X.
- **Not research.** Use it to find questions and blind spots, then go ask real people.
- **Not real people.** No names, no real institutions, no biographies. The role-play prompt tells the model not to hide that it is an AI playing a fictional person.

## Development

```console
$ python3 -m pytest          # Python tests (pytest is the only dev dependency)
$ node --test js/test/*.test.mjs       # JavaScript tests, including Python/JS parity
$ python3 scripts/gen_vectors.py   # regenerate shared golden vectors after an engine or dictionary change
```

## Licence

Code: [MIT](LICENSE). Dictionary data: [CC0-1.0](LICENSE-DATA.md), with identifiers and structure from public standards credited in
[DATA-SOURCES.md](DATA-SOURCES.md).
