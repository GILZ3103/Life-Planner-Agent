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


async def _midday_email_trigger() -> None:
    log_session("scheduler", "midday email trigger fired")
    from core.orchestrator import run_email_pipeline
    try:
        await run_email_pipeline()
    except Exception as e:
        log_error("scheduler", e, "midday email pipeline failed")
        from core.telegram_bot import send_message
        await send_message(f"⚠️ Scheduled midday email pipeline failed: {e}")


async def _afternoon_email_trigger() -> None:
    log_session("scheduler", "afternoon email trigger fired")
    from core.orchestrator import run_afternoon_email_pipeline
    try:
        await run_afternoon_email_pipeline()
    except Exception as e:
        log_error("scheduler", e, "afternoon email pipeline failed")
        from core.telegram_bot import send_message
        await send_message(f"⚠️ Scheduled afternoon email pipeline failed: {e}")


async def _urgent_check_trigger() -> None:
    log_session("scheduler", "urgent check trigger fired")
    from core.orchestrator import run_urgent_email_check
    try:
        await run_urgent_email_check()
    except Exception as e:
        log_error("scheduler", e, "urgent check failed")
        from core.telegram_bot import send_message
        await send_message(f"⚠️ Urgent email check failed: {e}")


def build_scheduler() -> AsyncIOScheduler:
    global _scheduler
    tz = pytz.timezone(config.TIMEZONE)
    morning_h, morning_m   = config.MORNING_BRIEF_TIME.split(":")
    midday_h,  midday_m    = config.MIDDAY_EMAIL_TIME.split(":")
    afternoon_h, afternoon_m = config.AFTERNOON_EMAIL_TIME.split(":")

    _scheduler = AsyncIOScheduler(timezone=tz)
    _scheduler.add_job(_morning_trigger,       "cron",     hour=int(morning_h),   minute=int(morning_m),   id="morning_brief")
    _scheduler.add_job(_midday_email_trigger,  "cron",     hour=int(midday_h),    minute=int(midday_m),    id="midday_email")
    _scheduler.add_job(_afternoon_email_trigger,"cron",    hour=int(afternoon_h), minute=int(afternoon_m), id="afternoon_email")
    _scheduler.add_job(_urgent_check_trigger,  "interval", minutes=config.EMAIL_CHECK_INTERVAL_MIN,        id="urgent_check")

    log_session("scheduler", "built",
        f"morning={config.MORNING_BRIEF_TIME} "
        f"midday={config.MIDDAY_EMAIL_TIME} "
        f"afternoon={config.AFTERNOON_EMAIL_TIME} "
        f"urgent=every {config.EMAIL_CHECK_INTERVAL_MIN}min "
        f"tz={config.TIMEZONE}"
    )
    return _scheduler


def start_scheduler() -> None:
    if _scheduler:
        _scheduler.start()
        log_session("scheduler", "started")


def stop_scheduler() -> None:
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        log_session("scheduler", "stopped")
