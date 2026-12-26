"""Keyboards and the bilingual language-selection screen."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .i18n import Translator

# Shown to people who have not chosen a language yet (and when changing it): both languages by design.
LANG_SELECT_TEXT = (
    "سلام! به ربات مدیریت کلید معلم ENM11 خوش آمدید.\n"
    "لطفاً زبان مورد نظر خود را انتخاب کنید.\n\n"
    "Welcome to ENM11 Teacher Key Management Bot.\n"
    "Please select your preferred language."
)
BTN_LANGUAGE = "🌐 Change Language / تغییر زبان"
TOO_MANY_BILINGUAL = (
    "درخواست‌های شما بیش‌ازحد سریع است. لطفاً کمی صبر کنید.\n"
    "You are sending requests too quickly. Please wait a moment."
)
GENERIC_ERROR_BILINGUAL = (
    "مشکلی پیش آمد. لطفاً بعداً دوباره تلاش کنید.\n"
    "Something went wrong. Please try again later."
)


def lang_keyboard() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🇮🇷 فارسی", callback_data="lang:fa")
    b.button(text="🇬🇧 English", callback_data="lang:en")
    b.adjust(2)
    return b.as_markup()


def main_menu(t: Translator) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t("btn.request"), callback_data="menu:request")
    b.button(text=t("btn.status"), callback_data="menu:status")
    b.button(text=t("btn.renew"), callback_data="menu:renew")
    b.button(text=t("btn.help"), callback_data="menu:help")
    b.button(text=BTN_LANGUAGE, callback_data="menu:lang")
    b.adjust(1, 1, 1, 1, 1)
    return b.as_markup()


def confirm_keyboard(t: Translator) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t("btn.confirm"), callback_data="req:confirm")
    b.button(text=t("btn.cancel"), callback_data="req:cancel")
    b.adjust(2)
    return b.as_markup()


def decision_keyboard(t: Translator, req: dict) -> InlineKeyboardMarkup:
    renewal = req.get("type") == "RENEWAL"
    rid, tg = req["id"], req["tg_user_id"]
    b = InlineKeyboardBuilder()
    b.button(text=t("btn.approve_renewal" if renewal else "btn.approve_teacher"), callback_data=f"ap:{rid}:{tg}")
    b.button(text=t("btn.reject_renewal" if renewal else "btn.reject_request"), callback_data=f"rj:{rid}:{tg}")
    b.adjust(2)
    return b.as_markup()


def admin_panel(t: Translator) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t("btn.pending"), callback_data="adm:pending")
    b.button(text=t("btn.teachers"), callback_data="adm:teachers")
    b.button(text=t("btn.stats"), callback_data="adm:stats")
    b.button(text=BTN_LANGUAGE, callback_data="menu:lang")
    b.adjust(1, 1, 1, 1)
    return b.as_markup()


def back_keyboard(t: Translator, target: str = "adm:panel", label: str = "btn.back") -> InlineKeyboardMarkup:
    return InlineKeyboardBuilder().button(text=t(label), callback_data=target).as_markup()


def nav_row(t: Translator, kind: str, offset: int, limit: int, total: int) -> list[InlineKeyboardButton]:
    row: list[InlineKeyboardButton] = []
    if offset > 0:
        row.append(InlineKeyboardButton(text=t("btn.prev"), callback_data=f"pg:{kind}:{max(0, offset - limit)}"))
    if offset + limit < total:
        row.append(InlineKeyboardButton(text=t("btn.next"), callback_data=f"pg:{kind}:{offset + limit}"))
    return row
