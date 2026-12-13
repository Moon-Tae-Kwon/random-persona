<p align="center">
  <img src="docs/assets/banner.svg" alt="random-persona: a stranger's point of view, now and then" width="100%">
</p>

<p align="center">
  <b>English</b> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/Moon-Tae-Kwon/random-persona/releases"><img alt="release" src="https://img.shields.io/github/v/tag/Moon-Tae-Kwon/random-persona?label=release&color=3d5a80"></a>
  <a href="LICENSE"><img alt="code: MIT" src="https://img.shields.io/badge/code-MIT-3d5a80"></a>
  <a href="LICENSE-DATA.md"><img alt="data: CC0-1.0" src="https://img.shields.io/badge/data-CC0--1.0-3d5a80"></a>
  <img alt="dependencies: 0" src="https://img.shields.io/badge/dependencies-0-2a9d8f">
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-98c1d9">
  <img alt="Node 18+" src="https://img.shields.io/badge/node-18%2B-98c1d9">
  <img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-ee6c4d">
  <img alt="MCP server" src="https://img.shields.io/badge/MCP-server-ee6c4d">
</p>

**Your data leans one way. So do your habits of thought. Now and then, `random-persona` lets a stranger look at your work.**

One fictional person, drawn at random from a dictionary of **85 dimensions and 5,762 options**, joins your AI
session as a second point of view and says what they see. Not a committee, not a role-play, and not every time.

<p align="center">
  <img src="docs/assets/demo-session.svg" alt="A real Claude Code session: the persona introduces itself in one line, the answer follows, and a 'Persona view' aside changes the plan" width="860">
</p>

<sub>A real session, unedited (Claude Code, seed 13). The transcripts are in <a href="docs/assets/transcripts">docs/assets/transcripts</a>.</sub>

## Install in 30 seconds

In Claude Code:

```
/plugin marketplace add Moon-Tae-Kwon/random-persona
/plugin install random-persona@random-persona
```

Then start a new session, or type `/persona` to meet someone right away. Needs `python3` (3.9+) on your PATH;
nothing else is installed.

