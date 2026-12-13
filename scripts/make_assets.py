#!/usr/bin/env python3
"""Build the images used by the READMEs (docs/assets/*.svg) from real output.

    python3 scripts/make_assets.py            # rewrite docs/assets/*.svg
    python3 scripts/make_assets.py --check    # exit 1 if a file on disk differs from what would be written now

- card-en.svg / card-ko.svg   `random-persona card --seed 42 --format svg` as it is
- demo-cli.svg                the real output of the commands shown, drawn as a terminal window
- demo-session.svg            a real Claude Code session with a persona (docs/assets/transcripts/), drawn as a terminal
- banner.svg                  the project banner (drawn here, no external artwork)
Plain SVG only: shapes and text, no scripts, links, fonts or embedded images.
"""
from __future__ import annotations

import sys
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from random_persona import draw, load_catalog, render_card_svg, render_lens  # noqa: E402
from random_persona.cli import _options  # noqa: E402

ASSETS = ROOT / "docs" / "assets"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
COLS = 96


def width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def wrap(line: str, cols: int = COLS) -> list[str]:
    if width(line) <= cols:
        return [line]
    indent = "   " if line[:2] in ("- ", "1.", "2.", "3.", "4.", "5.", "6.") else ""
    out, current = [], ""
    for word in line.split(" "):
        candidate = word if not current else f"{current} {word}"
        if width(candidate) <= cols:
            current = candidate
        else:
            out.append(current)
            current = indent + word
    out.append(current)
    return out


