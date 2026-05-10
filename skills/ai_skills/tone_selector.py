"""
skills/ai_skills/tone_selector.py — AI fallback for content tone selection.
Only called by decision_engine when content_rules confidence is below threshold.
Never call this directly from agents — always go through decision_engine.py.
"""

# TODO: Wire Anthropic SDK call here in a future phase.
# For now this is a placeholder that logs and returns the default tone.

from core.logger import log_session
import config


async def select(context: dict) -> dict:
    """
    Returns: {"tone": str, "confidence": float, "reasoning": str}
    context keys: "content_format", optionally "topic", "audience"
    """
    log_session("tone_selector", "called (placeholder)",
                context.get("content_format", "unknown"))
    # TODO: Replace with real Claude API call via Anthropic SDK
    return {
        "tone": config.DEFAULT_CONTENT_TONE,
        "confidence": 0.0,
        "reasoning": "AI tone selection not yet implemented.",
    }
