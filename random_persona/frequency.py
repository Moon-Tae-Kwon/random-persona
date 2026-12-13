"""How often a persona appears: "sometimes", not every time.

A frequency is written as one of:
    always (also: on, true, yes)     every session
    never  (also: manual, off, false, no)   only when asked for (/persona, a tool call)
    0.25                             a probability between 0 and 1
    25%                              the same as a percentage
    1/4                              the same as "about one session in four"
    daily                            (session hook only) every session, and the same persona all day: the date is the seed
Numbers are plain ASCII digits (no exponent, no sign, no underscores), the same in the JavaScript port.
The decision for one session is derived from its session id, so resuming or compacting the session gives the same
answer and nothing has to be stored. Without a session id it is a fresh random decision.
"""
from __future__ import annotations

import hashlib
import re
import secrets

DEFAULT_FREQUENCY = "1/3"
DAILY = "daily"
ALWAYS = {"always", "on", "true", "yes"}
NEVER = {"never", "manual", "off", "false", "no"}
_NUMBER = re.compile(r"([0-9]{1,9})(?:\.([0-9]{1,9}))?|\.([0-9]{1,9})")
_RATIO = re.compile(r"([0-9]{1,9}) ?/ ?([0-9]{1,9})")


def parse_frequency(text) -> float:
    """Frequency text -> probability in [0, 1]. ValueError when it is not one of the forms above."""
    value = str(text).strip(" ").lower()
    if value in ALWAYS:
        return 1.0
    if value in NEVER:
        return 0.0
    ratio = _RATIO.fullmatch(value)
    percent = value.endswith("%")
    body = value[:-1] if percent else value
    if ratio and int(ratio.group(2)):
        number = int(ratio.group(1)) / int(ratio.group(2))
    elif not ratio and _NUMBER.fullmatch(body):
        number = float(body) / (100 if percent else 1)
    else:
        raise ValueError(f"frequency {str(text)!r} is not understood (use always, never, 0.25, 25% or 1/4)")
    if not 0 <= number <= 1:
        raise ValueError(f"frequency {str(text)!r} must be between 0 and 1")
    return number


def _unit(key: str) -> float:
    """A number in [0, 1) fixed by the key."""
    return int.from_bytes(hashlib.sha256(key.encode("utf-8", "surrogatepass")).digest()[:7], "big") / 2 ** 56


def appears(probability: float, session_id: str | None = None) -> bool:
    """Whether a persona appears this time. The same session id always gives the same answer."""
    if probability >= 1:
        return True
    if probability <= 0:
        return False
    roll = _unit(f"random-persona:appears:{session_id}") if session_id else secrets.randbelow(2 ** 53) / 2 ** 53
    return roll < probability


def session_seed(session_id: str) -> int:
    """The seed of a session's persona: fixed by the session id (63 bits), so the session keeps its persona."""
    return int.from_bytes(hashlib.sha256(f"random-persona:seed:{session_id}".encode("utf-8", "surrogatepass")).digest()[:8], "big") >> 1
