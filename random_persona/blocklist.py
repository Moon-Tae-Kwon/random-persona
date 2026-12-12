"""Blocklist check hook that prevents reproducing real people.

The same hook is applied to dictionary labels and to the display strings of generated personas. The list of real names
itself is not shipped in the repository (the operator fills in terms); regexes block the forms of expression that point to a real name.
"""
from __future__ import annotations

import re
from typing import Iterable


def check_text(text: str, blocklist: dict) -> list[str]:
    hits: list[str] = []
    lowered = text.lower()
    for term in blocklist.get("terms", []):
        if term and term.lower() in lowered:
            hits.append(f"term:{term}")
    for pattern in blocklist.get("patterns", []):
        if re.search(pattern, text):
            hits.append(f"pattern:{pattern}")
    return hits


def check_fields(record: dict, blocklist: dict) -> list[str]:
    return [f"field:{k}" for k in record if k in set(blocklist.get("forbidden_fields", []))]


def scan_texts(texts: Iterable[tuple[str, str]], blocklist: dict) -> list[str]:
    """Scan (location, string) pairs and return a list of 'location: reason' entries."""
    out: list[str] = []
    for where, text in texts:
        for hit in check_text(text, blocklist):
            out.append(f"{where}: {hit}")
    return out
