"""
agents/review/summarizer.py — reads eod_report, sends a short Telegram digest.
Target: under 300 words. Human-readable, no raw JSON or dict dumps.
Writes context_store["daily_digest"].
"""

from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message


def _extract_line(lines: list[str], label: str) -> str:
    for line in lines:
        if label in line:
            return line.strip()
    return ""


def _format_digest(eod_report: str, date_str: str) -> str:
    lines = eod_report.splitlines()

    total_emails   = _extract_line(lines, "Total classified:")
    urgent         = _extract_line(lines, "🔴 Urgent:")
    reply_needed   = _extract_line(lines, "🟡 Reply needed:")
    pending_drafts = _extract_line(lines, "Pending drafts:")
    events_today   = _extract_line(lines, "Events today:")
    research_notes = _extract_line(lines, "Research notes:")
    content_draft  = _extract_line(lines, "Content draft:")
    web_actions    = _extract_line(lines, "Actions taken:")

    parts = [
        f"📊 Daily Digest — {date_str}",
        "─" * 28,
        "",
    ]

    if total_emails or urgent:
        parts.append("📧 Emails")
        if total_emails:   parts.append(f"  {total_emails}")
        if urgent:         parts.append(f"  {urgent}")
        if reply_needed:   parts.append(f"  {reply_needed}")
        if pending_drafts: parts.append(f"  {pending_drafts}")
        parts.append("")

    if events_today:
        parts.append("📅 Calendar")
        parts.append(f"  {events_today}")
        parts.append("")

    if research_notes:
        parts.append("🔍 Research")
        parts.append(f"  {research_notes}")
        parts.append("")

    if content_draft and "ready" in content_draft:
        parts.append("✍️ Content")
        parts.append("  Draft ready — run /approve to publish")
        parts.append("")

    if web_actions:
        parts.append("🌐 Web Actions")
        parts.append(f"  {web_actions}")
        parts.append("")

    if len(parts) <= 4:
        parts.append("Nothing to report today.")
        parts.append("")

    parts += [
        "─" * 28,
        f"Generated {datetime.now().strftime('%H:%M')} | /eod for full report",
    ]

    return "\n".join(parts)


async def run() -> None:
    log_session("summarizer", "started")
    try:
        eod      = await context_store.get("eod_report", "")
        date_str = datetime.now().strftime("%Y-%m-%d")

        if not eod:
            msg = "📊 Daily Digest — no EOD report found. Run /eod first to generate the report."
            await send_message(msg)
            await context_store.set("daily_digest", "")
            log_session("summarizer", "completed", "no eod_report found")
            return

        digest = _format_digest(eod, date_str)
        await send_message(digest)
        await context_store.set("daily_digest", digest)
        log_session("summarizer", "completed")
    except Exception as e:
        log_error("summarizer", e)
        raise
