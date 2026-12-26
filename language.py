"""/start, /language and language switching, for every user including the administrator."""
from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .i18n import SUPPORTED, Translator
from .langstore import LangStore
from .ui import LANG_SELECT_TEXT, lang_keyboard, main_menu

log = logging.getLogger("enm11.language")


def create_router() -> Router:
    router = Router(name="language")
    router.message.filter(F.chat.type == "private")
    router.callback_query.filter(F.message.chat.type == "private")

    @router.message(Command("start"))
    async def start(message: Message, state: FSMContext, store: LangStore):
        await state.clear()
        lang = await store.get(message.from_user.id)
        if lang is None:  # first visit: ask once, then remember
            await message.answer(LANG_SELECT_TEXT, reply_markup=lang_keyboard())
            return
        t = Translator(lang)
        await message.answer(t("welcome"), reply_markup=main_menu(t))

    @router.message(Command("language"))
    async def language_cmd(message: Message):
        await message.answer(LANG_SELECT_TEXT, reply_markup=lang_keyboard())

    @router.callback_query(F.data == "menu:lang")
    async def language_menu(cb: CallbackQuery):
        try:
            await cb.message.edit_text(LANG_SELECT_TEXT, reply_markup=lang_keyboard())
        except TelegramAPIError:
            await cb.message.answer(LANG_SELECT_TEXT, reply_markup=lang_keyboard())
        await cb.answer()

    @router.callback_query(F.data.in_({f"lang:{code}" for code in SUPPORTED}))
    async def choose(cb: CallbackQuery, state: FSMContext, store: LangStore):
        lang = cb.data.split(":")[1]
        await store.set(cb.from_user.id, lang)
        await state.clear()  # an unfinished form was written in the previous language
        t = Translator(lang)
        try:  # update the interface in place, immediately
            await cb.message.edit_text(t("welcome"), reply_markup=main_menu(t))
        except TelegramAPIError:
            await cb.message.answer(t("welcome"), reply_markup=main_menu(t))
        await cb.answer(t("lang.changed"))

    return router
