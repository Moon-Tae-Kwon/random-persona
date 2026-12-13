# Transcripts

Unedited output of real Claude Code sessions (Claude Code 2.1.329, model Claude Fable 5.2, 13 December 2026), each
started in an empty directory with the question in `question.txt` (English) or `question-ko.txt` (Korean):

- `without-persona.md`, `without-persona-ko.md`: `RANDOM_PERSONA=off claude -p "<question>"`
- `with-persona-seed-13.md`, `with-persona-seed-13-ko.md`:
  `RANDOM_PERSONA_FREQUENCY=always RANDOM_PERSONA_SEED=13 claude -p "<question>"` with the plugin installed
  (dictionary 0.3.0; the Korean run also had `RANDOM_PERSONA_LOCALE=ko`)

How the example was chosen: the question was asked with four personas (seeds 42, 13, 9 and 8), once each. Seed 13
is quoted because its persona changed the plan the most; the others added smaller points (a one-column form for
one-handed use, plain-language rules, saving progress when the signal drops). Model answers vary from run to run;
these are single runs, kept as they came. The READMEs quote them and `scripts/make_assets.py` renders the demo
image from them.
