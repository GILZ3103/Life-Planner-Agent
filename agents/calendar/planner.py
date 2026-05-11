"""
agents/calendar/planner.py — reviews calendar events, detects conflicts, sends plan summary.
Reads context_store["calendar_events"]. Writes context_store["schedule_recommendations"].
Sends Telegram summary. Saves plan to outputs/briefings/.
"""

import asyncio
import os
from datetime import datetime

from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
from skills.decision_engine import decide
import config


def _format_plan(events: list[dict], conflicts: list[dict], resolutions: list[dict]) -> str:
    date_str = datetime.now().strftime("%A, %d %B %Y")
    lines = [
        f"📅 Calendar Plan — {date_str}",
        "─" * 35,
        "",
        f"Meetings today: {len(events)}",
        "",
    ]

    if events:
        lines.append("Schedule:")
        for e in events:
            lines.append(f"  • {e.get('start_time', '?')}–{e.get('end_time', '?')} — {e.get('title', '(no title)')}")
        lines.append("")

    if not conflicts:
        lines.append("✅ No scheduling conflicts detected.")
    else:
        lines.append(f"⚠️ {len(conflicts)} conflict(s) found:")
        for i, c in enumerate(conflicts):
            lines.append(f"  [{c['type']}] {c['detail']}")
            if i < len(resolutions):
                suggestion = resolutions[i].get("result", {})
                if isinstance(suggestion, dict):
                    lines.append(f"  → {suggestion.get('suggestion', 'No suggestion')}")

    lines += ["", "Run /prep <meeting name> for a pre-meeting briefing."]
    return "\n".join(lines)


async def run() -> None:
    log_session("planner", "started")
    try:
        async with asyncio.timeout(config.AGENT_TIMEOUT_SECONDS):
            events = await context_store.get("calendar_events", [])

            # Detect conflicts via decision_engine (rules path)
            decision = await decide("planner", {"events": events})
            conflicts = decision["result"] or []

            # Get AI resolution suggestion for each conflict (AI path)
            resolutions = []
            for conflict in conflicts:
                res = await decide("planner", {"conflict": conflict})
                resolutions.append(res)

            recommendations = {
                "events": events,
                "conflicts": conflicts,
                "resolutions": resolutions,
                "generated_at": datetime.now().isoformat(),
            }
            await context_store.set("schedule_recommendations", recommendations)

            summary = _format_plan(events, conflicts, resolutions)

            os.makedirs("outputs/briefings", exist_ok=True)
            date_tag = datetime.now().strftime("%Y-%m-%d")
            filepath = f"outputs/briefings/plan_{date_tag}.txt"
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(summary)

            await send_message(summary)
            log_session("planner", "completed",
                        f"{len(events)} events, {len(conflicts)} conflicts, saved to {filepath}")

    except TimeoutError:
        msg = "⚠️ Planner agent timed out."
        log_error("planner", msg)
        await send_message(msg)
        raise
    except Exception as e:
        log_error("planner", e)
        await send_message(f"⚠️ Planner failed: {e}")
        raise
