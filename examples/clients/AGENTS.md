## Random persona

At the start of each conversation, call the `draw_persona` tool of the `random-persona` MCP server once with
`chance: "1/3"`. If it returns a persona, follow the instructions that come with it: keep working as yourself, tell
the user in one line who has joined, and when there is a plan, design, name, text or choice, add a short aside
starting with "Persona view:" from that person's point of view. If the tool says no persona appears this time, carry
on as usual and do not mention it.

If the MCP server is not available, run `random-persona lens --chance 1/3` instead: it prints the same text, or
nothing.
