import io
import json

from conftest import run_cli

import random_persona as rp
from random_persona import mcp_server


def rpc(method, params=None, msg_id=1):
    message = {"jsonrpc": "2.0", "id": msg_id, "method": method}
    if params is not None:
        message["params"] = params
    return mcp_server.handle(message)


def tool(name, arguments=None):
    result = rpc("tools/call", {"name": name, "arguments": arguments or {}})["result"]
    return result["content"][0]["text"], result["isError"]


def test_initialize_negotiates_a_known_protocol_version():
    result = rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})["result"]
    assert result["protocolVersion"] == "2025-03-26"
    assert result["serverInfo"] == {"name": "random-persona", "version": rp.__version__}
    assert set(result["capabilities"]) == {"tools", "prompts"}
    assert rpc("initialize", {"protocolVersion": "1999-01-01"})["result"]["protocolVersion"] == mcp_server.PROTOCOL_VERSIONS[0]


def test_notifications_get_no_response_and_unknown_methods_get_an_error():
    assert mcp_server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert rpc("resources/list")["error"]["code"] == -32601
    assert rpc("ping")["result"] == {}


def test_tools_are_listed_with_schemas():
    tools = {t["name"]: t for t in rpc("tools/list")["result"]["tools"]}
    assert set(tools) == {"draw_persona", "list_dimensions"}
    for spec in tools.values():
        assert spec["description"] and spec["inputSchema"]["type"] == "object"
    assert tools["draw_persona"]["inputSchema"]["properties"]["count"]["maximum"] == mcp_server.MAX_COUNT


def test_draw_persona_formats():
    catalog = rp.load_catalog()
    lens, error = tool("draw_persona", {"seed": 11, "count": 2, "locale": "en"})
    assert not error and lens == rp.render_lens(rp.draw(catalog, 11, 2, "en"), catalog, "en")
    text, _ = tool("draw_persona", {"seed": 11, "format": "text", "locale": "ko"})
    assert text == rp.render_text(rp.draw(catalog, 11, 1, "ko"), catalog, "ko")
    roleplay, _ = tool("draw_persona", {"seed": 11, "format": "roleplay", "locale": "en"})
    assert roleplay.startswith("From now on, you converse as") and roleplay.endswith("(seed 11 · dictionary 0.3.0)")
    data = json.loads(tool("draw_persona", {"seed": 11, "format": "json", "catalog": "starter"})[0])
    assert data["seed"] == 11 and data["dictionary_version"] == "0.1.0" and len(data["personas"]) == 1
    a, b = tool("draw_persona")[0], tool("draw_persona")[0]
    assert a != b


def test_draw_persona_chance():
    always, error = tool("draw_persona", {"seed": 11, "chance": "always", "locale": "en"})
    assert not error and always == tool("draw_persona", {"seed": 11, "locale": "en"})[0]
    never, error = tool("draw_persona", {"chance": "never"})
    assert not error and never == mcp_server.NO_PERSONA
    results = [tool("draw_persona", {"chance": "1/2", "catalog": "starter"})[0] for _ in range(60)]
    assert 8 <= results.count(mcp_server.NO_PERSONA) <= 52
    assert tool("draw_persona", {"chance": "now and then"})[1]


def test_list_dimensions():
    listing, error = tool("list_dimensions", {"locale": "en"})
    assert not error and listing.startswith("dictionary 0.3.0: 85 dimensions, ") and listing.count("\n- ") == 85


def test_bad_arguments_come_back_as_tool_errors_not_crashes():
    for name, arguments in [("draw_persona", {"count": 0}), ("draw_persona", {"count": "many"}), ("draw_persona", {"seed": "x"}),
                            ("draw_persona", {"format": "pdf"}), ("draw_persona", {"locale": "fr"}), ("draw_persona", {"catalog": "/no/such/dir"}),
                            ("persona_panel", {"count": 3}), ("no_such_tool", {})]:
        text, error = tool(name, arguments)
        assert error and text, (name, arguments)
    assert rpc("tools/call", {"name": "draw_persona", "arguments": [1]})["error"]["code"] == -32602


def test_prompts():
    names = {p["name"] for p in rpc("prompts/list")["result"]["prompts"]}
    assert names == {"persona_lens"}
    message = rpc("prompts/get", {"name": "persona_lens", "arguments": {"count": "2"}})["result"]["messages"][0]
    assert message["role"] == "user" and message["content"]["text"].count("## Persona ") == 2
    assert "error" in rpc("prompts/get", {"name": "persona_panel"})
    assert "error" in rpc("prompts/get", {"name": "nope"})


def test_stdio_session_end_to_end(tmp_path):
    lines = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "draw_persona", "arguments": {"seed": 1}}},
    ]
    stdin = "\n".join(json.dumps(m) for m in lines) + "\nthis is not json\n\n"
    proc = run_cli("mcp", cwd=tmp_path, stdin=stdin)
    assert proc.returncode == 0 and proc.stderr == ""
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    assert [r.get("id") for r in replies] == [1, 2, 3, None]
    assert replies[2]["result"]["isError"] is False and replies[3]["error"]["code"] == -32700


def test_serve_survives_an_internal_error(monkeypatch):
    monkeypatch.setattr(mcp_server, "call_tool", lambda *a: 1 / 0)
    out = io.StringIO()
    mcp_server.serve(io.StringIO('{"jsonrpc":"2.0","id":9,"method":"tools/call","params":{"name":"draw_persona"}}\n{"jsonrpc":"2.0","id":10,"method":"ping"}\n'), out)
    first, second = [json.loads(line) for line in out.getvalue().splitlines()]
    assert first["error"]["code"] == -32603 and second["result"] == {}
