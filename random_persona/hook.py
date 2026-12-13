"""SessionStart hook for agent harnesses (Claude Code): now and then, put one randomly drawn persona into a new session.

Reads the hook's JSON from stdin (optional), writes the hook response JSON to stdout. It reads the bundled
dictionary and nothing else: no file is written, no network is used, nothing from the session is read or kept.
It must never break a session: any failure is reported on stderr and the hook exits 0 with no output.

Settings (environment variables, all optional):
    RANDOM_PERSONA=off               do nothing (also: 0, false, no)
    RANDOM_PERSONA_FREQUENCY=1/3     how often a new session gets a persona: always | never | 0.25 | 25% | 1/4 | daily
    RANDOM_PERSONA_COUNT=1           how many personas to draw
    RANDOM_PERSONA_DETAIL=brief      brief | full
    RANDOM_PERSONA_LOCALE=en         en | ko (default: ko on a Korean system, else en)
    RANDOM_PERSONA_CATALOG=full      bundled name or a dictionary directory
    RANDOM_PERSONA_SEED=             fixed seed (default: derived from the session id)
A session keeps its answer: whether a persona appears, and which one, follow from the session id, so a resumed or
compacted session sees the same persona again (or none again).
"""
from __future__ import annotations

import json
import os
import secrets
import sys

from . import daily_seed, draw
from .catalog import load_catalog
from .frequency import DAILY, DEFAULT_FREQUENCY, appears, parse_frequency, session_seed
from .lens import DETAILS, render_lens
from .locale import default_locale

OFF_VALUES = {"off", "0", "false", "no"}
FOOTERS = {
    "en": "The user can redraw with /persona, set how often a persona appears with RANDOM_PERSONA_FREQUENCY "
          "(always, never, 1/3, daily ...) and turn this off with RANDOM_PERSONA=off.",
    "ko": "사용자는 /persona 로 다시 뽑고, RANDOM_PERSONA_FREQUENCY(always, never, 1/3, daily …)로 등장 빈도를 정하고, "
          "RANDOM_PERSONA=off 로 끌 수 있다.",
}


def session_start(payload: dict | None = None, environ=None) -> dict | None:
    """Hook response for a SessionStart event, or None when no persona appears in this session."""
    environ = os.environ if environ is None else environ
    payload = payload if isinstance(payload, dict) else {}
    if (environ.get("RANDOM_PERSONA") or "").strip().lower() in OFF_VALUES:
        return None
    session_id = str(payload.get("session_id") or "")
    fixed = (environ.get("RANDOM_PERSONA_SEED") or "").strip()
    frequency = (environ.get("RANDOM_PERSONA_FREQUENCY") or "").strip().lower() or DEFAULT_FREQUENCY
    daily = frequency == DAILY          # the persona of the day: every session of the day meets the same person
    if not daily and not appears(parse_frequency(frequency), session_id or None):
        return None
    count = max(1, int((environ.get("RANDOM_PERSONA_COUNT") or "1").strip()))
    detail = (environ.get("RANDOM_PERSONA_DETAIL") or "brief").strip().lower()
    if detail not in DETAILS:
        detail = "brief"
    locale = default_locale(environ)
    catalog = load_catalog(environ.get("RANDOM_PERSONA_CATALOG") or None)
    seed = int(fixed) if fixed else daily_seed() if daily else (session_seed(session_id) if session_id else secrets.randbits(63))
    cohort = draw(catalog, seed, count, locale)
    text = render_lens(cohort, catalog, locale, detail, footer=FOOTERS[locale])
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}


def session_start_main(stdin=None, stdout=None) -> int:
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    try:
        raw = "" if stdin is None or stdin.isatty() else stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        response = session_start(payload)
        if response is not None:
            json.dump(response, stdout)        # ASCII-only JSON: safe whatever encoding stdout has
            stdout.write("\n")
    except Exception as exc:   # noqa: BLE001 - a hook must not break the session it is attached to
        print(f"random-persona hook: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 0
