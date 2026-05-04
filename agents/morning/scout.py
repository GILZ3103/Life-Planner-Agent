"""
agents/morning/scout.py — collects raw emails and calendar events.
Writes results to context_store for downstream agents.
"""

from core.logger import log_session, log_error
from core import context_store
from tools import gmail_tool, calendar_tool


async def run() -> None:
    log_session("scout", "started")
    try:
        emails = await gmail_tool.get_unread_emails()
        events = await calendar_tool.get_todays_events()

        await context_store.set("raw_emails", emails)
        await context_store.set("calendar_events", events)

        log_session("scout", "completed", f"{len(emails)} emails, {len(events)} events")
    except Exception as e:
        log_error("scout", e)
        raise
