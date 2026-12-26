"""Teacher verification module: /help, /request, /status, /cancel (/start lives in language.py)."""
from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from .admin import notify_admin
from .api_client import ApiClient
from .config import Config
from .errors import ApiError
from .i18n import Translator
from .langstore import LangStore
from .render import user_status_text
from .security import ValidationError, validate_name, validate_school, validate_teacher_info
from .ui import confirm_keyboard, main_menu

log = logging.getLogger("enm11.verification")


class RequestForm(StatesGroup):
    name = State()
    school = State()
    info = State()
    confirm = State()


def create_router() -> Router:
    router = Router(name="verification")
    router.message.filter(F.chat.type == "private")
    router.callback_query.filter(F.message.chat.type == "private")

    # ------------------------------------------------------------ basics
    @router.message(Command("help"))
    async def help_cmd(message: Message, t: Translator):
        await message.answer(t("help"), reply_markup=main_menu(t))

    @router.callback_query(F.data == "menu:help")
    async def help_cb(cb: CallbackQuery, t: Translator):
        await cb.message.answer(t("help"), reply_markup=main_menu(t))
        await cb.answer()

    @router.message(Command("cancel"))
    async def cancel_cmd(message: Message, state: FSMContext, t: Translator):
        if await state.get_state() is None:
            await message.answer(t("req.nothing_to_cancel"), reply_markup=main_menu(t))
            return
        await state.clear()
        await message.answer(t("req.cancelled"), reply_markup=main_menu(t))

    # ------------------------------------------------------------ status
    async def send_status(target: Message, user_id: int, api: ApiClient, t: Translator):
        try:
            data = await api.user_status(user_id)
        except ApiError as e:
            await target.answer(t.error(e))
            return
        await target.answer(user_status_text(t, data), reply_markup=main_menu(t))

    @router.message(Command("status"))
    async def status_cmd(message: Message, api: ApiClient, t: Translator):
        await send_status(message, message.from_user.id, api, t)

    @router.callback_query(F.data == "menu:status")
    async def status_cb(cb: CallbackQuery, api: ApiClient, t: Translator):
        await cb.answer()
        await send_status(cb.message, cb.from_user.id, api, t)

    # ----------------------------------------------------------- request
    async def begin(target: Message, user_id: int, state: FSMContext, api: ApiClient, t: Translator):
        try:
            data = await api.user_status(user_id)
        except ApiError as e:
            await target.answer(t.error(e))
            return
        status = data.get("status")
        if status == "APPROVED":
            await target.answer(t("req.already_active"))
            return
        if status == "EXPIRED":
            await target.answer(t("req.already_expired"))
            return
        if status == "REVOKED":
            await target.answer(t("req.revoked"))
            return
        if status == "PENDING":
            await target.answer(t("req.pending"))
            return
        await state.clear()
        await state.set_state(RequestForm.name)
        await target.answer(t("req.step1"))

    @router.message(Command("request"))
    async def request_cmd(message: Message, state: FSMContext, api: ApiClient, t: Translator):
        await begin(message, message.from_user.id, state, api, t)

    @router.callback_query(F.data == "menu:request")
    async def request_cb(cb: CallbackQuery, state: FSMContext, api: ApiClient, t: Translator):
        await cb.answer()
        await begin(cb.message, cb.from_user.id, state, api, t)

    async def read_text(message: Message, validator, t: Translator) -> str | None:
        text = message.text or ""
        if text.startswith("/"):
            await message.answer(t("req.answer_prompt"))
            return None
        try:
            return validator(text)
        except ValidationError as e:
            await message.answer(t(f"val.{e.code}", field=t(f"field.{e.field}"), **e.params))
            return None

    @router.message(StateFilter(RequestForm.name), F.text)
    async def got_name(message: Message, state: FSMContext, t: Translator):
        value = await read_text(message, validate_name, t)
        if value is None:
            return
        await state.update_data(full_name=value)
        await state.set_state(RequestForm.school)
        await message.answer(t("req.step2"))

    @router.message(StateFilter(RequestForm.school), F.text)
    async def got_school(message: Message, state: FSMContext, t: Translator):
        value = await read_text(message, validate_school, t)
        if value is None:
            return
        await state.update_data(school=value)
        await state.set_state(RequestForm.info)
        await message.answer(t("req.step3"))

    @router.message(StateFilter(RequestForm.info), F.text)
    async def got_info(message: Message, state: FSMContext, t: Translator):
        value = await read_text(message, validate_teacher_info, t)
        if value is None:
            return
        await state.update_data(teacher_info=value)
        await state.set_state(RequestForm.confirm)
        d = await state.get_data()
        await message.answer(
            t("req.confirm", full_name=d["full_name"], school=d["school"], teacher_info=d["teacher_info"]),
            reply_markup=confirm_keyboard(t))

    @router.message(StateFilter(RequestForm.name, RequestForm.school, RequestForm.info))
    async def not_text(message: Message, t: Translator):
        await message.answer(t("req.text_only"))

    @router.callback_query(StateFilter(RequestForm.confirm), F.data == "req:cancel")
    async def confirm_cancel(cb: CallbackQuery, state: FSMContext, t: Translator):
        await state.clear()
        await cb.message.edit_text(t("req.cancelled"), reply_markup=None)
        await cb.answer()

    @router.callback_query(StateFilter(RequestForm.confirm), F.data == "req:confirm")
    async def confirm_submit(cb: CallbackQuery, state: FSMContext, api: ApiClient, bot: Bot, cfg: Config,
                             store: LangStore, t: Translator):
        d = await state.get_data()
        await state.clear()  # clear first: a double tap can never submit twice
        await cb.message.edit_reply_markup(reply_markup=None)
        await cb.answer()
        if not all(k in d for k in ("full_name", "school", "teacher_info")):
            await cb.message.answer(t("req.session_expired"))
            return
        try:
            res = await api.create_request(cb.from_user.id, cb.from_user.username, d["full_name"], d["school"], d["teacher_info"])
        except ApiError as e:
            await cb.message.answer(t.error(e))
            return
        await cb.message.answer(t("submitted"), reply_markup=main_menu(t))
        if not await notify_admin(bot, cfg, store, res["request"]):
            log.warning("Request %s is stored; administrator can find it with /pending", res["request"]["id"])

    @router.callback_query(F.data.in_({"req:confirm", "req:cancel"}))
    async def stale_confirm(cb: CallbackQuery, t: Translator):
        await cb.answer(t("req.stale"), show_alert=True)

    return router
