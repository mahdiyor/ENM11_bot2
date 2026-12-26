"""Administrator module: approval, rejection, revocation, listings and key delivery.

Authorization is enforced twice: here (Telegram user id + private chat) and again
by the Worker, which re-checks the admin id on every decision endpoint.
The administrator sees everything in their own language; messages to teachers use the
teacher's language (both languages when it is not known yet).
"""
from __future__ import annotations

import asyncio
import logging
from collections import defaultdict

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import BaseFilter, Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .api_client import ApiClient
from .config import Config
from .errors import ApiError
from .i18n import Translator, tr_for
from .langstore import LangStore
from .render import fmt_date, key_message, rejection_message, request_card, stats_text, teacher_text
from .security import valid_request_id, valid_tg_id
from .ui import admin_panel, back_keyboard, decision_keyboard, nav_row

log = logging.getLogger("enm11.admin")
PAGE = 5

# One decision at a time per request: stops double-taps racing each other.
_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

ADMIN_CALLBACK_RE = r"^(ap|rj|pg|tv|rv|rvc|rq|adm):"


class AdminOnly(BaseFilter):
    def __init__(self, admin_id: int):
        self.admin_id = admin_id

    async def __call__(self, event: Message | CallbackQuery) -> bool:
        user = event.from_user
        chat = event.chat if isinstance(event, Message) else (event.message.chat if event.message else None)
        return bool(user and chat and user.id == self.admin_id and chat.type == "private")


# ------------------------------------------------------- shared notification


async def notify_admin(bot: Bot, cfg: Config, store: LangStore, req: dict) -> bool:
    """Send a request card with Approve/Reject buttons to the administrator (in their language)."""
    t = Translator(await store.get_or_default(cfg.admin_id))
    try:
        await bot.send_message(cfg.admin_id, request_card(t, req), reply_markup=decision_keyboard(t, req))
        return True
    except TelegramAPIError as exc:
        log.error("Could not notify administrator: %s", type(exc).__name__)
        return False


async def deliver_key(bot: Bot, store: LangStore, req: dict, key: str, expires_at: str) -> None:
    """Send the plaintext key privately to the teacher, in their language. The key is never logged."""
    lang = await store.get(int(req["tg_user_id"]))  # None -> both languages
    await bot.send_message(int(req["tg_user_id"]), key_message(lang, req.get("type", ""), key, expires_at),
                           protect_content=True)


# ------------------------------------------------------------------ router


