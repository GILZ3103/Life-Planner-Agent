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
        "/morning — Run morning pipeline (brief + email summary)\n"
        "/status  — Check system status\n"
        "/help    — Show this message"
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


# ── App builder ────────────────────────────────────────────────────────────────

def build_app(token: str, allowed_user_id: int) -> Application:
    global _app, _allowed_user_id
    _allowed_user_id = allowed_user_id
    request = HTTPXRequest(connect_timeout=30, read_timeout=30, write_timeout=30)
    _app = Application.builder().token(token).request(request).build()
    _app.add_handler(CommandHandler("start",   _start))
    _app.add_handler(CommandHandler("help",    _help))
    _app.add_handler(CommandHandler("status",  _status))
    _app.add_handler(CommandHandler("morning", _morning))
    log_session("telegram_bot", "built", f"allowed_user={allowed_user_id}")
    return _app
