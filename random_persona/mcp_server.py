"""MCP server over stdio (newline-delimited JSON-RPC 2.0), standard library only.

    random-persona mcp          # or: python3 -m random_persona mcp

Tools:  draw_persona · persona_panel · list_dimensions
Prompts: persona_lens · persona_panel
No network, no model calls: every tool only draws from the dictionary and builds text.
"""
from __future__ import annotations

import json
import sys

from . import __version__, draw
from .agent_prompt import render_agent_prompt
from .catalog import CatalogError, load_catalog
from .constraints import check_constraints
from .lens import DETAILS, render_lens
from .locale import LOCALES, default_locale
from .panel import panelists, render_panel
from .render import render_text
from .sampler import SamplingError, meaningful_relaxations

PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
FORMATS = ("lens", "roleplay", "text", "json")

_COMMON = {
    "seed": {"type": "integer", "description": "Same seed (and dictionary) gives the same personas. Omit for a new draw each call."},
    "locale": {"type": "string", "enum": list(LOCALES), "description": "Language of labels and instructions."},
    "detail": {"type": "string", "enum": list(DETAILS),
               "description": "brief = the 12-20 attributes picked for prompts (default); full = every attribute."},
    "catalog": {"type": "string", "description": 'Bundled dictionary name ("full", "starter") or a dictionary directory. Default: full.'},
}
TOOLS = [
    {
        "name": "draw_persona",
        "description": "Draw random fictional personas (age, place, work, upbringing, habits, values, constraints ...) "
                       "from a large attribute dictionary. Use it to check a plan, design, text or decision against people "
                       "you did not have in mind. format=lens (default) returns a perspective to consult; roleplay returns "
                       "a system prompt for acting as the persona; text and json return the raw persona. "
                       "Random combinations only: not a model of any real population, never a real person.",
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
            "count": {"type": "integer", "minimum": 1, "description": "How many personas (default 1)."},
            "format": {"type": "string", "enum": list(FORMATS), "description": "lens (default) | roleplay | text | json"},
            **_COMMON}},
    },
    {
        "name": "persona_panel",
        "description": "Draw several diverse fictional personas and return the brief for a panel discussion on a topic: "
                       "independent takes, cross-talk, then a synthesis that keeps disagreements and blind spots. "
                       "Run the discussion yourself from the returned brief, or give each panelist card to a sub-agent.",
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
            "topic": {"type": "string", "description": "What the panel discusses."},
            "count": {"type": "integer", "minimum": 2, "description": "Number of panelists (default 5)."},
            **_COMMON}},
    },
    {
        "name": "list_dimensions",
        "description": "List the dictionary's dimensions (attribute axes) with their group and number of options.",
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
            "locale": _COMMON["locale"], "catalog": _COMMON["catalog"]}},
    },
]
PROMPTS = [
    {"name": "persona_lens", "description": "Draw random personas and consult them as a lens for the rest of the conversation.",
     "arguments": [{"name": "count", "description": "How many personas (default 1)", "required": False}]},
    {"name": "persona_panel", "description": "Run a panel discussion among randomly drawn personas on a topic.",
     "arguments": [{"name": "topic", "description": "What the panel discusses", "required": True},
                   {"name": "count", "description": "Number of panelists (default 5)", "required": False}]},
]


class ToolError(Exception):
    """Bad arguments or a dictionary problem: reported to the model as a tool result with isError."""


def _draw(arguments: dict, default_count: int):
    count = arguments.get("count", default_count)
    if isinstance(count, str) and count.strip().isdigit():
        count = int(count)
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ToolError("count must be an integer >= 1")
    seed = arguments.get("seed")
    if seed is not None and (not isinstance(seed, int) or isinstance(seed, bool)):
        raise ToolError("seed must be an integer")
    locale = arguments.get("locale") or default_locale()
    if locale not in LOCALES:
        raise ToolError(f"locale must be one of {', '.join(LOCALES)}")
    detail = arguments.get("detail") or "brief"
    if detail not in DETAILS:
        raise ToolError(f"detail must be one of {', '.join(DETAILS)}")
    try:
        catalog = load_catalog(arguments.get("catalog") or None)
        cohort = draw(catalog, seed, count, locale)
    except CatalogError as exc:
        raise ToolError("dictionary is not valid: " + "; ".join(str(i) for i in exc.issues[:5])) from exc
    except (ValueError, SamplingError) as exc:
        raise ToolError(f"{type(exc).__name__}: {exc}") from exc
    violations = [e for p in cohort["personas"] for e in check_constraints(p, catalog)]
    if violations:
        raise ToolError("drawn personas violate the dictionary's constraints: " + "; ".join(violations[:5]))
    return catalog, cohort, locale, detail


