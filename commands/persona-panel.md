---
description: Run a panel discussion among randomly drawn personas on a topic (e.g. /persona-panel should onboarding ask for a phone number?)
argument-hint: "[count] <topic>"
---

Run a persona panel.

Arguments given: `$ARGUMENTS`

If the arguments start with a bare number, that is the number of panelists (default 5) and the rest is the topic. With no topic, use what this conversation is currently deciding or designing, and say in one line what you took the topic to be.

1. Call the `persona_panel` tool of the `random-persona` MCP server with the `topic` and `count` (and `locale: "ko"` if the user writes in Korean). If the tool is not available, run `random-persona panel --count <n> [--locale ko]` in the shell and treat the topic as given above (do not pass raw argument text to the shell).
2. Round 1, independent takes: start one `persona-panelist` sub-agent per panelist, all in parallel. Give each one only its own panelist card (label, attributes), the "Rules for every panelist" from the brief, the topic, and any facts about the topic a newcomer needs. Do not show a panelist the other cards or your own opinion. If sub-agents are not available, write the takes yourself, one panelist at a time, strictly from that card.
3. Round 2, cross-talk: write this round yourself from the Round 1 takes, following the brief. Keep each panelist consistent with what they said.
4. Synthesis, as yourself: agreement, live disagreements (do not average them away), blind spots in the original framing, and concrete changes ranked by value, each traced to the panelist(s) behind it.
5. Report: the panel line-up (label + 3-4 defining attributes each, with the seed), the takes, then the synthesis. Personas are invented individuals, not representatives of any group, and nothing here is survey data. Say so once, briefly.
