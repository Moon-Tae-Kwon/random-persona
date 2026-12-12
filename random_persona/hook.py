"""SessionStart hook for agent harnesses (Claude Code): put a freshly drawn persona lens into the new session's context.

Reads the hook's JSON from stdin (optional), writes the hook response JSON to stdout. It must never break a
session: any failure is reported on stderr and the hook exits 0 with no output.

Settings (environment variables, all optional):
    RANDOM_PERSONA=off             do nothing (also: 0, false, no)
    RANDOM_PERSONA_COUNT=1         how many personas to draw
    RANDOM_PERSONA_DETAIL=brief    brief | full
    RANDOM_PERSONA_LOCALE=en       en | ko (default: ko on a Korean system, else en)
    RANDOM_PERSONA_CATALOG=full    bundled name or a dictionary directory
    RANDOM_PERSONA_SEED=           fixed seed (default: a new one per session)
A session keeps its persona: when the same session starts again (resume, compaction) the same seed is reused.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import sys
import tempfile
from pathlib import Path

from . import draw
from .catalog import load_catalog
from .lens import DETAILS, render_lens
from .locale import default_locale

OFF_VALUES = {"off", "0", "false", "no"}
FOOTERS = {
    "en": "Redraw with /persona (several: /persona 8). Panel discussion on a topic: /persona-panel <topic>. "
          "Turn this off with RANDOM_PERSONA=off.",
    "ko": "다시 뽑기: /persona (여러 명: /persona 8). 주제를 두고 패널 토론: /persona-panel <주제>. 끄기: RANDOM_PERSONA=off.",
}


def _state_file(session_id: str) -> Path | None:
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", session_id or ""):
        return None
    return Path(tempfile.gettempdir()) / "random-persona" / f"{session_id}.seed"


def _session_seed(payload: dict, environ) -> int:
    fixed = (environ.get("RANDOM_PERSONA_SEED") or "").strip()
    if fixed:
        return int(fixed)
    state = _state_file(str(payload.get("session_id") or ""))
    if state is not None and state.is_file() and payload.get("source") != "clear":
        try:
            return int(state.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            pass
    seed = secrets.randbits(63)
    if state is not None:
        try:
            state.parent.mkdir(parents=True, exist_ok=True)
            state.write_text(str(seed), encoding="utf-8")
        except OSError:
            pass   # cannot remember it; the session still gets a persona
    return seed


def session_start(payload: dict | None = None, environ=None) -> dict | None:
    """Hook response for a SessionStart event, or None when switched off."""
    environ = os.environ if environ is None else environ
    payload = payload if isinstance(payload, dict) else {}
    if (environ.get("RANDOM_PERSONA") or "").strip().lower() in OFF_VALUES:
        return None
    count = max(1, int((environ.get("RANDOM_PERSONA_COUNT") or "1").strip()))
    detail = (environ.get("RANDOM_PERSONA_DETAIL") or "brief").strip().lower()
    if detail not in DETAILS:
        detail = "brief"
    locale = default_locale(environ)
    catalog = load_catalog(environ.get("RANDOM_PERSONA_CATALOG") or None)
    cohort = draw(catalog, _session_seed(payload, environ), count, locale)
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
            json.dump(response, stdout, ensure_ascii=False)
            stdout.write("\n")
    except Exception as exc:   # noqa: BLE001 - a hook must not break the session it is attached to
        print(f"random-persona hook: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 0
