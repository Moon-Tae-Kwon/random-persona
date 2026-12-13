"""The example configurations for other agents start a server that answers, and their rule texts name real things."""
import json
import re
import sys

from conftest import REPO, run_cli

from random_persona import mcp_server
from random_persona.frequency import parse_frequency

CLIENTS = REPO / "examples" / "clients"


def test_the_mcp_configuration_names_the_real_command():
    config = json.loads((CLIENTS / "mcp.json").read_text(encoding="utf-8"))
    server = config["mcpServers"]["random-persona"]
    assert server["command"] == "uvx" and server["args"][-2:] == ["random-persona", "mcp"]
    assert server["args"][:2] == ["--from", "git+https://github.com/Moon-Tae-Kwon/random-persona"]
    toml = (CLIENTS / "codex-config.toml").read_text(encoding="utf-8")
    assert "[mcp_servers.random-persona]" in toml and json.dumps(server["args"]) in toml
    if sys.version_info >= (3, 11):
        import tomllib
        assert tomllib.loads(toml)["mcp_servers"]["random-persona"] == server


def test_a_client_session_as_the_rule_files_describe_it(tmp_path):
    """initialize -> tools/list -> draw_persona with chance, the way an MCP client following the rule would."""
    rule_texts = [(CLIENTS / name).read_text(encoding="utf-8") for name in ("AGENTS.md", "cursor-rule.mdc", "README.md")]
    tools = {t["name"]: t for t in mcp_server.TOOLS}
    for text in rule_texts:
        assert "`draw_persona`" in text and "draw_persona" in tools
        chance = re.search(r'`chance: "([^"]+)"`', text).group(1)
        assert 0 < parse_frequency(chance) < 1 and "chance" in tools["draw_persona"]["inputSchema"]["properties"]
        assert "Persona view:" in text or "instructions that come with it" in text
    lines = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                                     "clientInfo": {"name": "example-client", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ] + [{"jsonrpc": "2.0", "id": 10 + i, "method": "tools/call",
          "params": {"name": "draw_persona", "arguments": {"chance": "1/3", "catalog": "starter"}}} for i in range(60)]
    proc = run_cli("mcp", cwd=tmp_path, stdin="\n".join(json.dumps(m) for m in lines) + "\n")
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    assert proc.returncode == 0 and len(replies) == 62
    texts = [r["result"]["content"][0]["text"] for r in replies[2:]]
    assert not any(r["result"]["isError"] for r in replies[2:])
    quiet = texts.count(mcp_server.NO_PERSONA)
    assert 22 <= quiet <= 55                       # about two thirds of the conversations get no persona
    assert all("Persona view:" in t for t in texts if t != mcp_server.NO_PERSONA)
