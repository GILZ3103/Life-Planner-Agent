"""
core/orchestrator.py — routes intent to agents and enforces timeouts.
Agents are NEVER called directly by each other — only by the orchestrator.
"""

import asyncio
from core.logger import log_session, log_error
import config


async def _run_with_timeout(agent_name: str, coro) -> None:
    """Wrap an agent coroutine with a timeout. On timeout, log and notify Telegram."""
    try:
        await asyncio.wait_for(coro, timeout=config.AGENT_TIMEOUT_SECONDS)
    except asyncio.TimeoutError:
        msg = f"⚠️ {agent_name} timed out after {config.AGENT_TIMEOUT_SECONDS}s"
        log_error("orchestrator", "TimeoutError", msg)
        from core.telegram_bot import send_message
        await send_message(msg)
    except Exception as e:
        msg = f"⚠️ {agent_name} failed: {e}"
        log_error("orchestrator", e, agent_name)
        from core.telegram_bot import send_message
        await send_message(msg)


async def run_morning_pipeline() -> None:
    """
    Morning pipeline: Scout → Briefing
    Agents run sequentially. Data passed via context_store only.
    """
    log_session("orchestrator", "morning pipeline started")

    from agents.morning.scout import run as scout_run
    from agents.morning.briefing import run as briefing_run

    await _run_with_timeout("Scout", scout_run())
    await _run_with_timeout("Briefing", briefing_run())

    log_session("orchestrator", "morning pipeline completed")
