"""
core/telegram_bot.py — Telegram bot interface.
Only responds to ALLOWED_USER_ID. All other users are silently ignored.
"""

import os
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.request import HTTPXRequest
from core.logger import log_session, log_error, log_telegram

_app: Application | None = None
_allowed_user_id: int | None = None


def _is_allowed(update: Update) -> bool:
    return update.effective_user and update.effective_user.id == _allowed_user_id


async def send_message(text: str) -> None:
    """Send a message to the allowed user. Called by agents to push results."""
    if _app and _allowed_user_id:
        await _app.bot.send_message(chat_id=_allowed_user_id, text=text)


# ── Handlers ──────────────────────────────────────────────────────────────────

async def _start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update):
        return
    log_telegram(update.effective_user.id, "/start")
    await update.message.reply_text(
        "👋 AutoLife Assistant is online.\nType /help to see available commands."
    )


async def _help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update):
        return
    log_telegram(update.effective_user.id, "/help")
    await update.message.reply_text(
        "📋 Available commands:\n\n"
        "── Triggers ──\n"
        "/morning           — Morning brief + email summary\n"
        "/email             — Classify emails + create drafts\n\n"
        "── Research ──\n"
        "/research <topic>  — Deep-dive research + critique\n\n"
        "── Approvals ──\n"
        "/approve <id>      — Approve a pending draft\n"
        "/reject <id>       — Reject and delete a pending draft\n\n"
        "── System ──\n"
        "/status            — Check system status\n"
        "/help              — Show this message"
    )


async def _status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update):
        return
    log_telegram(update.effective_user.id, "/status")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    await update.message.reply_text(f"✅ System running\n🕐 {now}")


async def _morning(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update):
        return
    log_telegram(update.effective_user.id, "/morning")
    await update.message.reply_text("🌅 Starting morning pipeline...")
    from core.orchestrator import run_morning_pipeline
    try:
        await run_morning_pipeline()
    except Exception as e:
        log_error("telegram_bot", e, "morning pipeline failed")
        await update.message.reply_text(f"⚠️ Morning pipeline failed: {e}")


async def _email(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update):
        return
    log_telegram(update.effective_user.id, "/email")
    await update.message.reply_text("📧 Starting email pipeline...")
    from core.orchestrator import run_email_pipeline
    try:
        await run_email_pipeline()
    except Exception as e:
        log_error("telegram_bot", e, "email pipeline failed")
        await update.message.reply_text(f"⚠️ Email pipeline failed: {e}")


async def _research(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update):
        return
    log_telegram(update.effective_user.id, f"/research {context.args}")
    if not context.args:
        await update.message.reply_text("Usage: /research <topic>")
        return
    topic = " ".join(context.args)
    await update.message.reply_text(f"🔍 Researching: {topic}")
    from core import context_store
    from core.orchestrator import run_research_pipeline
    try:
        await context_store.set("research_topic", topic)
        await run_research_pipeline()
    except Exception as e:
        log_error("telegram_bot", e, "research pipeline failed")
        await update.message.reply_text(f"⚠️ Research failed: {e}")


async def _approve(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update):
        return
    log_telegram(update.effective_user.id, f"/approve {context.args}")
    if not context.args:
        await update.message.reply_text("Usage: /approve <draft_id>")
        return
    draft_id = context.args[0]
    from core import context_store
    pending_drafts = await context_store.get("pending_drafts", {})
    if draft_id not in pending_drafts:
        await update.message.reply_text(f"⚠️ Draft '{draft_id}' not found.")
        return
    pending_drafts[draft_id]["status"] = "approved"
    await context_store.set("pending_drafts", pending_drafts)
    await update.message.reply_text(
        f"✅ Draft approved — {draft_id}\n"
        f"Will send when Gmail MCP is connected."
    )


async def _reject(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update):
        return
    log_telegram(update.effective_user.id, f"/reject {context.args}")
    if not context.args:
        await update.message.reply_text("Usage: /reject <draft_id>")
        return
    draft_id = context.args[0]
    from core import context_store
    import os
    pending_drafts = await context_store.get("pending_drafts", {})
    if draft_id not in pending_drafts:
        await update.message.reply_text(f"⚠️ Draft '{draft_id}' not found.")
        return
    draft_entry = pending_drafts.pop(draft_id)
    draft_file = draft_entry.get("draft_file", "")
    if draft_file and os.path.exists(draft_file):
        os.remove(draft_file)
    await context_store.set("pending_drafts", pending_drafts)
    await update.message.reply_text(f"🗑️ Draft rejected and deleted — {draft_id}")


# ── App builder ────────────────────────────────────────────────────────────────

def build_app(token: str, allowed_user_id: int) -> Application:
    global _app, _allowed_user_id
    _allowed_user_id = allowed_user_id
    request = HTTPXRequest(connect_timeout=30, read_timeout=30, write_timeout=30)
    _app = Application.builder().token(token).request(request).build()
    _app.add_handler(CommandHandler("start",   _start))
    _app.add_handler(CommandHandler("help",    _help))
    _app.add_handler(CommandHandler("status",  _status))
    _app.add_handler(CommandHandler("morning",  _morning))
    _app.add_handler(CommandHandler("email",    _email))
    _app.add_handler(CommandHandler("research", _research))
    _app.add_handler(CommandHandler("approve",  _approve))
    _app.add_handler(CommandHandler("reject",   _reject))
    log_session("telegram_bot", "built", f"allowed_user={allowed_user_id}")
    return _app
