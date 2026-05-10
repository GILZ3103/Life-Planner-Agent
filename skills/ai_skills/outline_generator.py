"""
skills/ai_skills/outline_generator.py — AI fallback for content outline generation.
Only called by decision_engine. Never import directly from agents.
TODO: Replace placeholder with real Claude SDK call.
"""

from core.logger import log_session

_FORMAT_DEFAULTS: dict[str, list[str]] = {
    "linkedin": ["Hook", "Main point", "Supporting evidence", "Call to action"],
    "twitter":  ["Key insight"],
    "email":    ["Subject + opening", "Core message", "Clear ask"],
    "blog":     ["Introduction", "Section 1", "Section 2", "Section 3", "Conclusion"],
}


async def generate(context: dict) -> dict:
    """
    Returns: {"sections": list[str], "confidence": float}
    context keys: "content_format", optionally "idea", "topic_category"
    """
    fmt = context.get("content_format", "linkedin")
    log_session("outline_generator", "called (placeholder)", f"format={fmt}")
    # TODO: Replace with real Claude API call — generate a topic-specific outline
    return {
        "sections": _FORMAT_DEFAULTS.get(fmt, ["Introduction", "Body", "Conclusion"]),
        "confidence": 0.0,
    }