def call_tool(name: str, arguments: dict) -> str:
    if name == "draw_persona":
        fmt = arguments.get("format") or "lens"
        if fmt not in FORMATS:
            raise ToolError(f"format must be one of {', '.join(FORMATS)}")
        catalog, cohort, locale, detail = _draw(arguments, 1)
        if fmt == "lens":
            return render_lens(cohort, catalog, locale, detail)
        if fmt == "roleplay":
            prompts = [render_agent_prompt(p, catalog, locale) for p in cohort["personas"]]
            return ("\n\n---\n\n".join(prompts)) + f"\n\n(seed {cohort['seed']} · dictionary {cohort['dictionary_version']})"
        if fmt == "text":
            return render_text(cohort, catalog, locale)
        cohort["relaxations"] = meaningful_relaxations(cohort)
        return json.dumps({k: cohort[k] for k in ("seed", "dictionary_version", "personas", "relaxations", "disclaimer")},
                          ensure_ascii=False, indent=1)
    if name == "persona_panel":
        catalog, cohort, locale, detail = _draw(arguments, 5)
        if len(cohort["personas"]) < 2:
            raise ToolError("a panel needs at least 2 personas")
        return render_panel(cohort, catalog, str(arguments.get("topic") or ""), locale, detail)
    if name == "list_dimensions":
        locale = arguments.get("locale") or default_locale()
        if locale not in LOCALES:
            raise ToolError(f"locale must be one of {', '.join(LOCALES)}")
        try:
            catalog = load_catalog(arguments.get("catalog") or None)
        except CatalogError as exc:
            raise ToolError("dictionary is not valid: " + "; ".join(str(i) for i in exc.issues[:5])) from exc
        groups = {g["group_id"]: (g["labels_by_locale"].get(locale) or g["labels_by_locale"]["en"]) for g in catalog.groups}
        dims = catalog.active_dimensions()
        lines = [f"dictionary {catalog.dictionary_version}: {len(dims)} dimensions, "
                 f"{sum(len(catalog.selectable_options(d['dimension_id'])) for d in dims)} drawable options"]
        for dim in dims:
            label = dim["labels_by_locale"].get(locale) or dim["labels_by_locale"]["en"]
            lines.append(f"- {dim['dimension_id']} ({groups.get(dim['group_id'], dim['group_id'])}): {label} - "
                         f"{len(catalog.selectable_options(dim['dimension_id'])) or 'range'}")
        return "\n".join(lines)
    raise ToolError(f"unknown tool {name!r}")


def get_prompt(name: str, arguments: dict) -> dict:
    if name == "persona_lens":
        text = call_tool("draw_persona", {"count": arguments.get("count", 1), "format": "lens"})
    elif name == "persona_panel":
        text = call_tool("persona_panel", {"topic": arguments.get("topic", ""), "count": arguments.get("count", 5)})
    else:
        raise ToolError(f"unknown prompt {name!r}")
    return {"messages": [{"role": "user", "content": {"type": "text", "text": text}}]}


def handle(message: dict) -> dict | None:
    """One JSON-RPC message in, one response out (None for notifications)."""
    method, msg_id, params = message.get("method"), message.get("id"), message.get("params") or {}
    if msg_id is None:
        return None   # notification (notifications/initialized, notifications/cancelled, ...)

    def ok(result: dict) -> dict:
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    def fail(code: int, text: str) -> dict:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": text}}

    if not isinstance(params, dict):
        return fail(-32602, "params must be an object")
    if method == "initialize":
        asked = params.get("protocolVersion")
        return ok({"protocolVersion": asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
                   "capabilities": {"tools": {}, "prompts": {}},
                   "serverInfo": {"name": "random-persona", "version": __version__},
                   "instructions": "Draw random fictional personas to widen the perspectives considered. "
                                   "Personas are random combinations, not real people or population statistics."})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS})
    if method == "prompts/list":
        return ok({"prompts": PROMPTS})
    if method in ("tools/call", "prompts/get"):
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return fail(-32602, "arguments must be an object")
        try:
            if method == "prompts/get":
                return ok(get_prompt(str(params.get("name")), arguments))
            return ok({"content": [{"type": "text", "text": call_tool(str(params.get("name")), arguments)}], "isError": False})
        except ToolError as exc:
            if method == "prompts/get":
                return fail(-32602, str(exc))
            return ok({"content": [{"type": "text", "text": str(exc)}], "isError": True})
    return fail(-32601, f"method not found: {method}")


def serve(stdin=None, stdout=None) -> int:
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            if not isinstance(message, dict):
                response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
            else:
                try:
                    response = handle(message)
                except Exception as exc:   # noqa: BLE001 - keep serving; report as an internal error
                    response = {"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32603, "message": f"{type(exc).__name__}: {exc}"}}
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()
    return 0
