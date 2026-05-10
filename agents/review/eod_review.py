"""
agents/review/eod_review.py — end-of-day review agent.
Reads all session outputs from context_store, builds a structured report,
saves to outputs/briefings/eod_YYYY-MM-DD.txt, writes context_store["eod_report"].
"""

import os
from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message


def _build_email_section(emails: list, drafts) -> list[str]:
    lines = ["EMAILS", "─" * 20]
    if emails:
        counts = {"urgent": 0, "reply_needed": 0, "fyi": 0, "newsletter": 0}
        for e in emails:
            cat = e.get("category", "fyi")
            if cat in counts:
                counts[cat] += 1
        lines.append(f"  Total classified: {len(emails)}")
        lines.append(f"  🔴 Urgent: {counts['urgent']}")
        lines.append(f"  🟡 Reply needed: {counts['reply_needed']}")
        lines.append(f"  🔵 FYI: {counts['fyi']}")
        lines.append(f"  ⚫ Newsletter: {counts['newsletter']}")
        urgent_items = [e for e in emails if e.get("category") == "urgent"]
        if urgent_items:
            lines.append("  Urgent items:")
            for e in urgent_items:
                lines.append(f"    - {e.get('subject', '(no subject)')} from {e.get('sender', '')}")
    else:
        lines.append("  No emails classified today.")

    if isinstance(drafts, dict):
        pending = len(drafts)
    elif isinstance(drafts, list):
        pending = len(drafts)
    else:
        pending = 0
    lines.append(f"\n  Pending drafts: {pending} awaiting /approve")
    return lines


def _build_calendar_section(cal_events: list, cal_plan: dict) -> list[str]:
    lines = ["CALENDAR", "─" * 20]
    if cal_events:
        lines.append(f"  Events today: {len(cal_events)}")
        for ev in cal_events[:5]:
            title = ev.get("title") or ev.get("summary", "(untitled)")
            start = ev.get("start_time") or ev.get("start", "")
            lines.append(f"    - {title} at {start}")
        if len(cal_events) > 5:
            lines.append(f"    ... and {len(cal_events) - 5} more")
    else:
        lines.append("  No calendar events found.")
    plan_status = "available" if cal_plan else "not run"
    lines.append(f"  Calendar plan: {plan_status}")
    return lines


def _build_research_section(research) -> list[str]:
    lines = ["RESEARCH", "─" * 20]
    if research:
        count = len(research) if isinstance(research, list) else 1
        lines.append(f"  Research notes: {count} item(s)")
    else:
        lines.append("  No research completed today.")
    return lines


def _build_content_section(draft_content: str) -> list[str]:
    lines = ["CONTENT", "─" * 20]
    if draft_content:
        lines.append("  Content draft: ready for review")
        preview = str(draft_content)[:100].replace("\n", " ")
        lines.append(f"  Preview: {preview}...")
    else:
        lines.append("  No content drafted today.")
    return lines


def _build_web_section(web_log) -> list[str]:
    lines = ["WEB ACTIONS", "─" * 20]
    if web_log:
        count = len(web_log) if isinstance(web_log, list) else 1
        lines.append(f"  Actions taken: {count}")
        if isinstance(web_log, list):
            for action in web_log[:3]:
                label = action.get("action") or str(action)[:60] if isinstance(action, dict) else str(action)[:60]
                lines.append(f"    - {label}")
    else:
        lines.append("  No web actions taken today.")
    return lines


def _build_report(
    date_str: str,
    emails: list,
    drafts,
    cal_events: list,
    cal_plan: dict,
    research,
    draft_content: str,
    web_log,
) -> str:
    header = [
        f"END OF DAY REVIEW — {date_str}",
        "=" * 40,
        "",
    ]
    sections = (
        _build_email_section(emails, drafts)
        + [""]
        + _build_calendar_section(cal_events, cal_plan)
        + [""]
        + _build_research_section(research)
        + [""]
        + _build_content_section(draft_content)
        + [""]
        + _build_web_section(web_log)
        + [""]
        + ["─" * 40, f"Report generated at {datetime.now().strftime('%H:%M')}"]
    )
    return "\n".join(header + sections)


async def run() -> None:
    log_session("eod_review", "started")
    try:
        emails        = await context_store.get("classified_emails", [])
        drafts        = await context_store.get("pending_drafts", {})
        cal_events    = await context_store.get("calendar_events", [])
        cal_plan      = await context_store.get("calendar_plan", {})
        research      = await context_store.get("research_notes", [])
        draft_content = await context_store.get("draft_content", "")
        web_log       = await context_store.get("web_action_log", [])

        date_str = datetime.now().strftime("%Y-%m-%d")
        report   = _build_report(date_str, emails, drafts, cal_events, cal_plan,
                                  research, draft_content, web_log)

        os.makedirs("outputs/briefings", exist_ok=True)
        filepath = f"outputs/briefings/eod_{date_str}.txt"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)

        await context_store.set("eod_report", report)
        await send_message("📋 EOD review complete. Run /digest for the daily summary.")

        log_session("eod_review", "completed", f"saved to {filepath}")
    except Exception as e:
        log_error("eod_review", e)
        raise
