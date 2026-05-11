"""
agents/calendar/meeting_prep.py — builds a one-page briefing before a meeting.
Reads context_store["meeting_name"] and context_store["calendar_events"].
Pulls related Gmail threads. Sends brief to Telegram. Saves to outputs/briefings/.
"""

import asyncio
import os
from datetime import datetime

from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
from tools.gmail_tool import search_emails
import config


def _find_event(events: list[dict], meeting_name: str) -> dict | None:
    """Return first event whose title contains meeting_name (case-insensitive)."""
    name_lower = meeting_name.lower()
    for e in events:
        if name_lower in (e.get("title") or "").lower():
            return e
    return None


def _format_brief(event: dict, threads: list[dict]) -> str:
    date_str = datetime.now().strftime("%A, %d %B %Y")
    title = event.get("title", "(no title)")
    start = event.get("start_time", "?")
    end = event.get("end_time", "?")
    attendees = event.get("attendees") or []
    location = event.get("location", "")

    lines = [
        f"📋 Meeting Brief — {title}",
        "─" * 35,
        f"Date: {date_str}",
        f"Time: {start}–{end}",
    ]
    if location:
        lines.append(f"Location: {location}")
    if attendees:
        lines.append(f"Attendees: {', '.join(attendees)}")

    lines += ["", "── Recent Email Threads ──"]
    if threads:
        for t in threads[:5]:
            lines.append(f"  • [{t.get('date', '')}] {t.get('sender', '')} — {t.get('subject', '')}")
            if t.get("snippet"):
                snippet = t["snippet"][:120].strip()
                lines.append(f"    {snippet}…")
    else:
        lines.append("  No recent email threads found for this meeting.")

    lines += [
        "",
        "── Drive Docs ──",
        "  (Drive search pending MCP Integration wiring)",
        "",
        "── Notes ──",
        "  Review agenda and prepare your talking points before the meeting.",
    ]
    return "\n".join(lines)


async def run() -> None:
    log_session("meeting_prep", "started")
    try:
        async with asyncio.timeout(config.AGENT_TIMEOUT_SECONDS):
            meeting_name = await context_store.get("meeting_name", "")
            events = await context_store.get("calendar_events", [])

            if not meeting_name:
                raise ValueError("meeting_name not set in context_store")

            event = _find_event(events, meeting_name)
            if not event:
                # Fall back to a stub so the brief is still useful
                event = {"title": meeting_name, "start_time": "?", "end_time": "?"}
                log_session("meeting_prep", "event not found in calendar_events, using stub")

            threads = await search_emails(meeting_name, max_results=5)

            brief = _format_brief(event, threads)

            os.makedirs("outputs/briefings", exist_ok=True)
            date_tag = datetime.now().strftime("%Y-%m-%d")
            safe_name = meeting_name.replace(" ", "_")[:40]
            filepath = f"outputs/briefings/meeting_{safe_name}_{date_tag}.txt"
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(brief)

            await context_store.set("meeting_brief", brief)
            await send_message(brief)
            log_session("meeting_prep", "completed",
                        f"meeting={meeting_name!r} threads={len(threads)} saved={filepath}")

    except TimeoutError:
        msg = "⚠️ Meeting prep agent timed out."
        log_error("meeting_prep", msg)
        await send_message(msg)
        raise
    except Exception as e:
        log_error("meeting_prep", e)
        await send_message(f"⚠️ Meeting prep failed: {e}")
        raise
