"""Teacher renewal module: /renew and the Renew Teacher Access button."""
from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from .admin import notify_admin
from .api_client import ApiClient
from .config import Config
from .errors import ApiError
from .i18n import Translator
from .langstore import LangStore
from .render import fmt_date
from .ui import main_menu

log = logging.getLogger("enm11.renewal")

RENEW_WINDOW_DAYS = 7


async def handle_renewal(target: Message, user_id: int, api: ApiClient, bot: Bot, cfg: Config,
                         store: LangStore, t: Translator) -> None:
    try:
        st = await api.user_status(user_id)
    except ApiError as e:
        await target.answer(t.error(e))
        return

    status, teacher = st.get("status"), st.get("teacher")
    if status == "PENDING":
        await target.answer(t("req.pending"))
        return
    if teacher is None:
        await target.answer(t("renew.not_teacher"), reply_markup=main_menu(t))
        return
    if status == "REVOKED":
        await target.answer(t("req.revoked"))
        return

    # Renew when expired, within the last week of validity, or if the key was never used (e.g. lost).
    if status == "APPROVED" and teacher["days_left"] > RENEW_WINDOW_DAYS and teacher["key_redeemed"]:
        await target.answer(t("renew.too_early", date=fmt_date(teacher["expires_at"]),
                              days=teacher["days_left"], window=RENEW_WINDOW_DAYS))
        return

    try:
        res = await api.create_renewal(user_id)
    except ApiError as e:
        await target.answer(t.error(e))
        return
    await target.answer(t("renew.submitted"), reply_markup=main_menu(t))
    if not await notify_admin(bot, cfg, store, res["request"]):
        log.warning("Renewal %s is stored; administrator can find it with /pending", res["request"]["id"])


def create_router() -> Router:
    router = Router(name="renewal")
    router.message.filter(F.chat.type == "private")
    router.callback_query.filter(F.message.chat.type == "private")

    @router.message(Command("renew"))
    async def renew_cmd(message: Message, api: ApiClient, bot: Bot, cfg: Config, store: LangStore, t: Translator):
        await handle_renewal(message, message.from_user.id, api, bot, cfg, store, t)

    @router.callback_query(F.data == "menu:renew")
    async def renew_cb(cb: CallbackQuery, api: ApiClient, bot: Bot, cfg: Config, store: LangStore, t: Translator):
        await cb.answer()
        await handle_renewal(cb.message, cb.from_user.id, api, bot, cfg, store, t)

    return router
