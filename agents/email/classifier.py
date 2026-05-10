"""
agents/email/classifier.py — classifies every unread email into a category.
Reads raw_emails from context_store. Writes classified_emails. Sends Telegram summary.
"""

from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
from skills.decision_engine import decide

_EMOJI = {
    "urgent":       "🔴",
    "reply_needed": "🟡",
    "fyi":          "🔵",
    "newsletter":   "⚫",
}
_ORDER = ["urgent", "reply_needed", "fyi", "newsletter"]


def _format_summary(classified: list[dict]) -> str:
    date_str = datetime.now().strftime("%d %b %Y")
    counts = {cat: 0 for cat in _ORDER}
    for e in classified:
        cat = e.get("category") or "fyi"
        if cat in counts:
            counts[cat] += 1

    count_line = " | ".join(
        f"{_EMOJI[c]} {c.replace('_', ' ').title()}: {counts[c]}"
        for c in _ORDER
    )

    lines = [
        f"📧 Email Classification — {date_str}",
        "─" * 35,
        "",
        count_line,
        "",
    ]

    grouped = {cat: [] for cat in _ORDER}
    for e in classified:
        cat = e.get("category") or "fyi"
        if cat in grouped:
            grouped[cat].append(e)

    for cat in _ORDER:
        for e in grouped[cat]:
            emoji = _EMOJI.get(cat, "⚪")
            lines.append(f"{emoji} [{e['id']}] {e.get('subject', '(no subject)')}")
            lines.append(f"   From: {e.get('sender', '')}")

    if not any(grouped.values()):
        lines.append("No emails to classify.")

    lines.append("")
    lines.append("Run /email to create drafts for reply-needed emails.")
    return "\n".join(lines)


async def run() -> None:
    log_session("classifier", "started")
    try:
        emails = await context_store.get("raw_emails", [])
        classified = []

        for email in emails:
            decision = await decide("classifier", {"email": email})
            email_copy = dict(email)
            email_copy["category"] = decision["result"]
            email_copy["category_source"] = decision["source"]
            classified.append(email_copy)

        await context_store.set("classified_emails", classified)

        summary = _format_summary(classified)
        await send_message(summary)

        counts = {}
        for e in classified:
            cat = e.get("category") or "unknown"
            counts[cat] = counts.get(cat, 0) + 1
        log_session("classifier", "completed", str(counts))
    except Exception as e:
        log_error("classifier", e)
        raise
