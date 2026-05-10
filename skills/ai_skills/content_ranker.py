"""
skills/ai_skills/content_ranker.py — AI fallback for content quality ranking.
Only called by decision_engine when rules-based ranking is insufficient.
Never call this directly from agents — always go through decision_engine.py.
"""

# TODO: Wire Anthropic SDK call here in a future phase.
# For now this is a placeholder that logs and returns a neutral score.

from core.logger import log_session


async def rank(content: str) -> dict:
    """
    Returns: {"score": float 1-10, "confidence": float, "feedback": str}
    """
    log_session("content_ranker", "called (placeholder)", f"len={len(content)}")
    # TODO: Replace with real Claude API call via Anthropic SDK
    return {
        "score": 5.0,
        "confidence": 0.0,
        "feedback": "AI content ranking not yet implemented.",
    }
