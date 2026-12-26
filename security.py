"""Request signing, input validation, rate limiting and log redaction."""
from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
import time
from collections import defaultdict, deque

# ------------------------------------------------------------------ signing


def sign_request(secret: str, method: str, path_with_query: str, body: str, ts: str, nonce: str) -> str:
    """HMAC-SHA256 over timestamp, nonce, method, path+query and the body hash.

    Must stay byte-for-byte compatible with verifyBotRequest() in the Worker.
    """
    body_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
    canonical = "\n".join([ts, nonce, method.upper(), path_with_query, body_hash])
    return hmac.new(secret.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def new_nonce() -> str:
    return secrets.token_urlsafe(24)


# --------------------------------------------------------------- validation

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_REQUEST_ID = re.compile(r"^R[A-HJ-NP-Z2-9]{10}$")
_TG_ID = re.compile(r"^[1-9][0-9]{0,14}$")


class ValidationError(ValueError):
    """Carries a stable `code` and the `field` name so the bot can show a translated message."""

    def __init__(self, code: str, field: str, **params):
        super().__init__(f"{field}: {code}")
        self.code = code
        self.field = field
        self.params = params


def clean_text(value: str, field: str, min_len: int, max_len: int) -> str:
    if not isinstance(value, str):
        raise ValidationError("bad_type", field)
    s = re.sub(r"\s+", " ", _CONTROL.sub(" ", value)).strip()
    if len(s) < min_len:
        raise ValidationError("too_short", field, min=min_len)
    if len(s) > max_len:
        raise ValidationError("too_long", field, max=max_len)
    if not any(ch.isalnum() for ch in s):
        raise ValidationError("no_alnum", field)
    return s


def validate_name(value: str) -> str:
    return clean_text(value, "full_name", 2, 80)


def validate_school(value: str) -> str:
    return clean_text(value, "school", 2, 120)


def validate_teacher_info(value: str) -> str:
    return clean_text(value, "teacher_info", 3, 200)


def valid_request_id(value: str) -> bool:
    return bool(_REQUEST_ID.match(value or ""))


def valid_tg_id(value: str) -> bool:
    return bool(_TG_ID.match(value or ""))


def html_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ------------------------------------------------------------- rate limiting


class RateLimiter:
    """Sliding-window limiter kept in memory (fine for a single bot process)."""

    def __init__(self, limit: int, window_seconds: float, clock=time.monotonic):
        self.limit = limit
        self.window = window_seconds
        self._clock = clock
        self._hits: dict[int, deque[float]] = defaultdict(deque)

    def allow(self, user_id: int) -> bool:
        now = self._clock()
        hits = self._hits[user_id]
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            return False
        hits.append(now)
        return True


# ------------------------------------------------------------ log redaction

_KEY_PATTERN = re.compile(r"ENM-[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}")
_TOKEN_PATTERN = re.compile(r"\b\d{6,}:[A-Za-z0-9_-]{30,}\b")


def redact(text: str) -> str:
    return _TOKEN_PATTERN.sub("[REDACTED_TOKEN]", _KEY_PATTERN.sub("[REDACTED_KEY]", text))


class RedactingFilter(logging.Filter):
    """Scrubs teacher keys and bot tokens from every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact(record.getMessage())
        record.args = ()
        return True
