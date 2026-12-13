"""Command line: random-persona <sample|lens|prompt|card|options|validate|coverage|hook|mcp>   (or: python3 -m random_persona ...)"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__, daily_seed, draw
from .card import render_card_markdown, render_card_svg
from .agent_prompt import render_agent_prompt
from .catalog import CatalogError, load_catalog, validate_dir
from .constraints import check_constraints
from .coverage import measure, render_coverage
from .frequency import appears, parse_frequency
from .lens import DETAILS, render_lens
from .locale import LOCALES, default_locale
from .render import render_text
from .sampler import SamplingError, meaningful_relaxations

CATALOG_HELP = 'dictionary: a directory, or a bundled name - "full" (default) or "starter"; env RANDOM_PERSONA_CATALOG'


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="random-persona", allow_abbrev=False,
        description="Draw random fictional personas from an attribute dictionary. Random combinations only - "
                    "not a model of any real population, never a real person.")
    parser.add_argument("--version", action="version", version=f"random-persona {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True,
                                parser_class=lambda **kw: argparse.ArgumentParser(allow_abbrev=False, **kw))
    s = sub.add_parser("sample", help="draw personas and print them")
    s.add_argument("--json", action="store_true", help="print JSON instead of text")
    le = sub.add_parser("lens", help="draw personas as a 'lens' for an AI agent: a second point of view in the conversation")
    le.add_argument("--chance", metavar="P", help="draw only some of the time: always | never | 0.25 | 25%% | 1/4 "
                                                   "(otherwise print nothing and exit 0)")
    p = sub.add_parser("prompt", help="draw one persona as a role-play system prompt for an AI agent")
    ca = sub.add_parser("card", help="draw one persona as a card to keep or share (Markdown or an SVG image)")
    ca.add_argument("--format", choices=("md", "svg"), default="md", help="md (default) or svg")
    for drawing in (s, le):
        drawing.add_argument("--count", "-n", type=int, default=1, help="how many personas (default 1)")
    for with_detail in (le, ca):
        with_detail.add_argument("--detail", choices=DETAILS, default="brief",
                                 help="brief = the 12-20 attributes picked for prompts (default); full = every attribute")
    for drawing in (s, le, p, ca):
        drawing.add_argument("--where", action="append", default=[], metavar="COND",
                             help="only a persona that fits, e.g. --where 'age>=60' --where generation=gen_z (repeatable)")
        drawing.add_argument("--not", dest="where_not", action="append", default=[], metavar="DIM=VALUE",
                             help="rule values out, e.g. --not country=kr,us (same as --where 'country!=kr,us')")
        drawing.add_argument("--daily", action="store_true", help="the persona of the day: today's date is the seed")
    o = sub.add_parser("options", help="list the options of a dimension (the values --where accepts), or all dimensions")
    o.add_argument("dimension", nargs="?", help="dimension id; omit to list the dimensions")
    o.add_argument("--catalog", "--catalog-dir", dest="catalog_dir", help=CATALOG_HELP)
    o.add_argument("--locale", choices=LOCALES, help="language of the labels")
    for drawing in (s, le, p, ca):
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


def _options(catalog, dimension_id, locale: str) -> str:
    """Text for `options`: the dimensions, or one dimension's options with the names that --where accepts."""
    if dimension_id is None:
        return "\n".join(f"{d['dimension_id']}  ({d['labels_by_locale'].get(locale) or d['labels_by_locale']['en']})"
                         for d in catalog.active_dimensions())
    if not catalog.has_dimension(dimension_id):
        raise ValueError(f"the dictionary has no dimension {dimension_id!r} - run 'options' without a name to list them")
    dim = catalog.dimension(dimension_id)
    if dim["value_type"] == "range":
        return f"{dimension_id}: whole numbers from {dim['range']['min']} to {dim['range']['max']}  (--where '{dimension_id}>=N')"
    lines = []
    for option in catalog.selectable_options(dimension_id):
        tags = f"  [{', '.join(option['tags'])}]" if option["tags"] else ""
        lines.append(f"{option['option_id'].split('.', 1)[1]}  ({option['labels_by_locale'].get(locale) or option['labels_by_locale']['en']}){tags}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):      # labels are not ASCII; never fail on a terminal that is
        if hasattr(stream, "reconfigure") and (stream.encoding or "").lower().replace("-", "") != "utf8":
            stream.reconfigure(errors="backslashreplace")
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

    if args.cmd == "lens" and args.chance is not None:
        try:
            probability = parse_frequency(args.chance)
        except ValueError as exc:
            print(f"random-persona: {exc}", file=sys.stderr)
            return 2
        if not appears(probability):
            print("random-persona: no persona this time", file=sys.stderr)
            return 0

    try:
        catalog = load_catalog(args.catalog_dir)
        if args.cmd == "coverage":
            report = measure(catalog, args.seed_start, args.runs)
            print(json.dumps(report, ensure_ascii=False, indent=1) if args.json else render_coverage(report, args.locale or default_locale()))
            return 1 if report["constraint_violations"] else 0
        locale = args.locale or default_locale()
        if args.cmd == "options":
            print(_options(catalog, args.dimension, locale))
            return 0
        where = list(args.where)
        for text in args.where_not:
            if "=" not in text or any(op in text for op in ("!=", ">=", "<=")):
                raise ValueError(f"--not takes DIMENSION=VALUE, got {text!r}")
            where.append(text.replace("=", "!=", 1))
        if args.daily and args.seed is not None:
            raise ValueError("--daily and --seed cannot be combined")
        seed = daily_seed() if args.daily else args.seed
        cohort = draw(catalog, seed, getattr(args, "count", 1), locale, where)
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
    elif args.cmd == "card":
        render = render_card_svg if args.format == "svg" else render_card_markdown
        print(render(cohort["personas"][0], catalog, locale, args.detail).rstrip("\n"))
    elif args.json:
        cohort["relaxations"] = meaningful_relaxations(cohort)   # records for criteria that could never be met are left out
        json.dump(cohort, sys.stdout, ensure_ascii=False, indent=1)
        sys.stdout.write("\n")
    else:
        print(render_text(cohort, catalog, locale))
    return 0