def terminal(title: str, blocks: list[tuple[str, str]]) -> str:
    """blocks: (kind, text) with kind in prompt | out | dim | accent. Returns an SVG drawing of a terminal window."""
    colors = {"prompt": "#9ece6a", "out": "#d5d9e8", "dim": "#7a819c", "accent": "#ffb86b", "head": "#7dcfff"}
    rows: list[tuple[str, str]] = []
    for kind, text in blocks:
        for raw in text.split("\n"):
            style = kind
            if kind == "out" and raw.startswith("#"):
                style = "head"
            elif kind == "out" and ("Persona view:" in raw or raw.startswith("*Joining")):
                style = "accent"
            for part in wrap(raw):
                rows.append((style, part))
                if style == "accent" and "Persona view:" in raw:
                    style = "accent"
    line_h, top, left, w = 19, 58, 22, 860
    h = top + len(rows) * line_h + 18
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">',
        f'<style>text{{font-family:{MONO};font-size:13px;white-space:pre}}.t{{font-family:{SANS};font-size:13px;fill:#9aa3c0}}</style>',
        f'<rect width="{w}" height="{h}" rx="10" fill="#1a1b26"/>',
        f'<path d="M0 10a10 10 0 0 1 10-10h{w - 20}a10 10 0 0 1 10 10v26H0z" fill="#24283b"/>',
        '<circle cx="20" cy="18" r="6" fill="#f7768e"/><circle cx="40" cy="18" r="6" fill="#e0af68"/><circle cx="60" cy="18" r="6" fill="#9ece6a"/>',
        f'<text x="{w // 2}" y="23" text-anchor="middle" class="t">{escape(title)}</text>',
    ]
    for index, (style, text) in enumerate(rows):
        if text:
            weight = ' font-weight="700"' if style in ("head", "prompt") else ""
            out.append(f'<text x="{left}" y="{top + index * line_h}" fill="{colors[style]}"{weight} xml:space="preserve">{escape(text)}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def demo_cli() -> str:
    catalog = load_catalog()
    lens = render_lens(draw(catalog, 42, 1, "en"), catalog, "en").split("\n")
    stop = lens.index("## How this persona takes part")
    shown = "\n".join(lens[:stop]).rstrip()
    cond = draw(catalog, 7, 1, "en", ["age>=65", "digital_access!=full"])
    persona = cond["personas"][0]
    labels = persona["labels"]
    picked = [f"- {catalog.dimension(d)['labels_by_locale']['en']}: {labels[d]}" for d in ("age", "country", "digital_access", "usage_context")]
    generations = _options(catalog, "generation", "en").split("\n")[:3]
    return terminal("random-persona (real output, dictionary " + catalog.dictionary_version + ")", [
        ("prompt", "$ random-persona lens --seed 42"),
        ("out", shown),
        ("dim", "[... how the persona takes part: 5 short rules for the agent ...]"),
        ("out", ""),
        ("prompt", "$ random-persona lens --seed 7 --where 'age>=65' --not digital_access=full"),
        ("out", f"# Random persona  (seed {cond['seed']} · dictionary {cond['dictionary_version']})"),
        ("out", "\n".join(picked)),
        ("dim", "[... the other attributes are left to chance; the seed shown reproduces this person ...]"),
        ("out", ""),
        ("prompt", "$ random-persona options generation"),
        ("out", "\n".join(generations)),
        ("dim", "[...]"),
    ])


def demo_session() -> str:
    transcripts = ASSETS / "transcripts"
    question = (transcripts / "question.txt").read_text(encoding="utf-8").strip()
    answer = (transcripts / "with-persona-seed-13.md").read_text(encoding="utf-8").strip()
    return terminal("Claude Code with random-persona (a real session, unedited)", [
        ("prompt", f'> {question}'),
        ("out", ""),
        ("out", answer),
    ])


def banner() -> str:
    w, h = 1200, 300
    people = []
    for i, x in enumerate((110, 200, 290, 380, 470)):
        chosen = i == 3
        fill = "#ee6c4d" if chosen else "#98c1d9"
        opacity = "1" if chosen else "0.55"
        y = 150 if chosen else 165
        people.append(f'<g opacity="{opacity}" fill="{fill}"><circle cx="{x}" cy="{y - 38}" r="22"/>'
                      f'<path d="M{x - 38} {y + 62}a38 46 0 0 1 76 0z"/></g>')
    die = ('<g transform="translate(408 44) rotate(12)"><rect width="46" height="46" rx="9" fill="#fffaf0"/>'
           '<circle cx="12" cy="12" r="4" fill="#293241"/><circle cx="34" cy="12" r="4" fill="#293241"/><circle cx="23" cy="23" r="4" fill="#293241"/>'
           '<circle cx="12" cy="34" r="4" fill="#293241"/><circle cx="34" cy="34" r="4" fill="#293241"/></g>')
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        'aria-label="random-persona: a stranger\'s point of view, now and then">',
        f'<style>text{{font-family:{SANS}}}</style>',
        f'<rect width="{w}" height="{h}" rx="24" fill="#293241"/>',
        f'<rect x="40" y="250" width="{w - 80}" height="2" fill="#3d5a80"/>',
        *people, die,
        '<text x="560" y="128" font-size="62" font-weight="800" fill="#fffaf0">random-persona</text>',
        '<text x="562" y="176" font-size="25" fill="#e0fbfc">A stranger\'s point of view, now and then.</text>',
        '<text x="562" y="212" font-size="18" fill="#98c1d9">One randomly drawn fictional person joins your AI session</text>',
        '<text x="562" y="238" font-size="18" fill="#98c1d9">and shows what your own data and habits of thought leave out.</text>',
        '<text x="110" y="282" font-size="15" fill="#98c1d9">85 dimensions · 5,762 options · Claude Code plugin · MCP server · CLI · Python and JavaScript · no dependencies</text>',
        "</svg>",
    ]) + "\n"


def build() -> dict:
    catalog = load_catalog()
    cards = {loc: render_card_svg(draw(catalog, 42, 1, loc)["personas"][0], catalog, loc) for loc in ("en", "ko")}
    return {"card-en.svg": cards["en"], "card-ko.svg": cards["ko"], "demo-cli.svg": demo_cli(), "demo-session.svg": demo_session(),
            "banner.svg": banner()}


def main(argv: list) -> int:
    check, stale = "--check" in argv, []
    for name, text in build().items():
        path = ASSETS / name
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            path.write_text(text, encoding="utf-8")
            print(f"wrote docs/assets/{name} ({len(text.encode('utf-8'))} bytes)")
    if stale:
        print("stale images: " + ", ".join(stale) + " - run: python3 scripts/make_assets.py")
        return 1
    if check:
        print("images are up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
