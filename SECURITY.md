# Security

## Reporting a problem

Please report security problems privately through GitHub's
[private vulnerability reporting](https://github.com/Moon-Tae-Kwon/random-persona/security/advisories/new)
for this repository. If that is not available to you, open an issue that says only that you have a security report,
without the details, and a maintainer will arrange a private channel. Expect a first answer within a week.

Supported: the latest release.

## What this software does on your machine

`random-persona` draws from a dictionary of JSON files and builds text. That is all of it.

| | |
|---|---|
| **Network** | None. No module that can open a connection is imported. Tests fail if one is: `tests/test_hygiene.py` for the Python package, `js/test/library.test.mjs` for the JavaScript one. |
| **Model calls** | None. It produces text; your agent decides what to do with it. |
| **Files read** | The bundled dictionary, or the dictionary directory you name with `--catalog` / `RANDOM_PERSONA_CATALOG`. |
| **Files written** | None. The session hook keeps no state: whether a persona appears, and which one, is computed from the session id. `random-persona card --format svg` writes to standard output. |
| **Processes started** | None. |
| **Dependencies** | None at run time, in Python and in JavaScript. |
| **Telemetry** | None. |

The Claude Code plugin adds:

- one `SessionStart` hook that runs `bin/random-persona hook session-start`. It reads the hook's JSON from standard
  input (only the session id is used), prints the persona text for the session context, and never fails a session
  (errors go to standard error, exit code 0);
- one stdio MCP server with two tools (`draw_persona`, `list_dimensions`) and one prompt;
- one slash command (`/persona`) and one skill, which are instructions for the agent and request no tool permissions.

Design decisions that matter for safety:

- **The launcher runs Python in isolated mode** (`python -I`). The directory a session is opened in is not on the
  import path, so a file such as `secrets.py` or `json.py` in your project can never be imported in place of the
  standard library.
- **The MCP `catalog` argument accepts bundled dictionary names only.** A dictionary of your own is chosen by you,
  through `RANDOM_PERSONA_CATALOG` in the server's environment, not by whoever writes the tool arguments.
- **A model-chosen argument cannot stall the server for long.** `count` is limited to 200 per MCP call. `where`
  conditions are matched against an index, repeated values and conditions are ignored, a condition outside a
  dimension's range is refused before any draw, and a search for a rare combination stops after 1,000 draws (about
  20 seconds at worst). The server handles one call at a time, so other calls wait that long.
- **The server keeps running on bad input.** Deeply nested JSON, input that is not valid UTF-8 and `NaN` ids are
  answered as parse errors.
- **Dictionary strings that reach a prompt are single lines.** A dictionary whose labels, tags, version or range
  formats contain line breaks or control characters is rejected, so a custom dictionary cannot bring its own
  instructions into a prompt that way.
- **The launcher runs only its own package.** It resolves its real location (also through a symbolic link or when
  started by bare name) and does nothing if `random_persona/` is not next to it.
- **The hook and the MCP server print ASCII-only JSON**, valid whatever the terminal encoding is.

## A dictionary of your own is trusted input

A custom dictionary is configuration you chose, like a script you decided to run. Its labels end up in your
agent's context, and its `blocklist.json` patterns are regular expressions evaluated on your machine (a
pathological pattern can be slow). Use dictionaries from sources you trust, and run
`random-persona validate --catalog <dir>` on them first.

## Personas are not people

Personas are random combinations of attributes. The dictionary has no names, no real institutions and no
biographies; a blocklist rejects label forms that point at a real person; tests check that no trait is tied to
country, culture, language, migration, disability or generation. If you find a label that demeans a group or points
at a real person, please open an issue: that is a bug.
