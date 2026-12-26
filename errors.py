"""Exception raised for any failed call to the ENM11 Worker."""
from __future__ import annotations


class ApiError(Exception):
    """Error reported by the Worker. `code` is stable and drives the translated message;
    `message` is the Worker's English text and is only for logs, never shown to users."""

    def __init__(self, status: int, code: str, message: str, extra: dict | None = None):
        super().__init__(f"{status} {code}")
        self.status = status
        self.code = code
        self.message = message
        self.extra = extra or {}
