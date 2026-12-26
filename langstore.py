"""Per-user language preference.

The preference is stored in the existing ENM11 database (Cloudflare KV, through the signed
Worker API) so it survives bot restarts and Railway redeploys. A small in-memory cache avoids
one Worker call per message. If the deployed Worker predates the language endpoints, the store
degrades to memory-only (and logs a warning) instead of breaking the bot.
"""
from __future__ import annotations

import logging

from .errors import ApiError
from .i18n import DEFAULT_LANG, SUPPORTED

log = logging.getLogger("enm11.lang")


class LangStore:
    def __init__(self, api):
        self._api = api
        self._cache: dict[int, str] = {}
        self._persistent = True

    @property
    def persistent(self) -> bool:
        return self._persistent

    def cached(self, user_id: int) -> str | None:
        return self._cache.get(user_id)

    def _no_endpoint(self) -> None:
        if self._persistent:
            self._persistent = False
            log.warning("Worker has no language endpoints: deploy the updated teacher-bot-api.js. "
                        "Language choices are kept in memory only until then.")

    async def get(self, user_id: int) -> str | None:
        """The chosen language, or None when the user has not chosen one yet.

        On a temporary Worker failure the default language is returned (and not cached) so a
        user who already chose a language is never sent back to the selection screen."""
        if user_id in self._cache:
            return self._cache[user_id]
        if not self._persistent:
            return None
        try:
            lang = await self._api.get_lang(user_id)
        except ApiError as exc:
            if exc.code == "not_found":
                self._no_endpoint()
                return None
            log.warning("Could not read language preference (%s); using default", exc.code)
            return DEFAULT_LANG
        if lang in SUPPORTED:
            self._cache[user_id] = lang
            return lang
        return None

    async def get_or_default(self, user_id: int) -> str:
        return (await self.get(user_id)) or DEFAULT_LANG

    async def set(self, user_id: int, lang: str) -> None:
        if lang not in SUPPORTED:
            raise ValueError("unsupported language")
        self._cache[user_id] = lang
        if not self._persistent:
            return
        try:
            await self._api.set_lang(user_id, lang)
        except ApiError as exc:
            if exc.code == "not_found":
                self._no_endpoint()
            else:
                log.warning("Could not save language preference (%s); kept in memory", exc.code)
