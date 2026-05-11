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


async def run_email_pipeline() -> None:
    """Scout → Classifier → Draft. Used by /email command and midday trigger."""
    log_session("orchestrator", "email pipeline started")

    from agents.morning.scout import run as scout_run
    from agents.email.classifier import run as classifier_run
    from agents.email.draft import run as draft_run

    await _run_with_timeout("Scout", scout_run())
    await _run_with_timeout("Classifier", classifier_run())
    await _run_with_timeout("Draft", draft_run())

    log_session("orchestrator", "email pipeline completed")


async def run_afternoon_email_pipeline() -> None:
    """Scout → Classifier → Followup. Used by afternoon trigger."""
    log_session("orchestrator", "afternoon email pipeline started")

    from agents.morning.scout import run as scout_run
    from agents.email.classifier import run as classifier_run
    from agents.email.followup import run as followup_run

    await _run_with_timeout("Scout", scout_run())
    await _run_with_timeout("Classifier", classifier_run())
    await _run_with_timeout("Followup", followup_run())

    log_session("orchestrator", "afternoon email pipeline completed")


async def run_urgent_email_check() -> None:
    """Scout → Classifier → alert if urgent found. No drafts. Used by 30-min trigger."""
    log_session("orchestrator", "urgent check started")

    from agents.morning.scout import run as scout_run
    from agents.email.classifier import run as classifier_run
    from core import context_store
    from core.telegram_bot import send_message

    await _run_with_timeout("Scout", scout_run())
    await _run_with_timeout("Classifier", classifier_run())

    classified = await context_store.get("classified_emails", [])
    urgent = [e for e in classified if e.get("category") == "urgent"]
    if urgent:
        lines = "\n".join(
            f"  🔴 {e.get('subject', '(no subject)')} — {e.get('sender', '')}"
            for e in urgent
        )
        await send_message(f"🚨 Urgent emails detected:\n{lines}\n\nRun /email to create drafts.")

    log_session("orchestrator", "urgent check completed", f"{len(urgent)} urgent")


async def run_research_pipeline() -> None:
    """Research → Critic. Topic must be set in context_store['research_topic'] before calling."""
    log_session("orchestrator", "research pipeline started")

    from agents.research.research import run as research_run
    from agents.research.critic import run as critic_run

    await _run_with_timeout("Research", research_run())
    await _run_with_timeout("Critic", critic_run())

    log_session("orchestrator", "research pipeline completed")
