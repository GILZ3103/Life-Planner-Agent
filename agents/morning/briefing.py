"""
agents/morning/briefing.py — builds and sends the morning brief.
Reads from context_store. Sends brief to Telegram. Saves to outputs/briefings/.
"""

from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message

def _format_brief(emails: list, events: list) -> str:
    date_str = datetime.now().strftime("%A, %d %B %Y")

    # Calendar section
    if events:
        cal_lines = "\n".join(
            f"  • {e['start_time']}–{e['end_time']} — {e['title']}"
            for e in events
        )
    else:
        cal_lines = "  No events today."

    # Email section
    if emails:
        email_lines = "\n".join(
            f"  • {e['sender']}: {e['subject']}"
            for e in emails[:10]  # cap at 10 in brief
        )
    else:
        email_lines = "  No unread emails."

    brief = (
        f"🌅 Morning Brief — {date_str}\n"
        f"{'─' * 35}\n\n"
        f"📅 Today's Calendar ({len(events)} event{'s' if len(events) != 1 else ''}):\n"
        f"{cal_lines}\n\n"
        f"📧 Unread Emails ({len(emails)}):\n"
        f"{email_lines}\n\n"
        f"Have a great day! 💪"
    )
    return brief


async def run() -> None:
    log_session("briefing", "started")
    try:
        emails = await context_store.get("raw_emails", [])
        events = await context_store.get("calendar_events", [])

        brief = _format_brief(emails, events)

        # Save to file
        date_tag = datetime.now().strftime("%Y-%m-%d")
        filepath = f"outputs/briefings/brief_{date_tag}.txt"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(brief)

        # Send to Telegram
        await send_message(brief)

        log_session("briefing", "completed", f"saved to {filepath}")
    except Exception as e:
        log_error("briefing", e)
        raise
