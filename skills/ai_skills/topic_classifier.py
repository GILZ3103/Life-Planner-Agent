"""
skills/ai_skills/topic_classifier.py — AI fallback for topic classification.
Only called by decision_engine when content_rules confidence is below threshold.
Never call this directly from agents — always go through decision_engine.py.
"""

# TODO: Wire Anthropic SDK call here in a future phase.
# For now this is a placeholder that logs and returns a neutral result.

from core.logger import log_session


async def classify(topic: str) -> dict:
    """
    Returns: {"category": str, "confidence": float, "reasoning": str}
    """
    log_session("topic_classifier", "called (placeholder)", topic[:80])
    # TODO: Replace with real Claude API call via Anthropic SDK
    return {
        "category": "general",
        "confidence": 0.0,
        "reasoning": "AI topic classification not yet implemented.",
    }