Not on Claude Code? The same engine is an [MCP server, a CLI and a library](#works-with).

```console
$ uvx --from git+https://github.com/Moon-Tae-Kwon/random-persona random-persona lens
$ npx github:Moon-Tae-Kwon/random-persona lens
```

## Why

There is one reason, and it is simple.

- **Your data is skewed.** The examples you paste, the users you have met, the cases you remember: all of them
  come from where you already stand.
- **Your thinking is skewed.** You ask the questions you know how to ask. So does your agent: it answers inside
  the frame you gave it, fluently, and the frame stays invisible.
- **You cannot list what you did not think of.** "Consider other users" brings back the users you already had in
  mind.

A random draw does not have that problem. It hands you someone you would not have chosen: a 62-year-old who has
just moved countries, a 13-year-old on a shared family computer, a night-shift worker with a cracked phone. One
such person looking at your plan is often enough to show what the plan assumed.

**Same question, with and without.** Both answers are real and unedited ([transcripts](docs/assets/transcripts)).
The question: *"I am building a tool-lending app for my neighbourhood. Plan the sign-up form: which fields, in what
order, and how we verify people. Keep it under 150 words."*

<table>
<tr><th width="50%">Without a persona</th><th width="50%">With one random persona (seed 13)</th></tr>
<tr><td valign="top">

*"**Mobile number**: confirmed by SMS code"*, then *"a **neighbour vouch**: an existing member confirms the
newcomer, or the newcomer enters an invite code."*

A sound plan for someone who holds their own phone and types in their own code.

</td><td valign="top">

*"Joining: a fictional 77-year-old from Georgia, a part-time worker and keen learner who uses devices through a
helper."*

**Persona view:** *"someone else operates their device, so the SMS code and password end up with the helper. I
would add an "I am signing up for someone else" option and in-person sign-up through a vouching neighbour."*

</td></tr>
</table>

<details>
<summary>Both answers in full</summary>

Without a persona:

```text
**Fields, in order**

1. **Full name**: shown to neighbours as first name plus initial.
2. **Email and password** (or magic link): confirmed by an emailed link.
3. **Mobile number**: confirmed by SMS code and used for pickup coordination.
4. **Home address**: checked against your neighbourhood boundary, and only the street name is shown to others.
5. **Profile photo** (optional): helps people recognise each other at handover.
6. **Agreement checkbox**: lending rules and damage policy.

Leave "tools you can lend" until after sign-up, so the form stays short.

**Verification**

Email and SMS prove the person is reachable, but not that they live locally. For that, I recommend a **neighbour vouch**: an existing member confirms the newcomer, or the newcomer enters an invite code. This is cheap and fits a community built on trust.

As a fallback for people who know no one yet, post a code to their address.

New members can browse straight away, but borrowing unlocks only once they are verified.
```

With one random persona:

```text
*Joining: a fictional 77-year-old from Georgia, a part-time worker and keen learner who uses devices through a helper.*

**Fields, in order**
1. Full name
2. Mobile number (SMS code sent straight away)
3. Home address (confirms they live in the neighbourhood)
4. Password or passkey
5. Agreement to the lending rules (care, return dates, damage)
6. Optional: photo and tools they can lend

I left out email; the phone number is both login and contact.

**Verification**
- **Phone:** SMS code at step 2.
- **Address:** a current member vouches, or a postcard with a code goes to the address. Browsing opens at once; borrowing unlocks once verified.
- **No ID uploads:** too heavy for neighbours, and risky data to hold.

**Persona view:** someone else operates their device, so the SMS code and password end up with the helper. I would add an "I am signing up for someone else" option and in-person sign-up through a vouching neighbour.
```

</details>

This is one run of each, not a benchmark, and the example was picked because it shows the idea clearly: of the
four personas we tried on this question, this one changed the plan the most. Model answers vary, some personas add
only a detail, and a persona with nothing to add says nothing.

> Personas are random combinations. They do **not** model any real population, are **not** survey data, and never
> reproduce a real person. A persona is a prompt for questions, not an answer about people.

## What you get

| | |
|---|---|
| **A persona now and then** | About one new session in three starts with one freshly drawn persona in context. It introduces itself in one line, then speaks up only when it has something to add ("Persona view: ..."). |
| **`/persona`** | Meet someone right now. `/persona age>=60` · `/persona today` · `/persona seed 42` · `/persona full ko` |
| **Conditions** | "This time, someone much older than me": pin or rule out a few axes (`age>=60`, `generation!=gen_z`, `country!=kr`) and leave the rest to chance. |
| **Persona of the day** | `daily`: everyone who uses the same dictionary meets the same person today. A shared starting point for a team. |
| **Cards** | One persona as a Markdown table or an SVG image, to keep in a doc or pass around. The seed on it brings the same person back. |
| **85 dimensions** | Who someone is, how they live, and how they decide, talk, trust, pay and read a screen. English and Korean. |
| **Consistent people** | Rules filter combinations that contradict each other. Tests keep traits from being tied to country, culture, disability or generation, and attitudes from being limited by age. |
| **Reproducible** | Seed + dictionary version fully determine the person, in Python and in JavaScript alike. |
| **Quiet by design** | No network, no model calls, no files written, no dependencies. [SECURITY.md](SECURITY.md) |

<p align="center">
  <img src="docs/assets/card-en.svg" alt="A persona card: the attributes of the person drawn with seed 42" width="620">
</p>

<sub>`random-persona card --seed 42 --format svg` (this image is that command's output).</sub>

## "Now and then" is a setting

A persona in every session becomes wallpaper. By default one appears in about a third of new sessions; a resumed or
compacted session keeps what it had.

| `RANDOM_PERSONA_FREQUENCY` | What happens |
|---|---|
| `1/3` (default) | about one new session in three gets a persona |
| `always` | every new session |
| `0.1` · `10%` · `1/10` | any share you like |
| `daily` | every session, and the same persona all day (the date is the seed) |
| `never` · `manual` | only when you type `/persona` |

A value that is not understood switches the persona off for that session and says so on standard error.
Turn the whole thing off with `RANDOM_PERSONA=off`. Set either in your shell profile, or in Claude Code's
`settings.json`:

```json
{ "env": { "RANDOM_PERSONA_FREQUENCY": "1/5" } }
```

<details>
<summary>All settings</summary>

Environment variables, all optional.

| Variable | Default | Meaning |
|---|---|---|
| `RANDOM_PERSONA` | on | `off` disables the session-start persona completely |
| `RANDOM_PERSONA_FREQUENCY` | `1/3` | how often a new session gets a persona (table above) |
| `RANDOM_PERSONA_COUNT` | `1` | personas per appearance |
| `RANDOM_PERSONA_DETAIL` | `brief` | `brief` = 12-20 attributes picked for prompts, `full` = every attribute |
| `RANDOM_PERSONA_LOCALE` | `en` (`ko` on a Korean system) | language of cards and instructions |
| `RANDOM_PERSONA_CATALOG` | `full` | bundled dictionary name (`full`, `starter`) or a path to your own |
| `RANDOM_PERSONA_SEED` | from the session | fix the draw |

</details>

## Works with

One engine, several doors. Where "now and then" is not automatic, the tool does the coin toss: the agent calls
`draw_persona` with `chance: "1/3"` once per conversation and gets a persona about one time in three.

| Where | How | "Now and then" | Checked how |
|---|---|---|---|
| **Claude Code** | plugin (above) | automatic, session hook | real sessions: install, new session, `/persona`, MCP tool |
| **Claude Desktop** | MCP server: [`examples/clients/mcp.json`](examples/clients/mcp.json) | ask for it, or a line in project instructions | MCP protocol test over stdio |
| **Cursor** | MCP server + [`cursor-rule.mdc`](examples/clients/cursor-rule.mdc) | the rule calls the tool with `chance` | MCP protocol test; not run inside Cursor |
| **Codex CLI** | MCP server ([`codex-config.toml`](examples/clients/codex-config.toml)) + [`AGENTS.md`](examples/clients/AGENTS.md) | the rule calls the tool with `chance` | MCP protocol test; not run inside Codex |
| **Any MCP client** | `random-persona mcp` (stdio) | one sentence in your system prompt | MCP protocol test over stdio |
| **Shell, scripts, CI** | `random-persona lens --chance 1/3` | the command prints a persona, or nothing | tests |
| **Python** | `from random_persona import draw` | your code decides | tests (3.9, 3.11, 3.13) |
| **JavaScript** | `import { draw } from "random-persona"` | your code decides | tests (Node 18, 20, 22), same people as Python |

Details and copy-paste files: [examples/clients](examples/clients).

**With other skills and plugins.** `random-persona` adds context and one aside; it does not take over a workflow,
so it sits next to planning, review or brainstorming skills. A useful habit: when another skill is about to settle
a plan or a design, type `/persona` first and let one stranger look at it.

<details>
<summary>MCP server</summary>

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

With Claude Code (without the plugin): `claude mcp add random-persona -- uvx --from git+https://github.com/Moon-Tae-Kwon/random-persona random-persona mcp`.
The server speaks MCP over stdio, uses no network and calls no model.

| Tool | Arguments | Returns |
|---|---|---|
| `draw_persona` | `count`, `format` (`lens` · `roleplay` · `text` · `json`), `detail`, `locale`, `seed`, `where`, `daily`, `chance`, `catalog` | the persona in the chosen form, or "no persona this time" when `chance` says so |
| `list_dimensions` | `locale`, `catalog` | what the dictionary covers |

The prompt `persona_lens` is also exposed for clients that surface MCP prompts.

</details>

<details>
<summary>Command line</summary>

| Command | What it does |
|---|---|
| `random-persona lens [--chance P] [--where C] [--daily]` | draw a persona as a second point of view for an agent |
| `random-persona card [--format md\|svg]` | draw one persona as a card to keep or share |
| `random-persona sample [-n N] [--json]` | draw personas and print every attribute |
| `random-persona prompt` | draw one persona as a role-play system prompt (prompt on stdout, seed on stderr) |
| `random-persona options [dimension]` | list the dimensions, or the options of one (the values `--where` accepts) |
| `random-persona validate [--catalog DIR]` | check a dictionary; problems are reported as file, item, reason |
| `random-persona coverage` | count options per dimension and how often each is drawn |
| `random-persona mcp` | run the MCP server |

Common options: `--seed N` (same seed, same result), `--locale en|ko`, `--catalog full|starter|<dir>`,
`--where 'age>=60'` (repeatable), `--not country=kr,us`, `--daily`. With conditions the draw is repeated until a
persona fits: a rare combination takes a few seconds, and after 1,000 tries (about 20 seconds) the command gives up.
Exit codes: `0` ok · `1` validation failed or a drawn persona broke a dictionary constraint · `2` bad arguments or an invalid dictionary, nothing drawn.

<p align="center">
  <img src="docs/assets/demo-cli.svg" alt="Real output of random-persona lens, of a draw with conditions, and of the options command" width="860">
</p>

The full text an agent receives:

```console
$ random-persona lens --seed 42
# Random persona  (seed 42 · dictionary 0.3.0)

One fictional person was drawn at random and joins this session as a second point of view. Purpose: the data and the habits of thought behind this work lean one way; a stranger's view shows what they leave out.

## Persona  [p_cda098b2c09ea65f]
- Age: 62 years old
- Country / region: Colombia
- City of residence: Bogotá
- Education stage: Completed a master's degree
- Employment type: Not working for health reasons
- Hobby: Furniture refinishing
- Thinking style: Starts from people's feelings
- Value priority: Reliability
- Life goal: Become the expert colleagues come to for advice
- Everyday pain point: Feels unsafe walking home at night
- Settlement type while growing up: Residential outskirts of a big city
- Judgement habit: Grows suspicious when everyone praises something
- Communication style: Wraps most things in humour
- What they trust: Whoever answers questions quickly
- Typical conditions of use: With a small child on their lap

## How this persona takes part
1. Keep doing the work as yourself. The persona does not take over the conversation, and you do not imitate how they would speak.
2. In your first reply after this persona arrives, tell the user in one short line who has joined: age, place and two or three attributes that stand out.
3. When there is a plan, a design, a name, a text for an audience or a choice between options, let this person look at it: what would they not understand, be unable to afford or reach, distrust, or want that nobody asked for? Say it as a short aside that starts with "Persona view:" and add what you would change because of it.
4. Speak for the persona only when it adds something. Nothing to add, no aside; never repeat a point already made.
5. Each persona is one invented individual, not a spokesperson for a country, age group, job or any other group. Do not generalise from it, do not invent statistics, and do not attach a real person's name or career to it.
```

</details>

<details>
<summary>Python and JavaScript</summary>

```console
$ pip install git+https://github.com/Moon-Tae-Kwon/random-persona
```

```python
from random_persona import draw, load_catalog, render_lens, render_card_markdown

catalog = load_catalog()                              # bundled full dictionary; "starter" or a directory also work
cohort = draw(catalog, locale="en")                   # one person; cohort["seed"] brings them back
print(render_lens(cohort, catalog, "en"))             # the text to hand to an agent

older = draw(catalog, where=["age>=65", "digital_access!=full"])   # conditions; everything else stays random
print(render_card_markdown(older["personas"][0], catalog, "en"))

for persona in draw(catalog, count=5, seed=7)["personas"]:          # several, spread out across the dictionary
    print(persona["persona_id"], persona["labels"]["country"], persona["labels"]["usage_context"])
```

```js
import { loadCatalog, draw, renderLens } from "random-persona";

const catalog = loadCatalog();
const cohort = draw(catalog, { locale: "en", where: ["age>=65"] });
console.log(renderLens(cohort, catalog, "en"));
```

The JavaScript engine is a port of the Python one, including Python's random number generator: the same seed and
dictionary give the same personas in both languages. Shared golden vectors in `tests/vectors/` and a live
cross-check on random seeds hold the two together.

</details>

## The dictionary

| Group | Dimensions | Examples |
|---|---|---|
| Demographics & environment | 8 | age, country / region, city of residence, living environment, language |
| Education | 8 | education stage, school type, major, vocational training, learning style |
| Economy & occupation | 8 | employment type, career stage, industry, job family, income band |
| Lifestyle | 8 | housing type, main transport mode, daily routine pattern, family care, hobby |
| Technology & cognition | 8 | digital proficiency, primary device, AI familiarity, decision style, risk preference |
| Values & context | 8 | value priority, time constraint, accessibility need, life goal, everyday pain point |
| Upbringing & background | 7 | settlement type and household finances while growing up, parental education, migration generation |
| Cultural background & region | 5 | continent, world region, size of place, ethnocultural background, range of languages |
| Occupation classification | 3 | main lifetime occupation at three levels (ISCO-08) |
| Generation & digital | 3 | generation, when digital use began, digital access conditions |
| Mindset & judgement | 6 | judgement habit (anchoring, confirmation, sunk cost, status quo ...), response to uncertainty, time orientation, what moves them, under pressure, attitude to new things |
| Communication & collaboration | 5 | communication style, when views clash, collaboration style, how they take feedback, what they do when stuck |
| Trust, money & privacy | 4 | what they trust, attitude to personal data, attitude to money, current money worry |
| Situation of use & life stage | 4 | typical conditions of use, how they read text and screens, depth in their main field, recent change in life |

The last four groups (19 dimensions, 493 options) are new in 0.3.0. Every option has English and Korean labels.
The engine is more than a dice roll per dimension:

- **Combinations that contradict each other are not drawn.** A 9-year-old has no career stage; a retired person
  has not just started a first job; someone who needs help with basic device features does not run a password
  manager. The contract is a file, [`tests/vectors/consistency.json`](tests/vectors/consistency.json), read by both
  the Python and the JavaScript tests.
- **Traits are never tied to who someone is.** No rule may make a way of deciding, talking, trusting or paying more
  or less likely because of country, culture, language, migration, disability or generation. A test fails if one
  does, and another rejects trait labels that name a group of people.
- **Attitudes are not limited by age.** A 15-year-old can think about the next generation and a 70-year-old can be
  the first to try a new tool. The only age rules in the attitude dimensions are the ones a law, an account or a
  payment makes necessary, and a test keeps it that way.
- **Several people are spread out.** When you draw more than one, candidates that repeat a country, age band,
  occupation group or upbringing already drawn lose to ones that do not.
- **No real people.** No names, no real institutions, no biographies; a blocklist rejects label forms that point
  at a real person.

Bring your own dictionary with `--catalog <dir>`: copy `random_persona/starter_catalog` (8 dimensions, 51 options)
and edit. Format: [docs/DICTIONARY-SCHEMA.md](docs/DICTIONARY-SCHEMA.md).

## What this is not

- **Not a population sample.** A persona from "country X" says nothing about people in country X.
- **Not research.** Use it to find questions and blind spots, then go ask real people.
- **Not real people.** The role-play prompt tells the model not to hide that it is an AI playing a fictional person.
- **Not a debate club.** Earlier versions could stage a discussion among several personas. 0.3.0 removed it: the
  point is one unexpected person in *your* conversation.

## FAQ

<details>
<summary>I installed it and nothing happened.</summary>

By default a persona appears in about one new session in three. Type `/persona` to meet one now, or set
`RANDOM_PERSONA_FREQUENCY=always` while you try it out. If `/persona` itself fails, check that `python3 --version`
prints 3.9 or newer.

</details>

<details>
<summary>Does it send my conversation anywhere?</summary>

No. It has no network code at all, reads nothing from your session except the session id, and writes no files.
See [SECURITY.md](SECURITY.md).

</details>

<details>
<summary>Isn't a random persona just a stereotype generator?</summary>

It would be if traits followed identity. They do not: every attribute is drawn independently unless two attributes
flatly contradict each other, tests forbid rules that link a trait to country, culture, language, migration,
disability or generation, and attitudes carry no age limits beyond what a law or an account requires. The instructions that come with each persona also tell the agent that it is one invented
individual, not a spokesperson for any group.

</details>

<details>
<summary>The persona has nothing to do with my task.</summary>

Often that is the point; the people you would have picked are the ones you already had in mind. If you want to
steer a little, use a condition (`/persona age>=60`) and leave the rest to chance.

</details>

<details>
<summary>How much context does it use?</summary>

One brief persona with its instructions is about 2,000 characters, once per session, and only in the sessions
where one appears.

</details>

## Roadmap

- Lens instructions in more languages (the dictionary labels are English and Korean today)
- An opt-in memory of earlier draws, so that perspectives you have met often come up less
- Windows launcher for the plugin (today: macOS and Linux; the CLI and libraries run anywhere Python or Node does)
- More dimensions and options: the dictionary is the part that grows

## Contributing

Adding options or whole dimensions to the dictionary is the most useful contribution, and it is JSON editing, not
programming: [CONTRIBUTING.md](CONTRIBUTING.md). Found a label that demeans a group or points at a real person?
That is a bug; please open an issue.

```console
$ python3 -m pytest                    # Python tests (pytest is the only dev dependency)
$ node --test js/test/*.test.mjs       # JavaScript tests, including Python/JS parity
$ python3 scripts/gen_vectors.py       # regenerate shared golden vectors after an engine or dictionary change
$ python3 scripts/make_assets.py       # regenerate the README images from real output
```

## Licence

Code: [MIT](LICENSE). Dictionary data: [CC0-1.0](LICENSE-DATA.md), with identifiers and structure from public
standards credited in [DATA-SOURCES.md](DATA-SOURCES.md).
