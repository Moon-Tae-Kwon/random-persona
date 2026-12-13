# Using random-persona from other agents

The engine is the same everywhere; only the way it gets into the conversation differs. Two building blocks:

- **MCP server** (`random-persona mcp`, stdio): the tool `draw_persona` returns a persona together with short
  instructions for letting it take part. With `chance` it answers only some of the time.
- **Command line** (`random-persona lens --chance 1/3`): prints the same text, or nothing.

"Now and then" needs a real coin toss, and language models are poor at tossing coins. So the toss happens in the
tool: the agent calls `draw_persona` with `chance: "1/3"` once at the start of every conversation and gets a persona
about one time in three.

| Client | MCP server | "Now and then" at the start of a conversation |
|---|---|---|
| Claude Code | bundled with the plugin | automatic (session hook, `RANDOM_PERSONA_FREQUENCY`) |
| Claude Desktop | [`mcp.json`](mcp.json) in `claude_desktop_config.json` | ask for it ("draw a persona"), or put the sentence below in a project's instructions |
| Cursor | [`mcp.json`](mcp.json) as `.cursor/mcp.json` | [`cursor-rule.mdc`](cursor-rule.mdc) as `.cursor/rules/random-persona.mdc` |
| Codex CLI | [`codex-config.toml`](codex-config.toml) in `~/.codex/config.toml` | [`AGENTS.md`](AGENTS.md) (append to your `AGENTS.md`) |
| Any other MCP client | [`mcp.json`](mcp.json) | add the sentence below to the system prompt or rules file |
| No MCP at all | - | run `random-persona lens --chance 1/3` and paste what it prints, if anything |

The sentence:

> At the start of each conversation, call the `draw_persona` tool of the `random-persona` server once with
> `chance: "1/3"`. If it returns a persona, follow the instructions that come with it. If it says no persona
> appears this time, carry on as usual and do not mention it.

The MCP server and the command line read `RANDOM_PERSONA_LOCALE` and `RANDOM_PERSONA_CATALOG`; put them in the
`env` block of the server entry. Everything else is an argument of the tool (`detail`, `where`, `daily`, `chance`).

These files were checked against the MCP server by `tests/test_clients.py` (the configuration starts a server that
answers, and the rule texts name a tool and arguments that exist). The clients themselves change quickly: if a file
location above has moved, the client's own documentation wins.
