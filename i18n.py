"""Central translation lookup with fallback handling.

The key parameter is positional-only, so placeholders may be called `key` (the teacher key message does).

* tr(lang, key, **kw)      text in one language (fallback: English, then the key itself)
* tr_for(lang|None, ...)   for messages sent to someone else: their language, or both
                           languages when theirs is unknown (e.g. users from before the upgrade)
* Translator               per-event helper injected into handlers as `t`
Values passed as keyword arguments are HTML-escaped unless the name ends with `_html`.
"""
from __future__ import annotations

import logging

from . import lang_en, lang_fa
from .security import html_escape

log = logging.getLogger("enm11.i18n")

SUPPORTED = ("fa", "en")
DEFAULT_LANG = "en"
CATALOGS = {"en": lang_en.MESSAGES, "fa": lang_fa.MESSAGES}
SEPARATOR = "\n\n— — —\n\n"
SERVICE_ERROR_CODES = {"unauthorized", "replay", "misconfigured"}

_warned: set[tuple[str, str]] = set()


def is_supported(lang) -> bool:
    return lang in CATALOGS


def _warn_once(kind: str, key: str) -> None:
    if (kind, key) not in _warned:
        _warned.add((kind, key))
        log.warning("i18n %s: %s", kind, key)


def tr(lang: str | None, key: str, /, **kw) -> str:
    template = CATALOGS.get(lang or "", {}).get(key)
    if template is None:
        template = CATALOGS[DEFAULT_LANG].get(key)
        if template is None:
            _warn_once("missing key", key)
            return key
        _warn_once(f"fallback to {DEFAULT_LANG} for", f"{lang}:{key}")
    safe = {k: (v if k.endswith("_html") or not isinstance(v, str) else html_escape(v)) for k, v in kw.items()}
    try:
        return template.format(**safe)
    except (KeyError, IndexError, ValueError):
        _warn_once("bad placeholders", f"{lang}:{key}")
        return template


def tr_for(lang: str | None, key: str, /, **kw) -> str:
    if is_supported(lang):
        return tr(lang, key, **kw)
    return SEPARATOR.join(tr(code, key, **kw) for code in SUPPORTED)


class Translator:
    """`t("key", name=value)` in a fixed language."""

    def __init__(self, lang: str | None):
        self.lang = lang if is_supported(lang) else DEFAULT_LANG

    def __call__(self, key: str, /, **kw) -> str:
        return tr(self.lang, key, **kw)

    def status(self, status: str) -> str:
        key = f"st.{status}"
        return tr(self.lang, key) if key in CATALOGS[DEFAULT_LANG] else str(status)

    def error(self, exc) -> str:
        """User-facing text for an ApiError; the Worker's English message is never shown."""
        code = getattr(exc, "code", "")
        if code in SERVICE_ERROR_CODES:
            code = "service"
        key = f"err.{code}"
        return tr(self.lang, key if key in CATALOGS[DEFAULT_LANG] else "err.generic")
