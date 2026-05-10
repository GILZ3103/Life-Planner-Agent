"""
agents/email/followup.py — scans sent emails and drafts follow-ups for unanswered threads.
Never auto-sends. All follow-ups require /approve via Telegram.
"""

from datetime import datetime, timedelta
from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
from tools import gmail_tool
from skills.rules import email_rules
import config


def _is_followup_needed(sent_email: dict) -> bool:
    sender = (sent_email.get("sender") or "").lower()
    is_vip = any(vip in sender for vip in email_rules.VIP_SENDERS)
    threshold_days = (
        config.VIP_FOLLOWUP_THRESHOLD_DAYS if is_vip
        else config.FOLLOWUP_THRESHOLD_DAYS
    )
    date_str = sent_email.get("date", "")
    try:
        sent_date = datetime.strptime(date_str[:10], "%Y-%m-%d")
    except ValueError:
        return False
    return datetime.now() - sent_date >= timedelta(days=threshold_days)


def _build_followup_text(sent_email: dict) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return (
        f"Subject: Re: {sent_email.get('subject', '')} [Follow-up]\n"
        f"To: {sent_email.get('sender', '')}\n"
        f"Date: {now}\n"
        f"---\n\n"
        f"Hi,\n\n"
        f"I wanted to follow up on my previous email regarding "
        f"\"{sent_email.get('subject', '')}\".\n\n"
        f"Please let me know if you have had a chance to review it.\n\n"
        f"Best regards,\n"
        f"[Your name]\n\n"
        f"---\n"
        f"FOLLOW-UP DRAFT — Pending approval.\n"
        f"Originally sent: {sent_email.get('date', '')}\n"
        f"Original snippet: {sent_email.get('snippet', '')}"
    )


def _format_followup_notification(sent_email: dict, preview: str) -> str:
    email_id = sent_email.get("id", "")
    return (
        f"🔁 Follow-up draft ready\n"
        f"{'─' * 30}\n"
        f"📌 Subject: {sent_email.get('subject', '')} [Follow-up]\n"
        f"👤 To: {sent_email.get('sender', '')}\n"
        f"🆔 ID: {email_id}\n"
        f"📅 Originally sent: {sent_email.get('date', '')}\n\n"
        f"Preview:\n\"{preview}...\"\n\n"
        f"To approve: /approve {email_id}\n"
        f"To reject:  /reject {email_id}"
    )


async def run() -> None:
    log_session("followup", "started")
    try:
        sent_emails = await gmail_tool.search_emails("in:sent")
        pending_drafts = await context_store.get("pending_drafts", {})

        created = 0
        for sent_email in sent_emails:
            if not _is_followup_needed(sent_email):
                continue
            email_id = sent_email["id"]
            followup_text = _build_followup_text(sent_email)
            filepath = f"outputs/drafts/followup_{email_id}.txt"

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(followup_text)

            pending_drafts[email_id] = {
                "email_id": email_id,
                "subject": sent_email.get("subject", "") + " [Follow-up]",
                "sender": sent_email.get("sender", ""),
                "draft_file": filepath,
                "status": "pending",
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": "followup",
            }

            preview = followup_text[:150].strip()
            await send_message(_format_followup_notification(sent_email, preview))
            created += 1

        await context_store.set("pending_drafts", pending_drafts)
        log_session("followup", "completed", f"{created} follow-ups created")
    except Exception as e:
        log_error("followup", e)
        raise
