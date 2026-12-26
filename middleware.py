"""Per-user rate limiting, then language resolution (injects `t`, `lang`) and the first-visit gate."""
from __future__ import annotations

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message

from .i18n import DEFAULT_LANG, Translator
from .langstore import LangStore
from .security import RateLimiter
from .ui import LANG_SELECT_TEXT, TOO_MANY_BILINGUAL, lang_keyboard


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, limiter: RateLimiter, admin_id: int):
        self.limiter = limiter
        self.admin_id = admin_id
        self._notice = RateLimiter(1, limiter.window)  # one "too fast" notice per window

    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        if user is None or user.id == self.admin_id or self.limiter.allow(user.id):
            return await handler(event, data)
        if isinstance(event, CallbackQuery):
            await event.answer(TOO_MANY_BILINGUAL, show_alert=False)
        elif isinstance(event, Message) and self._notice.allow(user.id):
            await event.answer(TOO_MANY_BILINGUAL)
        return None


class LangMiddleware(BaseMiddleware):
    """Gives every handler `t` (a Translator for the user's language).

    A non-admin user who has never chosen a language sees only the selection screen until they
    choose (existing users from before the upgrade included). /start, /language and the language
    buttons are always allowed. The administrator is never blocked: unset means English."""

    def __init__(self, store: LangStore, admin_id: int):
        self.store = store
        self.admin_id = admin_id

    @staticmethod
    def _is_private(event) -> bool:
        chat = event.chat if isinstance(event, Message) else (event.message.chat if event.message else None)
        return bool(chat and chat.type == "private")

    @staticmethod
    def _always_allowed(event) -> bool:
        if isinstance(event, CallbackQuery):
            return (event.data or "").startswith(("lang:", "menu:lang"))
        text = (event.text or "").split(maxsplit=1)
        return bool(text) and text[0].split("@")[0] in ("/start", "/language")

    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        if user is None or not self._is_private(event):
            data["t"] = Translator(DEFAULT_LANG)
            return await handler(event, data)

        lang = await self.store.get(user.id)
        if lang is None and user.id != self.admin_id and not self._always_allowed(event):
            if isinstance(event, CallbackQuery):
                await event.answer()
                await event.message.answer(LANG_SELECT_TEXT, reply_markup=lang_keyboard())
            else:
                await event.answer(LANG_SELECT_TEXT, reply_markup=lang_keyboard())
            return None

        data["lang"] = lang or DEFAULT_LANG
        data["t"] = Translator(lang)
        return await handler(event, data)
