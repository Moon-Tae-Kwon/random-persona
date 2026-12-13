"""MCP server over stdio (newline-delimited JSON-RPC 2.0), standard library only.

    random-persona mcp          # or: python3 -m random_persona mcp

Tools:  draw_persona · list_dimensions
Prompts: persona_lens
No network, no model calls: every tool only draws from the dictionary and builds text.
"""
from __future__ import annotations

import json
import re
import sys

from . import __version__, daily_seed, draw
from .agent_prompt import render_agent_prompt
from .catalog import BUNDLED_CATALOGS, CatalogError, load_catalog
from .constraints import check_constraints
from .frequency import appears, parse_frequency
from .lens import DETAILS, render_lens
from .locale import LOCALES, default_locale
from .render import render_text
from .sampler import SamplingError, meaningful_relaxations

PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
FORMATS = ("lens", "roleplay", "text", "json")
# One call answers while every other request waits, and a draw costs about 10 ms per persona on a laptop-class CPU
# (measured: 1,000 personas = 25 s). 200 keeps a call to a few seconds; a model-chosen count must not stall the server.
MAX_COUNT = 200

_COMMON = {
    "seed": {"type": "integer", "description": "Same seed (and dictionary) gives the same personas. Omit for a new draw each call."},
    "locale": {"type": "string", "enum": list(LOCALES), "description": "Language of labels and instructions."},
    "detail": {"type": "string", "enum": list(DETAILS),
               "description": "brief = the 12-20 attributes picked for prompts (default); full = every attribute."},
    "catalog": {"type": "string", "enum": sorted(BUNDLED_CATALOGS),
                "description": "Bundled dictionary name. Default: the server's RANDOM_PERSONA_CATALOG setting, else full."},
}
TOOLS = [
    {
        "name": "draw_persona",
        "description": "Draw random fictional personas (age, place, work, upbringing, habits, values, constraints ...) "
                       "from a large attribute dictionary. Use it to bring a stranger's point of view into the conversation: "
                       "someone the user and you did not have in mind. format=lens (default) returns the persona with "
                       "instructions for letting it take part; roleplay returns a system prompt for acting as the persona; "
                       "text and json return the raw persona. With chance (for example \"1/3\") the tool draws only some of "
                       "the time and otherwise answers that no persona appears this time - call it once at the start of a "
                       "conversation to get an occasional persona. "
                       "Random combinations only: not a model of any real population, never a real person.",
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
            "count": {"type": "integer", "minimum": 1, "maximum": MAX_COUNT, "description": "How many personas (default 1)."},
            "format": {"type": "string", "enum": list(FORMATS), "description": "lens (default) | roleplay | text | json"},
            "where": {"type": "array", "items": {"type": "string"},
                      "description": "Conditions the persona must fit, e.g. [\"age>=60\", \"generation!=gen_z\"]. "
                                     "Everything else stays random. Only with count 1. The draw is repeated until a "
                                     "persona fits (rare combinations take a few seconds; after 1,000 tries, about 20 "
                                     "seconds, the tool gives up and says so)."},
            "daily": {"type": "boolean", "description": "true = the persona of the day (today's date is the seed)."},
            "chance": {"type": "string", "description": "Draw only some of the time: always | never | 0.25 | 25% | 1/4. "
                                                        "Omit to always draw."},
            **_COMMON}},
    },
    {
        "name": "list_dimensions",
        "description": "List the dictionary's dimensions (attribute axes) with their group and number of options.",
        "inputSchema": {"type": "object", "additionalProperties": False, "properties": {
            "locale": _COMMON["locale"], "catalog": _COMMON["catalog"]}},
    },
]
NO_PERSONA = "No persona appears this time. Carry on as usual and do not mention this."
PROMPTS = [
    {"name": "persona_lens", "description": "Draw a random persona that takes part in the rest of the conversation as a second point of view.",
     "arguments": [{"name": "count", "description": "How many personas (default 1)", "required": False}]},
]


class ToolError(Exception):
    """Bad arguments or a dictionary problem: reported to the model as a tool result with isError."""


def _catalog_name(arguments: dict):
    """Only bundled dictionaries can be named in a call. A directory of the user's own is chosen by the user, through
    the RANDOM_PERSONA_CATALOG setting of the server process, never by whoever writes the tool arguments."""
    name = arguments.get("catalog") or None
    if name is not None and not (isinstance(name, str) and name in BUNDLED_CATALOGS):
        raise ToolError(f"catalog must be one of {', '.join(sorted(BUNDLED_CATALOGS))} "
                        "(to use your own dictionary, start the server with RANDOM_PERSONA_CATALOG=<directory>)")
    return name


def _draw(arguments: dict, default_count: int):
    count = arguments.get("count", default_count)
    if isinstance(count, str) and re.fullmatch(r"[0-9]{1,9}", count):
        count = int(count)
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ToolError("count must be an integer >= 1")
    if count > MAX_COUNT:
        raise ToolError(f"count must be at most {MAX_COUNT} per call (the command line and the library have no limit)")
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
        catalog = load_catalog(_catalog_name(arguments))
        where = arguments.get("where") or []
        if not isinstance(where, list) or not all(isinstance(w, str) for w in where):
            raise ToolError("where must be a list of strings such as [\"age>=60\"]")
        daily = arguments.get("daily", False)
        if not isinstance(daily, bool):
            raise ToolError("daily must be true or false")
        if daily:
            if seed is not None:
                raise ToolError("daily and seed cannot be combined")
            seed = daily_seed()
        cohort = draw(catalog, seed, count, locale, where)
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
        if arguments.get("chance") is not None:
            try:
                probability = parse_frequency(arguments["chance"])
            except ValueError as exc:
                raise ToolError(str(exc)) from exc
            if not appears(probability):
                return NO_PERSONA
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
    if name == "list_dimensions":
        locale = arguments.get("locale") or default_locale()
        if locale not in LOCALES:
            raise ToolError(f"locale must be one of {', '.join(LOCALES)}")
        try:
            catalog = load_catalog(_catalog_name(arguments))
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
                   "instructions": "Draw a random fictional persona to bring a point of view into the conversation that the user and "
                                   "the model did not have in mind. "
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


def _no_constants(name: str):
    raise ValueError(f"{name} is not valid JSON")


def serve(stdin=None, stdout=None) -> int:
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    if hasattr(stdin, "reconfigure"):          # a line that is not valid UTF-8 must be a parse error, not the end of the server
        stdin.reconfigure(encoding="utf-8", errors="replace")
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line, parse_constant=_no_constants)      # NaN / Infinity are not JSON
        except (ValueError, RecursionError):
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
            stdout.write(json.dumps(response) + "\n")     # ASCII-only JSON: safe whatever encoding stdout has
            stdout.flush()
    return 0
