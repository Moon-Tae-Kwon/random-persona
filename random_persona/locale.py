"""Which language to write in when the caller does not say (labels exist in "en" and "ko")."""
from __future__ import annotations

import os

LOCALES = ("en", "ko")
LOCALE_ENV = "RANDOM_PERSONA_LOCALE"


def default_locale(environ=None) -> str:
    """RANDOM_PERSONA_LOCALE if set to a supported value; else "ko" when the system language is Korean; else "en"."""
    environ = os.environ if environ is None else environ
    chosen = (environ.get(LOCALE_ENV) or "").strip().lower()
    if chosen in LOCALES:
        return chosen
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = (environ.get(name) or "").lower()
        if value:
            return "ko" if value.startswith("ko") else "en"
    return "en"
