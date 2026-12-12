"""Command line: random-persona <sample|lens|prompt|panel|validate|coverage|hook|mcp>   (or: python3 -m random_persona ...)"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__, draw
from .agent_prompt import render_agent_prompt
from .catalog import CatalogError, load_catalog, validate_dir
from .constraints import check_constraints
from .coverage import measure, render_coverage
from .lens import DETAILS, render_lens
from .locale import LOCALES, default_locale
from .panel import render_panel
from .render import render_text
from .sampler import SamplingError, meaningful_relaxations

CATALOG_HELP = 'dictionary: a directory, or a bundled name - "full" (default) or "starter"; env RANDOM_PERSONA_CATALOG'


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="random-persona",
        description="Draw random fictional personas from an attribute dictionary. Random combinations only - "
                    "not a model of any real population, never a real person.")
    parser.add_argument("--version", action="version", version=f"random-persona {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample", help="draw personas and print them")
    s.add_argument("--json", action="store_true", help="print JSON instead of text")
    le = sub.add_parser("lens", help="draw personas as a 'lens' for an AI agent: a perspective to consult, not a role to play")
    p = sub.add_parser("prompt", help="draw one persona as a role-play system prompt for an AI agent")
    pa = sub.add_parser("panel", help="draw several personas and print the brief for a panel discussion on a topic")
    pa.add_argument("topic", nargs="*", help="what the panel discusses (free text)")
    for drawing, default_count in ((s, 1), (le, 1), (pa, 5)):
        drawing.add_argument("--count", "-n", type=int, default=default_count, help=f"how many personas (default {default_count})")
    for with_detail in (le, pa):
        with_detail.add_argument("--detail", choices=DETAILS, default="brief",
                                 help="brief = the 12-20 attributes picked for prompts (default); full = every attribute")
    for drawing in (s, le, p, pa):
        drawing.add_argument("--catalog", "--catalog-dir", dest="catalog_dir", help=CATALOG_HELP)
        drawing.add_argument("--seed", type=int, help="same seed, same result (default: a new seed each run)")
        drawing.add_argument("--locale", choices=LOCALES, help="language (default: RANDOM_PERSONA_LOCALE, else ko on a Korean system, else en)")
    v = sub.add_parser("validate", help="check a dictionary directory")
    v.add_argument("--catalog", "--catalog-dir", dest="catalog_dir", help=CATALOG_HELP)
    c = sub.add_parser("coverage", help="count options per dimension and how often each is drawn over a seed range (read-only)")
    c.add_argument("--catalog", "--catalog-dir", dest="catalog_dir", help=CATALOG_HELP)
    c.add_argument("--seed-start", type=int, default=1, help="first seed (default 1)")
    c.add_argument("--runs", type=int, default=1000, help="number of draws, one persona each, seed + 1 each time (default 1000)")
    c.add_argument("--json", action="store_true", help="print JSON instead of a table")
    c.add_argument("--locale", choices=LOCALES, help="language of the table (default as for the other commands)")
    h = sub.add_parser("hook", help="agent-harness hooks (used by the Claude Code plugin)")
    h.add_argument("event", choices=["session-start"], help="hook event")
    sub.add_parser("mcp", help="run the MCP server on stdio")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.cmd == "hook":
        from .hook import session_start_main
        return session_start_main()
    if args.cmd == "mcp":
        from .mcp_server import serve
        return serve()
    if args.cmd == "validate":
        issues = validate_dir(args.catalog_dir)
        for issue in issues:
            print(issue)
        print(f"FAIL: {len(issues)} problem(s)" if issues else "OK: dictionary is valid")
        return 1 if issues else 0

    try:
        catalog = load_catalog(args.catalog_dir)
        if args.cmd == "coverage":
            report = measure(catalog, args.seed_start, args.runs)
            print(json.dumps(report, ensure_ascii=False, indent=1) if args.json else render_coverage(report, args.locale or default_locale()))
            return 1 if report["constraint_violations"] else 0
        locale = args.locale or default_locale()
        cohort = draw(catalog, args.seed, 1 if args.cmd == "prompt" else args.count, locale)
    except CatalogError as exc:
        for issue in exc.issues:
            print(issue, file=sys.stderr)
        print(f"random-persona: dictionary is not valid ({len(exc.issues)} problem(s)) - run 'validate'", file=sys.stderr)
        return 2
    except (ValueError, SamplingError) as exc:
        print(f"random-persona: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    violations = [f"{p['persona_id']}: {e}" for p in cohort["personas"] for e in check_constraints(p, catalog)]
    if violations:
        for violation in violations:
            print(violation, file=sys.stderr)
        return 1
    if args.cmd == "prompt":
        print(render_agent_prompt(cohort["personas"][0], catalog, locale))   # stdout carries only the prompt - paste it as is
        print(f"seed {cohort['seed']} · dictionary {cohort['dictionary_version']}", file=sys.stderr)
    elif args.cmd == "lens":
        print(render_lens(cohort, catalog, locale, args.detail))
    elif args.cmd == "panel":
        print(render_panel(cohort, catalog, " ".join(args.topic), locale, args.detail))
    elif args.json:
        cohort["relaxations"] = meaningful_relaxations(cohort)   # records for criteria that could never be met are left out
        json.dump(cohort, sys.stdout, ensure_ascii=False, indent=1)
        sys.stdout.write("\n")
    else:
        print(render_text(cohort, catalog, locale))
    return 0
