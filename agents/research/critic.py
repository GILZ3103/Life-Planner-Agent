"""
agents/research/critic.py — reviews research notes and appends a critique.
Reads research_notes from context_store. Sends final report to Telegram.
Always runs AFTER research.py — never in parallel.
"""

import os
from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
from tools import drive_tool


_CRITIQUE_PLACEHOLDER = """\
---
## Critic Review

### Gaps Identified
- AI critique not yet implemented. Placeholder critique only.

### Unsupported Claims (if any)
- Unable to evaluate without AI.

### Suggested Follow-up Questions
1. What are the most recent developments on this topic?
2. What are the opposing viewpoints?
"""


def _format_telegram_preview(notes: str, topic: str) -> str:
    lines = [
        f"🔍 Research Complete — {topic}",
        "─" * 35,
        "",
    ]
    # Show first 800 chars of notes to avoid Telegram message size limits
    preview = notes[:800]
    if len(notes) > 800:
        preview += "\n... (truncated — full report saved to outputs/research/)"
    lines.append(preview)
    lines += ["", "Run /write to draft content from this research."]
    return "\n".join(lines)


async def run() -> None:
    log_session("critic", "started")
    try:
        notes = await context_store.get("research_notes", "")
        if not notes:
            raise ValueError("research_notes not set — run research.py first")

        topic = await context_store.get("research_topic", "unknown")

        # Append critique (placeholder until AI wired)
        reviewed_notes = notes + "\n" + _CRITIQUE_PLACEHOLDER

        await context_store.set("research_notes", reviewed_notes)

        # Save full report locally to outputs/research/
        date_str = datetime.now().strftime("%Y-%m-%d")
        filename = f"report_{date_str}.txt"
        local_path = os.path.join("outputs", "research", filename)
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        with open(local_path, "w", encoding="utf-8") as f:
            f.write(reviewed_notes)

        # Also upload to Google Drive (non-fatal if credentials not yet configured)
        try:
            await drive_tool.save_file(filename, reviewed_notes, "AutoLife/research")
            log_session("critic", "drive upload ok")
        except Exception as drive_err:
            log_session("critic", "drive upload skipped", str(drive_err))

        # Send preview to Telegram
        preview = _format_telegram_preview(reviewed_notes, topic)
        await send_message(preview)

        log_session("critic", "completed", f"saved={local_path}")
    except Exception as e:
        log_error("critic", e)
        raise
