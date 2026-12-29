"""English texts. Placeholders: {name}; values are HTML-escaped automatically unless the
placeholder name ends with _html. Keep the key set identical to lang_fa.py (tests check it)."""

MESSAGES = {
    # ---- general
    "welcome": (
        "<b>Welcome to ENM11 Teacher Verification.</b>\n\n"
        "This bot is used exclusively by teachers who need access to the ENM11 teacher account system.\n\n"
        "All requests require administrator approval."
    ),
    "help": (
        "<b>ENM11 Teacher Verification — Help</b>\n\n"
        "<b>How it works</b>\n"
        "1. Request teacher access and submit your details.\n"
        "2. The administrator reviews your request.\n"
        "3. If approved, you receive a personal key here, in this private chat.\n"
        "4. Enter the key once in the ENM11 app. It is valid for 30 days.\n"
        "5. Before it expires, use Renew Teacher Access.\n\n"
        "<b>Commands</b>\n"
        "/start — main menu\n"
        "/request — request teacher access\n"
        "/status — check verification status\n"
        "/renew — renew teacher access\n"
        "/language — change language\n"
        "/cancel — cancel the current action\n"
        "/help — this message\n\n"
        "Never share your key with anyone. The administrator will never ask you for it."
    ),
    "submitted": "Your teacher verification request has been submitted. Please wait for administrator approval.",
    "restricted": "This command is restricted to the administrator.",
    "lang.changed": "Language: English",
    "yes": "yes",
    "no": "no",

    # ---- buttons
    "btn.request": "Request Teacher Access",
    "btn.status": "Check Verification Status",
    "btn.renew": "Renew Teacher Access",
    "btn.help": "Help",
    "btn.confirm": "Confirm and Submit",
    "btn.cancel": "Cancel",
    "btn.back": "Back",
    "btn.back_list": "Back to list",
    "btn.prev": "◀ Previous",
    "btn.next": "Next ▶",
    "btn.review": "Review {id}",
    "btn.pending": "Pending Requests",
    "btn.teachers": "Teachers",
    "btn.stats": "Statistics",
    "btn.approve_teacher": "Approve Teacher",
    "btn.reject_request": "Reject Request",
    "btn.approve_renewal": "Approve Renewal",
    "btn.reject_renewal": "Reject Renewal",
    "btn.revoke": "Revoke Teacher Access",
    "btn.revoke_yes": "Yes, revoke access",

    # ---- statuses
    "st.PENDING": "PENDING",
    "st.APPROVED": "APPROVED",
    "st.REJECTED": "REJECTED",
    "st.EXPIRED": "EXPIRED",
    "st.REVOKED": "REVOKED",
    "st.NONE": "NONE",

    # ---- request card (shown to the administrator)
    "card.title_verification": "<b>Teacher Verification Request</b>",
    "card.title_renewal": "<b>Renewal Request</b>",
    "card.full_name": "<b>Full name:</b> {v}",
    "card.school": "<b>School:</b> {v}",
    "card.tg_id": "<b>Telegram user ID:</b> <code>{v}</code>",
    "card.username": "<b>Username:</b> @{v}",
    "card.info": "<b>Verification info:</b> {v}",
    "card.req_id": "<b>Request ID:</b> <code>{v}</code>",
    "card.submitted": "<b>Submitted:</b> {v}",
    "card.status": "<b>Status:</b> {v}",

    # ---- /status
    "us.approved": "<b>Status: APPROVED</b>\nYour teacher access is active until <b>{date}</b> ({days} days left).",
    "us.expired": "<b>Status: EXPIRED</b>\nYour teacher access expired on {date}. Use Renew Teacher Access to request a new key.",
    "us.revoked": "<b>Status: REVOKED</b>\nYour teacher access has been revoked. Please contact the administrator.",
    "us.pending_verification": "<b>Status: PENDING</b>\nYour verification request (<code>{id}</code>) is waiting for administrator approval.",
    "us.pending_renewal": "<b>Status: PENDING</b>\nYour renewal request (<code>{id}</code>) is waiting for administrator approval.",
    "us.rejected": "<b>Status: REJECTED</b>\nYour last request was rejected. You may submit a new request after 24 hours.",
    "us.none": "<b>Status: NONE</b>\nYou have no verification request yet. Use Request Teacher Access to start.",

    # ---- request flow
    "req.step1": "Step 1 of 3 — Please send your <b>full name</b>.\n\nSend /cancel to stop at any time.",
    "req.step2": "Step 2 of 3 — Please send your <b>school name</b>.",
    "req.step3": (
        "Step 3 of 3 — Please send your <b>teacher identification information</b> "
        "(for example your teacher/employee ID or official school email).\n\n"
        "Do not send passwords or photos."
    ),
    "req.confirm": (
        "<b>Please confirm your information</b>\n\n"
        "<b>Full name:</b> {full_name}\n"
        "<b>School:</b> {school}\n"
        "<b>Teacher information:</b> {teacher_info}"
    ),
    "req.already_active": "You are already a verified teacher. Use /status to see your expiry date.",
    "req.already_expired": "You are already a verified teacher. Use /renew to request a new key.",
    "req.revoked": "Your teacher access was revoked. Please contact the administrator.",
    "req.pending": "You already have a request waiting for administrator approval. Use /status to check it.",
    "req.answer_prompt": "Please answer the question, or send /cancel to stop.",
    "req.text_only": "Please send your answer as plain text, or /cancel to stop.",
    "req.cancelled": "Cancelled. Nothing was submitted.",
    "req.nothing_to_cancel": "Nothing to cancel.",
    "req.stale": "This confirmation is no longer active. Use /request to start again.",
    "req.session_expired": "Your session expired. Please start again with /request.",
    "field.full_name": "full name",
    "field.school": "school name",
    "field.teacher_info": "teacher identification information",
    "val.too_short": "The {field} is too short (minimum {min} characters). Please try again.",
    "val.too_long": "The {field} is too long (maximum {max} characters). Please try again.",
    "val.bad_type": "Please send the {field} as plain text.",
    "val.no_alnum": "The {field} must contain letters or digits. Please try again.",

    # ---- renewal
    "renew.not_teacher": "You are not an approved teacher yet. Use Request Teacher Access first.",
    "renew.too_early": (
        "Your access is active until <b>{date}</b> ({days} days left). "
        "You can renew during the last {window} days."
    ),
    "renew.submitted": "Your renewal request has been submitted. Please wait for administrator approval.",

    # ---- errors from the service (by error code)
    "err.generic": "Something went wrong. Please try again later.",
    "err.bad_request": "The information you sent is not valid. Please check it and try again.",
    "err.duplicate_pending": "You already have a request waiting for administrator approval.",
    "err.already_teacher": "You are already a verified teacher.",
    "err.revoked": "Your teacher access was revoked. Please contact the administrator.",
    "err.cooldown": "Please wait before submitting a new request.",
    "err.not_a_teacher": "You are not an approved teacher.",
    "err.forbidden": "You are not authorized to do this.",
    "err.not_found": "Not found.",
    "err.user_mismatch": "The Telegram user does not match the original request.",
    "err.bad_state": "This action is not possible in the current state.",
    "err.too_large": "The request is too large.",
    "err.rate_limited": "Too many attempts. Please try again later.",
    "err.unreachable": "The verification service is temporarily unavailable. Please try again shortly.",
    "err.service": "The service is not available right now. Please contact the administrator.",
    "err.internal": "Internal error. Please try again later.",
    "err.bad_response": "The verification service is not set up correctly. Please contact the administrator.",
    "ops.worker_failed": "⚠️ The bot is running, but the Worker check failed:\n<code>{detail}</code>",

    # ---- admin panel
    "adm.title": "<b>ENM11 Administration</b>",
    "adm.pending_none": "No pending requests.",
    "adm.pending_header": "<b>Pending requests</b> ({first}–{last} of {total})",
    "adm.pending_line": "• <code>{id}</code> — {name} ({tag})",
    "tag.new": "New",
    "tag.renewal": "Renewal",
    "adm.teachers_header": "<b>Teachers</b> ({first}–{last} of {total})",
    "adm.teachers_none": "No teachers yet.",
    "adm.teacher_row": "• {name} — {school}\n   {status} · expires {date}",
    "adm.teacher_detail": (
        "<b>{name}</b>\n"
        "School: {school}\n"
        "Telegram ID: <code>{tg}</code>\n"
        "Status: <b>{status}</b>\n"
        "Key issued: {issued} · expires: {expires}\n"
        "Key used in app: {used}\n"
        "Renewals: {renewals}"
    ),
    "adm.revoke_confirm": "<b>Revoke this teacher's access? Their key will stop working immediately.</b>",
    "adm.already_revoked": "Already revoked.",
    "adm.revoke_usage": "Usage: <code>/revoke &lt;telegram_user_id&gt;</code>",
    "adm.revoked_done": "Teacher <code>{tg}</code> revoked. Their key no longer works.",
    "adm.revoked_already": "Teacher access was already revoked.",
    "adm.stats": (
        "<b>ENM11 teacher statistics</b>\n\n"
        "Pending requests: <b>{pending}</b>\n"
        "Teachers total: <b>{total}</b>\n"
        "Active: {active} (expiring within 7 days: {expiring})\n"
        "Expired: {expired}\n"
        "Revoked: {revoked}"
    ),
    "adm.loading": "Loading…",

    # ---- decision results (footers on the admin card, and pop-up alerts)
    "foot.already_processed": "ℹ️ Already processed ({status}). No action taken.",
    "foot.rejected": "❌ Rejected. The teacher has been notified.",
    "foot.delivery_rb_failed": "⚠️ Delivery failed AND rollback failed. Check the Worker before retrying.",
    "foot.delivery_failed": (
        "⚠️ The key could not be delivered (the teacher may have blocked the bot). "
        "The key was revoked and the request is PENDING again."
    ),
    "foot.approved": "✅ Approved. Key delivered privately. Valid until {until}.",
    "alert.invalid": "Invalid request.",
    "alert.already": "Already processed.",
    "alert.rejected": "Rejected.",
    "alert.delivery_failed": "Delivery failed — nothing was issued.",
    "alert.approved": "Approved. Key sent.",
    "alert.revoked": "Revoked.",

    # ---- messages sent to a teacher
    "notify.rejected_verification": "Your teacher verification request was not approved. You may submit a new request after 24 hours.",
    "notify.rejected_renewal": "Your teacher renewal request was not approved.",
    "notify.revoked": "Your ENM11 teacher access has been revoked by the administrator.",
    "key.approved": (
        "<b>Your teacher access has been approved.</b>\n\n"
        "Your personal ENM11 teacher key:\n"
        "<code>{key}</code>\n\n"
        "Valid until: <b>{until}</b> (30 days)\n"
        "The key can be used once. Enter it in the ENM11 app to register.\n\n"
        "Keep it private and delete this message after use."
    ),
    "key.renewed": (
        "<b>Your teacher access has been renewed.</b>\n\n"
        "Your new personal ENM11 teacher key:\n"
        "<code>{key}</code>\n\n"
        "Valid until: <b>{until}</b> (30 days)\n"
        "The key can be used once. Enter it in the ENM11 app to register.\n"
        "Your previous key has been replaced and no longer works.\n\n"
        "Keep it private and delete this message after use."
    ),
}
