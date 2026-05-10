"""
agents/content/editor.py — polishes a content draft and sends it to Telegram.
Reads draft_content from context_store. Sends final output to Telegram.
Always runs AFTER writer.py — never in parallel.
"""

import os
from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
from tools import drive_tool
from skills.rules.content_rules import validate_length


def _polish(draft: str, fmt: str, tone: str) -> tuple[str, str]:
    """
    Apply deterministic edits to the draft.
    Returns (polished_content, editor_note).
    Placeholder until AI wired — currently validates length and trims if needed.
    """
    length_check = validate_length(draft, fmt)
    editor_note = "no structural changes (AI polish not yet implemented)"

    if not length_check["ok"] and len(draft) > length_check["max"]:
        draft = draft[: length_check["max"]]
        editor_note = f"trimmed to {length_check['max']} chars for {fmt}"

    return draft, editor_note


def _format_telegram_output(content: str, fmt: str, date_str: str) -> str:
    lines = [
        f"✍️ Content Draft — {fmt.upper()} — {date_str}",
        "─" * 35,
        "",
        content,
        "",
        "Reply /approve to send, /reject to discard.",
    ]
    return "\n".join(lines)


async def run() -> None:
    log_session("editor", "started")
    try:
        draft = await context_store.get("draft_content", "")
        if not draft:
            raise ValueError("draft_content not set — run writer.py first")

        fmt  = await context_store.get("content_format", "linkedin")
        tone = await context_store.get("content_tone", "professional-casual")

        polished, editor_note = _polish(draft, fmt, tone)

        date_str = datetime.now().strftime("%Y-%m-%d")
        filename = f"draft_{date_str}.txt"

        # Build final output with header
        final_content = (
            f"[FINAL DRAFT — {fmt.upper()} — {date_str}]\n\n"
            f"{polished}\n\n"
            f"---\nEditor notes: {editor_note}"
        )

        # Save locally to outputs/content/
        local_path = os.path.join("outputs", "content", filename)
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        with open(local_path, "w", encoding="utf-8") as f:
            f.write(final_content)

        # Also upload to Google Drive (non-fatal if credentials not yet configured)
        try:
            await drive_tool.save_file(filename, final_content, "AutoLife/content")
            log_session("editor", "drive upload ok")
        except Exception as drive_err:
            log_session("editor", "drive upload skipped", str(drive_err))

        # Update session_outputs for EOD summariser
        session_outputs = await context_store.get("session_outputs", [])
        session_outputs.append({"type": "content_draft", "path": local_path, "format": fmt})
        await context_store.set("session_outputs", session_outputs)

        # Send final draft to Telegram
        telegram_msg = _format_telegram_output(polished, fmt, date_str)
        await send_message(telegram_msg)

        log_session("editor", "completed", f"saved={local_path}")
    except Exception as e:
        log_error("editor", e)
        raise
