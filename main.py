"""
main.py — Entry point for AutoLife Assistant.
Run with: python main.py

Initialises all components in one shared asyncio event loop:
  - .env loaded first
  - context_store bootstrapped from SQLite
  - scheduler starts (APScheduler)
  - Telegram bot starts (run_polling)
"""

import asyncio
import os
from dotenv import load_dotenv

# Load .env before importing anything that reads env vars
load_dotenv(override=True)

import config
from core.logger import log_session, log_error
from core import context_store
from core.scheduler import build_scheduler, start_scheduler, stop_scheduler
from core.telegram_bot import build_app


async def _startup() -> None:
    """Run all async startup tasks before the bot begins polling."""
    log_session("main", "startup", "AutoLife Assistant initialising")

    # Bootstrap context store from SQLite
    await context_store.load_from_db()
    log_session("main", "context_store", "loaded")

    # Create output directories if they don't exist
    for folder in [
        "outputs/briefings",
        "outputs/drafts",
        "outputs/research",
        "outputs/content",
        "logs",
        "memory",
    ]:
        os.makedirs(folder, exist_ok=True)

    log_session("main", "startup", "ready")


async def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    allowed_user_id_raw = os.getenv("ALLOWED_USER_ID")

    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set in .env")
    if not allowed_user_id_raw:
        raise RuntimeError("ALLOWED_USER_ID is not set in .env")

    allowed_user_id = int(allowed_user_id_raw)

    await _startup()

    # Build scheduler and start it
    build_scheduler()
    start_scheduler()

    # Build and run Telegram bot
    app = build_app(token, allowed_user_id)

    log_session("main", "bot", "starting polling")
    try:
        # `async with app:` calls app.initialize() on entry and app.shutdown() on exit.
        async with app:
            await app.start()
            await app.updater.start_polling(drop_pending_updates=True)
            log_session("main", "bot", "polling started — waiting for commands")

            # Block forever; Ctrl-C raises CancelledError which exits the context manager
            try:
                await asyncio.Event().wait()
            finally:
                log_session("main", "shutdown", "stop signal received")
                await app.updater.stop()
                await app.stop()
    finally:
        stop_scheduler()
        log_session("main", "shutdown", "complete")


if __name__ == "__main__":
    asyncio.run(main())
