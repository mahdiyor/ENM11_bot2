"""Pure text builders (no Telegram imports) so every message can be tested in both languages."""
from __future__ import annotations

from datetime import datetime

from .i18n import Translator, tr_for


def fmt_date(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%Y-%m-%d")
    except ValueError:
        return "—"


def request_card(t: Translator, req: dict, footer: str = "") -> str:
    renewal = req.get("type") == "RENEWAL"
    lines = [
        t("card.title_renewal" if renewal else "card.title_verification"),
        "",
        t("card.full_name", v=str(req.get("full_name", ""))),
        t("card.school", v=str(req.get("school", ""))),
        t("card.tg_id", v=str(req.get("tg_user_id", ""))),
    ]
    if req.get("tg_username"):
        lines.append(t("card.username", v=str(req["tg_username"])))
    if not renewal:
        lines.append(t("card.info", v=str(req.get("teacher_info", ""))))
    lines += [
        t("card.req_id", v=str(req.get("id", ""))),
        t("card.submitted", v=fmt_date(req.get("created_at"))),
        t("card.status", v=t.status(str(req.get("status", "")))),
    ]
    if footer:
        lines += ["", footer]
    return "\n".join(lines)


def user_status_text(t: Translator, data: dict) -> str:
    status = data.get("status")
    teacher = data.get("teacher") or {}
    if status == "APPROVED":
        return t("us.approved", date=fmt_date(teacher.get("expires_at")), days=teacher.get("days_left", 0))
    if status == "EXPIRED":
        return t("us.expired", date=fmt_date(teacher.get("expires_at")))
    if status == "REVOKED":
        return t("us.revoked")
    if status == "PENDING":
        pending = data.get("pending_request") or {}
        key = "us.pending_renewal" if pending.get("type") == "RENEWAL" else "us.pending_verification"
        return t(key, id=str(pending.get("id", "")))
    if status == "REJECTED":
        return t("us.rejected")
    return t("us.none")


def teacher_text(t: Translator, teacher: dict) -> str:
    return t(
        "adm.teacher_detail",
        name=teacher["full_name"], school=teacher["school"], tg=teacher["tg_user_id"],
        status=t.status(teacher["status"]), issued=fmt_date(teacher["key_issued_at"]),
        expires=fmt_date(teacher["expires_at"]), used=t("yes" if teacher["key_redeemed"] else "no"),
        renewals=teacher["renewals"],
    )


def stats_text(t: Translator, s: dict) -> str:
    return t("adm.stats", pending=s["pending"], total=s["teachers_total"], active=s["active"],
             expiring=s["expiring_7d"], expired=s["expired"], revoked=s["revoked"])


def key_message(lang: str | None, request_type: str, key: str, expires_at: str) -> str:
    """The private message that carries the plaintext key. `lang=None` -> both languages."""
    name = "key.renewed" if request_type == "RENEWAL" else "key.approved"
    return tr_for(lang, name, key=key, until=fmt_date(expires_at))


def rejection_message(lang: str | None, request_type: str) -> str:
    name = "notify.rejected_renewal" if request_type == "RENEWAL" else "notify.rejected_verification"
    return tr_for(lang, name)
