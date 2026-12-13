"""One persona as a card to keep or pass around: Markdown, or a self-contained SVG image (no fonts, scripts or links)."""
from __future__ import annotations

import unicodedata
from xml.sax.saxutils import escape as _escape

from .catalog import Catalog
from .lens import DETAILS

_TEXT = {
    "en": {"title": "Random persona", "dictionary": "dictionary", "again": "Same person again",
           "note": "A fictional person assembled at random. Not a real person, not a sample of any population."},
    "ko": {"title": "랜덤 페르소나", "dictionary": "사전 버전", "again": "같은 사람 다시 뽑기",
           "note": "무작위로 조합한 가상 인물입니다. 실존 인물도, 어떤 집단의 표본도 아닙니다."},
}


def escape(text) -> str:
    """Text for an SVG text node or a double-quoted attribute; characters XML does not allow are dropped."""
    clean = "".join(ch for ch in str(text) if ch in "\t\n\r" or (ord(ch) >= 0x20 and ch not in "\ufffe\uffff"
                                                                    and not 0xD800 <= ord(ch) <= 0xDFFF))
    return _escape(clean, {'"': "&quot;"})


def _rows(persona: dict, catalog: Catalog, locale: str, detail: str) -> list[tuple[str, str]]:
    """(dimension name, value) pairs: the same selection as lens.persona_card, kept as pairs."""
    if detail not in DETAILS:
        raise ValueError(f"unsupported detail {detail!r} (supported: {', '.join(DETAILS)})")
    chosen = set(persona.get("prompt_attributes") or []) if detail == "brief" else None
    rows = []
    for dim in catalog.active_dimensions():
        did = dim["dimension_id"]
        if persona["attributes"].get(did) is None or (chosen is not None and did not in chosen):
            continue
        rows.append((dim["labels_by_locale"].get(locale) or dim["labels_by_locale"]["en"], persona["labels"][did]))
    return rows


def _command(persona: dict, locale: str) -> str:
    return f"random-persona lens --seed {persona['seed']}" + (" --locale ko" if locale == "ko" else "")


def render_card_markdown(persona: dict, catalog: Catalog, locale: str = "en", detail: str = "brief") -> str:
    """One persona (an element of draw()["personas"]) as a Markdown card."""
    text = _TEXT[locale] if locale in _TEXT else _TEXT["en"]
    rows = _rows(persona, catalog, locale, detail)
    lines = [f"### {text['title']}  `{persona['persona_id']}`", "", "| | |", "|---|---|"]
    lines += [f"| **{name.replace('|', '/')}** | {value.replace('|', '/')} |" for name, value in rows]
    lines += ["", f"seed {persona['seed']} · {text['dictionary']} {persona['dictionary_version']} · "
                  f"{text['again']}: `{_command(persona, locale)}`", "", f"_{text['note']}_"]
    return "\n".join(lines)


def _width(text: str) -> float:
    """Rough width in units of one Latin letter (wide East Asian characters count double)."""
    return sum(2.0 if unicodedata.east_asian_width(ch) in "WF" else 1.0 for ch in text)


def _wrap(text: str, limit: float) -> list[str]:
    lines, current = [], ""
    for word in text.split(" "):
        candidate = f"{current} {word}".strip()
        if _width(candidate) <= limit or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    out = []
    for line in lines:                      # a single word longer than the line (long Korean phrase without spaces)
        while _width(line) > limit:
            cut = len(line)
            while _width(line[:cut]) > limit:
                cut -= 1
            out.append(line[:cut])
            line = line[cut:]
        out.append(line)
    return out


def render_card_svg(persona: dict, catalog: Catalog, locale: str = "en", detail: str = "brief") -> str:
    """One persona as an SVG image. Plain shapes and text only, so it can be embedded anywhere an image can."""
    text = _TEXT[locale] if locale in _TEXT else _TEXT["en"]
    rows = _rows(persona, catalog, locale, detail)
    width, pad, name_x, value_x, line_h = 760, 32, 32, 300, 22
    body = []
    sub_lines = _wrap(f"{persona['persona_id']} · seed {persona['seed']} · {text['dictionary']} {persona['dictionary_version']}", 88)
    command_lines = _wrap(_command(persona, locale), 96)
    head_h = 62 + 20 * len(sub_lines)
    y = head_h + 38
    for index, (name, value) in enumerate(rows):
        name_lines, value_lines = _wrap(name, 30), _wrap(value, 52)
        height = max(len(name_lines), len(value_lines)) * line_h + 12
        if index % 2 == 0:
            body.append(f'<rect x="{pad - 12}" y="{y - 18}" width="{width - 2 * pad + 24}" height="{height}" rx="6" fill="#f4f1ea"/>')
        for i, part in enumerate(name_lines):
            body.append(f'<text x="{name_x}" y="{y + i * line_h}" class="name">{escape(part)}</text>')
        for i, part in enumerate(value_lines):
            body.append(f'<text x="{value_x}" y="{y + i * line_h}" class="value">{escape(part)}</text>')
        y += height
    footer_y = y + 18
    total = footer_y + 44 + 18 * len(command_lines)
    font = "-apple-system, 'Segoe UI', 'Noto Sans', 'Noto Sans KR', 'Apple SD Gothic Neo', 'Malgun Gothic', Helvetica, Arial, sans-serif"
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{total}" viewBox="0 0 {width} {total}" role="img" '
        f'aria-label="{escape(text["title"])} {persona["persona_id"]}">',
        f'<style>text{{font-family:{font}}}.name{{font-size:14px;fill:#6b6455}}.value{{font-size:14px;fill:#1f1c17;font-weight:600}}'
        '.title{font-size:22px;font-weight:700;fill:#fffaf0}.sub{font-size:13px;fill:#e9dfc9}.foot{font-size:12px;fill:#6b6455}'
        '.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;fill:#3b362c}</style>',
        f'<rect width="{width}" height="{total}" rx="16" fill="#fffdf8" stroke="#d9d0bd"/>',
        f'<path d="M0 16a16 16 0 0 1 16-16h{width - 32}a16 16 0 0 1 16 16v{head_h - 16}H0z" fill="#3d5a80"/>',
        '<circle cx="52" cy="40" r="20" fill="#ee6c4d"/><circle cx="52" cy="34" r="7" fill="#fffaf0"/>'
        '<path d="M38 53a14 12 0 0 1 28 0z" fill="#fffaf0"/>',
        f'<text x="88" y="36" class="title">{escape(text["title"])}</text>',
        *[f'<text x="88" y="{60 + 20 * i}" class="sub">{escape(part)}</text>' for i, part in enumerate(sub_lines)],
    ]
    foot = [
        f'<text x="{pad}" y="{footer_y + 8}" class="foot">{escape(text["again"])}:</text>',
        *[f'<text x="{pad}" y="{footer_y + 26 + 18 * i}" class="mono">{escape(part)}</text>' for i, part in enumerate(command_lines)],
        f'<text x="{pad}" y="{footer_y + 30 + 18 * len(command_lines)}" class="foot">{escape(text["note"])}</text>',
        "</svg>",
    ]
    return "\n".join(head + body + foot) + "\n"
