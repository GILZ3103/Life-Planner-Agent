"""
skills/ai_skills/urgency_scorer.py — AI fallback for email urgency scoring.
Only called by decision_engine when priority_rules confidence is below threshold.
Never call this directly from agents — always go through decision_engine.py.
"""

# TODO: Wire Anthropic SDK call here in a future phase.
# For now this is a placeholder that logs and returns a neutral score.

from core.logger import log_session


async def score(email: dict) -> dict:
    """
    Returns: {score: float 1-10, reasoning: str, confidence: float}
    """
    log_session("urgency_scorer", "called (placeholder)", email.get("subject", ""))
    # TODO: Replace with real Claude API call via Anthropic SDK
    return {
        "score": 5.0,
        "reasoning": "AI urgency scoring not yet implemented.",
        "confidence": 0.0,
    }
