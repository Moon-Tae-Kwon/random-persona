# Changelog

## 0.3.0

One idea, stated plainly: **now and then, one randomly drawn person joins your session and looks at your work from
where they stand**, as a counterweight to the lean of your own data and habits of thought.

### Removed: the panel discussion (a change of direction)

- `/persona-panel`, the `persona-panelist` agent, the `persona_panel` MCP tool and prompt, the `panel` command and
  `render_panel` / `panelists` in both libraries are gone. Personas debating each other was never the purpose; a
  single stranger's view in your own conversation is. Drawing several personas (`count`) remains.

### Changed

- **A persona appears sometimes, not every time.** New setting `RANDOM_PERSONA_FREQUENCY`: `1/3` (the new default),
  `always`, `never` / `manual`, any share (`0.1`, `10%`, `1/10`), or `daily`. Whether a session gets a persona is
  derived from its session id, so resuming or compacting keeps the answer.
- **The persona takes part.** It is introduced in one line in the first reply and then speaks only when it adds
  something, as an aside starting with "Persona view:" (was: "Persona check:").
- The session hook no longer writes anything. It used to keep a seed file per session in the temporary directory;
  the seed now follows from the session id. Leftover files in `<tmp>/random-persona/` can be deleted.
- MCP `draw_persona`: `catalog` accepts bundled dictionary names only (use `RANDOM_PERSONA_CATALOG` for your own),
  and `count` is limited to 200 per call.

### Added

- **Dictionary 0.3.0: 85 dimensions, 5,762 options** (was 66 and 5,269). Four new groups, 19 dimensions, 493 options:
  mindset & judgement (judgement habits including common biases, response to uncertainty, time orientation,
  motivation, pressure, attitude to new things), communication & collaboration, trust, money & privacy, situation of
  use & life stage.
- **Combination consistency as a contract**: `tests/vectors/consistency.json` lists pairs that never appear
  together (75 groups of them), requirements and age limits; the Python and JavaScript tests both enforce it,
  statically against the rules and on drawn personas. Rules now also tie income to spending room and employment,
  digital proficiency to AI use and connectivity, household to care and children, and career stage to depth of
  expertise. Someone living in a village, on a farm or in a remote area no longer has a city of residence.
- **Attitudes are not limited by age**: the attitude dimensions carry age rules only where a law, an account or a
  payment requires one, and a test keeps it that way. The old rule that put "uses only calls and texts" at 40 and
  over is gone.
- **No trait depends on who someone is**: a test fails if any rule links a trait to country, culture, language,
  migration, disability or generation, or if a trait label names a group of people.
- **Conditions**: `--where 'age>=60'`, `--not country=kr,us`, MCP `where`, `/persona age>=60`. Whole personas are
  still drawn; the seed that fits is reported and reproduces the persona on its own. `random-persona options` lists
  the values a condition can name.
- **Persona of the day**: `--daily`, MCP `daily`, `/persona today`, `RANDOM_PERSONA_FREQUENCY=daily`.
- **Cards**: `random-persona card` prints one persona as Markdown or a self-contained SVG image.
- **Other agents**: `chance` on `draw_persona` and `lens --chance` do the coin toss, so any MCP client or shell can
  have an occasional persona. Ready-made files for Cursor, Codex CLI and generic MCP clients in `examples/clients`.
- `SECURITY.md`, and README images generated from real output (`scripts/make_assets.py`).

### Fixed (security)

- The plugin launcher started Python with the session's working directory on the import path, so a `secrets.py`,
  `json.py` or `random_persona/` in an opened project would have been executed by the session hook and the MCP
  server. Python now runs in isolated mode (`-I`).
- The launcher finds its own package however it is started (symbolic link, bare name on PATH, `sh random-persona`)
  and runs nothing if the package is not next to it.
- Dictionary strings that reach a prompt (labels, tags, the dictionary version, range display formats) are rejected
  when they contain line breaks or control characters: they could carry instructions into a prompt from a custom
  dictionary.
- The MCP server no longer stops on deeply nested JSON, on input that is not valid UTF-8 or on `NaN` ids; each is
  answered as a parse error and the next request is served.
- The hook and the MCP server print ASCII-only JSON, so a non-UTF-8 terminal no longer produces truncated output.

Same seed, different people: the dictionary version is part of the seed, so seeds from 0.2.x give other personas.

## 0.2.1

- Engine: rule evaluation no longer re-reads the dictionary's declarations on every call, and the education-stage
  guard is looked up only for ages where it can apply. Same results, less CPU (about 5% on a rule-heavy workload).
- Panel: panelists answer in the language of the topic.

## 0.2.0 - first public release

- Engine: random persona sampler with applicability rules, cohort diversity, history-aware exploration and a
  real-person blocklist. Python 3.9+, standard library only.
- Dictionary 0.2.0: 66 dimensions, 5,269 options, English and Korean labels. A small `starter` dictionary to copy.
- Surfaces: `lens` (a perspective for an agent to consult), `panel` (multi-persona discussion brief), `prompt`
  (role-play system prompt), `sample`, `validate`, `coverage`.
- Claude Code plugin: SessionStart persona injection, `/persona`, `/persona-panel`, `persona-panelist` agent, skill.
- MCP server over stdio: `draw_persona`, `persona_panel`, `list_dimensions`.
- JavaScript port (Node 18+, no dependencies) producing the same personas as Python for the same seed.
