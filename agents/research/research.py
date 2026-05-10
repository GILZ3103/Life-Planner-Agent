"""
agents/research/research.py — searches and synthesises notes on a topic.
Reads research_topic from context_store. Writes research_notes.
Does NOT send to Telegram — critic.py sends the final combined output.
"""

from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from tools.search_tool import search
from skills.decision_engine import decide
import config


def _synthesise(topic: str, results: list[dict]) -> str:
    date_str = datetime.now().strftime("%d %b %Y")
    lines = [
        f"## Research Notes: {topic}",
        f"Date: {date_str}",
        "",
        "### Key Facts",
    ]

    if not results:
        lines.append("- No search results available.")
    else:
        for r in results:
            lines.append(f"- {r['snippet']}")

    lines += [
        "",
        "### Key Arguments / Perspectives",
        "- (AI synthesis not yet implemented — raw search results above)",
        "",
        "### Notable Sources",
    ]
    for r in results:
        lines.append(f"- {r['title']} — {r['url']}")

    lines += [
        "",
        "### Summary",
        f"Research gathered {len(results)} result(s) for topic: {topic!r}. "
        "Full AI synthesis pending Anthropic SDK wiring.",
    ]
    return "\n".join(lines)


async def run() -> None:
    log_session("research", "started")
    try:
        topic = await context_store.get("research_topic", "")
        if not topic:
            raise ValueError("research_topic not set in context_store")

        results = await search(topic, max_results=config.MAX_SEARCH_RESULTS)
        notes = _synthesise(topic, results)

        await context_store.set("research_notes", notes)

        # Build structured brief for writer.py via decision_engine
        brief_decision = await decide("brief_builder", {"topic": topic, "notes": notes})
        brief = brief_decision["result"] or {
            "angle": topic, "audience": "general", "key_points": [], "hook_ideas": []
        }
        await context_store.set("content_brief", brief)
        log_session("research", "brief built", f"angle={brief.get('angle', '')[:60]}")

        log_session("research", "completed", f"topic={topic!r} sources={len(results)}")
    except Exception as e:
        log_error("research", e)
        raise
