"""
core/scheduler.py — APScheduler async scheduler for 24/7 timed triggers.
"""

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from core.logger import log_session, log_error
import config

_scheduler: AsyncIOScheduler | None = None


async def _morning_trigger() -> None:
    log_session("scheduler", "morning trigger fired")
    from core.orchestrator import run_morning_pipeline
    try:
        await run_morning_pipeline()
    except Exception as e:
        log_error("scheduler", e, "morning pipeline failed via scheduler")
        from core.telegram_bot import send_message
        await send_message(f"⚠️ Scheduled morning pipeline failed: {e}")


def build_scheduler() -> AsyncIOScheduler:
    global _scheduler
    tz = pytz.timezone(config.TIMEZONE)
    hour, minute = config.MORNING_BRIEF_TIME.split(":")

    _scheduler = AsyncIOScheduler(timezone=tz)
    _scheduler.add_job(
        _morning_trigger,
        trigger="cron",
        hour=int(hour),
        minute=int(minute),
        id="morning_brief",
    )
    log_session("scheduler", "built", f"morning at {config.MORNING_BRIEF_TIME} {config.TIMEZONE}")
    return _scheduler


def start_scheduler() -> None:
    if _scheduler:
        _scheduler.start()
        log_session("scheduler", "started")


def stop_scheduler() -> None:
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        log_session("scheduler", "stopped")