def create_router(cfg: Config) -> Router:
    router = Router(name="admin")
    only = AdminOnly(cfg.admin_id)
    router.message.filter(only)
    router.callback_query.filter(only)

    # ---------------------------------------------------------------- panel
    @router.message(Command("admin"))
    async def admin_cmd(message: Message, t: Translator):
        await message.answer(t("adm.title"), reply_markup=admin_panel(t))

    @router.callback_query(F.data == "adm:panel")
    async def admin_panel_cb(cb: CallbackQuery, t: Translator):
        await cb.message.edit_text(t("adm.title"), reply_markup=admin_panel(t))
        await cb.answer()

    # -------------------------------------------------------------- pending
    async def render_pending(target, api: ApiClient, offset: int, edit: bool, t: Translator):
        data = await api.list_pending(offset, PAGE)
        items, total = data["items"], data["total"]
        if not items:
            text, kb = t("adm.pending_none"), back_keyboard(t)
        else:
            lines = [t("adm.pending_header", first=offset + 1, last=offset + len(items), total=total), ""]
            b = InlineKeyboardBuilder()
            for it in items:
                tag = t("tag.renewal" if it["type"] == "RENEWAL" else "tag.new")
                lines.append(t("adm.pending_line", id=it["id"], name=it["full_name"], tag=tag))
                b.row(InlineKeyboardButton(text=t("btn.review", id=it["id"]), callback_data=f"rq:{it['id']}"))
            nav = nav_row(t, "p", offset, PAGE, total)
            if nav:
                b.row(*nav)
            b.row(InlineKeyboardButton(text=t("btn.back"), callback_data="adm:panel"))
            text, kb = "\n".join(lines), b.as_markup()
        if edit:
            await target.edit_text(text, reply_markup=kb)
        else:
            await target.answer(text, reply_markup=kb)

    @router.message(Command("pending"))
    async def pending_cmd(message: Message, api: ApiClient, t: Translator):
        try:
            await render_pending(message, api, 0, False, t)
        except ApiError as e:
            await message.answer(t.error(e))

    @router.callback_query(F.data == "adm:pending")
    async def pending_cb(cb: CallbackQuery, api: ApiClient, t: Translator):
        try:
            await render_pending(cb.message, api, 0, True, t)
            await cb.answer()
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)

    @router.callback_query(F.data.regexp(r"^pg:p:\d{1,4}$"))
    async def pending_page(cb: CallbackQuery, api: ApiClient, t: Translator):
        try:
            await render_pending(cb.message, api, int(cb.data.split(":")[2]), True, t)
            await cb.answer()
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)

    @router.callback_query(F.data.regexp(r"^rq:R[A-HJ-NP-Z2-9]{10}$"))
    async def review_request(cb: CallbackQuery, api: ApiClient, t: Translator):
        rid = cb.data.split(":")[1]
        try:
            req = (await api.get_request(rid))["request"]
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)
            return
        kb = decision_keyboard(t, req) if req["status"] == "PENDING" else None
        await cb.message.answer(request_card(t, req), reply_markup=kb)
        await cb.answer()

    # ------------------------------------------------------ approve / reject
    @router.callback_query(F.data.regexp(r"^(ap|rj):R[A-HJ-NP-Z2-9]{10}:[1-9][0-9]{0,14}$"))
    async def decide(cb: CallbackQuery, api: ApiClient, bot: Bot, store: LangStore, t: Translator):
        action, rid, tg = cb.data.split(":")
        if not (valid_request_id(rid) and valid_tg_id(tg)):
            await cb.answer(t("alert.invalid"), show_alert=True)
            return
        async with _locks[rid]:
            try:
                res = (await api.approve(rid, tg)) if action == "ap" else (await api.reject(rid, tg))
            except ApiError as e:
                await cb.answer(t.error(e), show_alert=True)
                return
            req = res["request"]

            if res.get("already_processed"):
                await cb.message.edit_text(
                    request_card(t, req, t("foot.already_processed", status=t.status(res["status"]))), reply_markup=None)
                await cb.answer(t("alert.already"))
                return

            if res["status"] == "REJECTED":
                await cb.message.edit_text(request_card(t, req, t("foot.rejected")), reply_markup=None)
                await cb.answer(t("alert.rejected"))
                try:
                    lang = await store.get(int(req["tg_user_id"]))
                    await bot.send_message(int(req["tg_user_id"]), rejection_message(lang, req.get("type", "")))
                except TelegramAPIError as exc:
                    log.warning("Could not notify rejected user: %s", type(exc).__name__)
                return

            # APPROVED: deliver the one-time plaintext key privately.
            key = res.pop("key")
            try:
                await deliver_key(bot, store, req, key, res["expires_at"])
            except TelegramAPIError as exc:
                log.error("Key delivery failed for %s: %s", rid, type(exc).__name__)
                del key
                try:
                    await api.delivery_failed(rid)
                except ApiError:
                    log.error("Rollback after failed delivery also failed for %s", rid)
                    await cb.message.edit_text(request_card(t, req, t("foot.delivery_rb_failed")), reply_markup=None)
                    await cb.answer(t("alert.delivery_failed"), show_alert=True)
                    return
                req["status"] = "PENDING"
                await cb.message.edit_text(request_card(t, req, t("foot.delivery_failed")),
                                           reply_markup=decision_keyboard(t, req))
                await cb.answer(t("alert.delivery_failed"), show_alert=True)
                return
            del key
            try:
                await api.mark_delivered(rid)
            except ApiError:
                log.warning("Could not mark %s delivered", rid)
            await cb.message.edit_text(
                request_card(t, req, t("foot.approved", until=fmt_date(res["expires_at"]))), reply_markup=None)
            await cb.answer(t("alert.approved"))

    # ------------------------------------------------------------- teachers
    async def render_teachers(target, api: ApiClient, offset: int, t: Translator):
        data = await api.list_teachers(offset, PAGE)
        items, total = data["items"], data["total"]
        b = InlineKeyboardBuilder()
        if not items:
            text = t("adm.teachers_none")
        else:
            lines = [t("adm.teachers_header", first=offset + 1, last=offset + len(items), total=total), ""]
            for it in items:
                lines.append(t("adm.teacher_row", name=it["full_name"], school=it["school"],
                               status=t.status(it["status"]), date=fmt_date(it["expires_at"])))
                b.row(InlineKeyboardButton(text=it["full_name"][:40], callback_data=f"tv:{it['tg_user_id']}"))
            text = "\n".join(lines)
            nav = nav_row(t, "t", offset, PAGE, total)
            if nav:
                b.row(*nav)
        b.row(InlineKeyboardButton(text=t("btn.back"), callback_data="adm:panel"))
        await target.edit_text(text, reply_markup=b.as_markup())

    def teacher_kb(t: Translator, teacher: dict):
        b = InlineKeyboardBuilder()
        if teacher["status"] != "REVOKED":
            b.row(InlineKeyboardButton(text=t("btn.revoke"), callback_data=f"rv:{teacher['tg_user_id']}"))
        b.row(InlineKeyboardButton(text=t("btn.back_list"), callback_data="adm:teachers"))
        return b.as_markup()

    @router.message(Command("teachers"))
    async def teachers_cmd(message: Message, api: ApiClient, t: Translator):
        sent = await message.answer(t("adm.loading"))
        try:
            await render_teachers(sent, api, 0, t)
        except ApiError as e:
            await sent.edit_text(t.error(e))

    @router.callback_query(F.data == "adm:teachers")
    async def teachers_cb(cb: CallbackQuery, api: ApiClient, t: Translator):
        try:
            await render_teachers(cb.message, api, 0, t)
            await cb.answer()
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)

    @router.callback_query(F.data.regexp(r"^pg:t:\d{1,4}$"))
    async def teachers_page(cb: CallbackQuery, api: ApiClient, t: Translator):
        try:
            await render_teachers(cb.message, api, int(cb.data.split(":")[2]), t)
            await cb.answer()
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)

    @router.callback_query(F.data.regexp(r"^tv:[1-9][0-9]{0,14}$"))
    async def teacher_view(cb: CallbackQuery, api: ApiClient, t: Translator):
        try:
            teacher = (await api.get_teacher(cb.data.split(":")[1]))["teacher"]
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)
            return
        await cb.message.edit_text(teacher_text(t, teacher), reply_markup=teacher_kb(t, teacher))
        await cb.answer()

    # --------------------------------------------------------------- revoke
    async def ask_revoke(target, api: ApiClient, tg: str, edit: bool, t: Translator):
        teacher = (await api.get_teacher(tg))["teacher"]
        if teacher["status"] == "REVOKED":
            text, kb = teacher_text(t, teacher) + "\n\n" + t("adm.already_revoked"), None
        else:
            b = InlineKeyboardBuilder()
            b.button(text=t("btn.revoke_yes"), callback_data=f"rvc:{tg}")
            b.button(text=t("btn.cancel"), callback_data=f"tv:{tg}")
            b.adjust(2)
            text = teacher_text(t, teacher) + "\n\n" + t("adm.revoke_confirm")
            kb = b.as_markup()
        await (target.edit_text if edit else target.answer)(text, reply_markup=kb)

    @router.message(Command("revoke"))
    async def revoke_cmd(message: Message, command: CommandObject, api: ApiClient, t: Translator):
        arg = (command.args or "").strip()
        if not valid_tg_id(arg):
            await message.answer(t("adm.revoke_usage"))
            return
        try:
            await ask_revoke(message, api, arg, False, t)
        except ApiError as e:
            await message.answer(t.error(e))

    @router.callback_query(F.data.regexp(r"^rv:[1-9][0-9]{0,14}$"))
    async def revoke_ask_cb(cb: CallbackQuery, api: ApiClient, t: Translator):
        try:
            await ask_revoke(cb.message, api, cb.data.split(":")[1], True, t)
            await cb.answer()
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)

    @router.callback_query(F.data.regexp(r"^rvc:[1-9][0-9]{0,14}$"))
    async def revoke_confirm(cb: CallbackQuery, api: ApiClient, bot: Bot, store: LangStore, t: Translator):
        tg = cb.data.split(":")[1]
        try:
            res = await api.revoke_teacher(tg)
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)
            return
        if res.get("already_processed"):
            await cb.message.edit_text(t("adm.revoked_already"), reply_markup=None)
            await cb.answer()
            return
        await cb.message.edit_text(t("adm.revoked_done", tg=tg), reply_markup=None)
        await cb.answer(t("alert.revoked"))
        try:
            await bot.send_message(int(tg), tr_for(await store.get(int(tg)), "notify.revoked"))
        except TelegramAPIError:
            pass

    # ---------------------------------------------------------------- stats
    @router.message(Command("stats"))
    async def stats_cmd(message: Message, api: ApiClient, t: Translator):
        try:
            await message.answer(stats_text(t, await api.stats()))
        except ApiError as e:
            await message.answer(t.error(e))

    @router.callback_query(F.data == "adm:stats")
    async def stats_cb(cb: CallbackQuery, api: ApiClient, t: Translator):
        try:
            await cb.message.edit_text(stats_text(t, await api.stats()), reply_markup=back_keyboard(t))
            await cb.answer()
        except ApiError as e:
            await cb.answer(t.error(e), show_alert=True)

    return router


def create_guard_router() -> Router:
    """Catches admin commands/buttons from anyone who is NOT the administrator.
    Must be included AFTER the admin router."""
    router = Router(name="admin-guard")

    @router.message(Command("admin", "pending", "teachers", "revoke", "stats"))
    async def deny_cmd(message: Message, api: ApiClient, t: Translator):
        await message.answer(t("restricted"))
        if message.from_user:
            await api.audit(message.from_user.id, "unauthorized_admin_attempt", "command")

    @router.callback_query(F.data.regexp(ADMIN_CALLBACK_RE))
    async def deny_cb(cb: CallbackQuery, api: ApiClient, t: Translator):
        await cb.answer(t("restricted"), show_alert=True)
        await api.audit(cb.from_user.id, "unauthorized_admin_attempt", "callback")

    return router
