"""
skills/rules/content_rules.py — deterministic content formatting and tone rules.
No AI calls, no I/O. Pure functions only.
"""

import config

# Format-to-tone mapping (deterministic)
FORMAT_TONE_MAP: dict[str, str] = {
    "linkedin": "professional-casual",
    "twitter":  "punchy-casual",
    "email":    "professional",
    "blog":     "conversational",
}

# Character / word limits per format
FORMAT_LIMITS: dict[str, dict] = {
    "linkedin": {"max_chars": 3000, "min_chars": 150},
    "twitter":  {"max_chars": 280,  "min_chars": 20},
    "email":    {"max_chars": 2000, "min_chars": 50},
    "blog":     {"max_chars": 8000, "min_chars": 300},
}

# Topic categories (for rule-based matching)
BUSINESS_KEYWORDS = [
    "startup", "entrepreneur", "funding", "revenue", "growth", "strategy",
    "leadership", "management", "productivity", "marketing", "sales",
]
TECH_KEYWORDS = [
    "ai", "machine learning", "software", "programming", "cloud", "data",
    "cybersecurity", "automation", "python", "api", "llm", "gpt",
]
HEALTH_KEYWORDS = [
    "fitness", "health", "wellness", "nutrition", "exercise", "sleep",
    "mental health", "meditation", "diet", "workout",
]
PERSONAL_DEV_KEYWORDS = [
    "mindset", "habits", "learning", "goals", "motivation", "self-improvement",
    "discipline", "focus", "time management", "creativity",
]


def validate_format(fmt: str) -> dict:
    """
    Check if a content format is valid.

    Returns:
        {"valid": bool, "format": str, "limits": dict | None}
    """
    if fmt in config.VALID_CONTENT_FORMATS:
        return {"valid": True, "format": fmt, "limits": FORMAT_LIMITS[fmt]}
    return {"valid": False, "format": fmt, "limits": None}


def select_tone(content_format: str) -> dict:
    """
    Select the appropriate tone for a given content format deterministically.

    Returns:
        {"tone": str, "confidence": float}
    """
    tone = FORMAT_TONE_MAP.get(content_format)
    if tone:
        return {"tone": tone, "confidence": 0.95}
    return {"tone": config.DEFAULT_CONTENT_TONE, "confidence": 0.5}


def classify_topic(topic: str) -> dict:
    """
    Classify a research/content topic into a category deterministically.

    Returns:
        {"category": str | None, "confidence": float}
        None means no rule matched — decision_engine falls back to AI.
    """
    text = topic.lower()

    tech_hits = sum(1 for kw in TECH_KEYWORDS if kw in text)
    business_hits = sum(1 for kw in BUSINESS_KEYWORDS if kw in text)
    health_hits = sum(1 for kw in HEALTH_KEYWORDS if kw in text)
    personal_hits = sum(1 for kw in PERSONAL_DEV_KEYWORDS if kw in text)

    scores = {
        "technology":           tech_hits,
        "business":             business_hits,
        "health":               health_hits,
        "personal-development": personal_hits,
    }
    best_category = max(scores, key=scores.__getitem__)
    best_score = scores[best_category]

    if best_score >= 2:
        return {"category": best_category, "confidence": 0.85}
    if best_score == 1:
        return {"category": best_category, "confidence": 0.65}
    return {"category": None, "confidence": 0.0}


def validate_length(content: str, content_format: str) -> dict:
    """
    Check if content length is within the allowed range for a format.

    Returns:
        {"ok": bool, "chars": int, "min": int, "max": int}
    """
    limits = FORMAT_LIMITS.get(content_format, {"min_chars": 0, "max_chars": 99999})
    chars = len(content)
    return {
        "ok": limits["min_chars"] <= chars <= limits["max_chars"],
        "chars": chars,
        "min": limits["min_chars"],
        "max": limits["max_chars"],
    }
