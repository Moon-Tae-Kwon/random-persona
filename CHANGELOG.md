# Changelog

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
