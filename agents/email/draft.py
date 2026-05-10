"""
agents/email/draft.py — creates template draft replies for reply_needed emails.
Never auto-sends. Every draft requires /approve via Telegram before sending.
"""

from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
import config


def _build_draft_text(email: dict) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return (
        f"Subject: Re: {email.get('subject', '')}\n"
        f"To: {email.get('sender', '')}\n"
        f"Date: {now}\n"
        f"---\n\n"
        f"Hi,\n\n"
        f"Thank you for your email regarding \"{email.get('subject', '')}\".\n\n"
        f"[Your reply here]\n\n"
        f"Best regards,\n"
        f"[Your name]\n\n"
        f"---\n"
        f"DRAFT — Pending approval.\n"
        f"Original snippet: {email.get('snippet', '')}"
    )


def _format_draft_notification(email: dict, preview: str) -> str:
    return (
        f"✏️ Draft ready — reply needed\n"
        f"{'─' * 30}\n"
        f"📌 Subject: {email.get('subject', '')}\n"
        f"👤 From: {email.get('sender', '')}\n"
        f"🆔 ID: {email.get('id', '')}\n\n"
        f"Preview:\n\"{preview}...\"\n\n"
        f"To approve: /approve {email.get('id', '')}\n"
        f"To reject:  /reject {email.get('id', '')}"
    )


async def run() -> None:
    log_session("draft", "started")
    try:
        classified = await context_store.get("classified_emails", [])
        reply_needed = [e for e in classified if e.get("category") == "reply_needed"]
        to_draft = reply_needed[:config.MAX_DRAFTS_PER_RUN]

        pending_drafts = await context_store.get("pending_drafts", {})

        drafted = 0
        for email in to_draft:
            email_id = email["id"]
            draft_text = _build_draft_text(email)
            filepath = f"outputs/drafts/draft_{email_id}.txt"

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(draft_text)

            pending_drafts[email_id] = {
                "email_id": email_id,
                "subject": email.get("subject", ""),
                "sender": email.get("sender", ""),
                "draft_file": filepath,
                "status": "pending",
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": "draft",
            }

            preview = draft_text[:150].strip()
            await send_message(_format_draft_notification(email, preview))
            drafted += 1

        await context_store.set("pending_drafts", pending_drafts)
        log_session("draft", "completed", f"{drafted} drafts created")
    except Exception as e:
        log_error("draft", e)
        raise
