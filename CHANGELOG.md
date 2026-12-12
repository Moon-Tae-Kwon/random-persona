# Changelog

## 0.2.0 - first public release

- Engine: random persona sampler with applicability rules, cohort diversity, history-aware exploration and a
  real-person blocklist. Python 3.9+, standard library only.
- Dictionary 0.2.0: 66 dimensions, 5,269 options, English and Korean labels. A small `starter` dictionary to copy.
- Surfaces: `lens` (a perspective for an agent to consult), `panel` (multi-persona discussion brief), `prompt`
  (role-play system prompt), `sample`, `validate`, `coverage`.
- Claude Code plugin: SessionStart persona injection, `/persona`, `/persona-panel`, `persona-panelist` agent, skill.
- MCP server over stdio: `draw_persona`, `persona_panel`, `list_dimensions`.
- JavaScript port (Node 18+, no dependencies) producing the same personas as Python for the same seed.
