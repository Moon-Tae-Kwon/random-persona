"""History of recent combinations: exposure frequency and combination similarity (the inputs to duplicate suppression)."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from .catalog import Catalog

from .rules import value_key


def parse_time(value) -> datetime | None:
    if value is None or isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt is not None and dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def flatten_history(history: list | None) -> list[dict]:
    """A history entry is either a Persona dict (with an optional sampled_at) or a {"sampled_at", "personas": [...]} bundle."""
    out = []
    for entry in history or []:
        if not isinstance(entry, dict):
            continue
        if isinstance(entry.get("personas"), list):
            for p in entry["personas"]:
                if isinstance(p, dict) and isinstance(p.get("attributes"), dict):
                    out.append({**p, "sampled_at": p.get("sampled_at", entry.get("sampled_at"))})
        elif isinstance(entry.get("attributes"), dict):
            out.append(entry)
    return out


def recent_personas(history: list | None, now=None, window_days: int = 30) -> list[dict]:
    """If now is given, only the entries within [now - window, now]. Entries without sampled_at are treated as recent. If now is not given, all entries."""
    items = flatten_history(history)
    now = parse_time(now)
    if now is None:
        return items
    start = now - timedelta(days=window_days)
    kept = []
    for p in items:
        at = parse_time(p.get("sampled_at"))
        if at is None or start <= at <= now:
            kept.append(p)
    return kept


def feature_set(attributes: dict, catalog: Catalog) -> frozenset:
    return frozenset(
        (did, key) for did, value in attributes.items()
        if (key := value_key(did, value, catalog)) is not None
    )


def exposure_counts(personas: list[dict], catalog: Catalog) -> Counter:
    counts: Counter = Counter()
    for p in personas:
        counts.update(feature_set(p["attributes"], catalog))
    return counts


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


def max_similarity(features: frozenset, others: list[frozenset]) -> float:
    return max((jaccard(features, o) for o in others), default=0.0)
