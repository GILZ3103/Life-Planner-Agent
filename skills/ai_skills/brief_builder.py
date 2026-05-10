"""
skills/ai_skills/brief_builder.py — AI fallback for structured content brief.
Only called by decision_engine. Never import directly from agents.
TODO: Replace placeholder with real Claude SDK call.
"""

from core.logger import log_session


async def build(context: dict) -> dict:
    """
    Returns:
        {"angle": str, "audience": str, "key_points": list[str],
         "hook_ideas": list[str], "confidence": float}
    context keys: "topic", optionally "notes"
    """
    topic = context.get("topic", "")
    log_session("brief_builder", "called (placeholder)", topic[:80])
    # TODO: Replace with real Claude API call — synthesise brief from research notes
    return {
        "angle":      f"Key insights on {topic}",
        "audience":   "general",
        "key_points": ["(AI brief not yet implemented — wire Anthropic SDK to populate)"],
        "hook_ideas": [f"Here is what you need to know about {topic}"],
        "confidence": 0.0,
    }
