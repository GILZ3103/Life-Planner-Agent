"""
skills/ai_skills/conflict_resolver.py — AI fallback for schedule conflict resolution.
Only called by decision_engine when calendar_rules cannot resolve confidently.
Never call this directly from agents — always go through decision_engine.py.
"""

# TODO: Wire Anthropic SDK call here in a future phase.
# For now this is a placeholder that logs and returns a neutral result.

from core.logger import log_session


async def resolve(conflict: dict) -> dict:
    """
    Returns: {"suggestion": str, "confidence": float, "reasoning": str}
    """
    log_session("conflict_resolver", "called (placeholder)", str(conflict)[:80])
    # TODO: Replace with real Claude API call via Anthropic SDK
    return {
        "suggestion": "Review conflict manually — AI resolution not yet implemented.",
        "confidence": 0.0,
        "reasoning": "AI conflict resolution not yet implemented.",
    }
