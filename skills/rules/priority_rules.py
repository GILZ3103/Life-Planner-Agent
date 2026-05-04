"""
skills/rules/priority_rules.py — deterministic email priority scoring.
No AI calls here — fast, free, and predictable.
"""

URGENT_KEYWORDS = ["urgent", "asap", "immediate", "critical", "emergency", "important"]
VIP_SENDERS: list[str] = []  # populate in memory/user_prefs.json and load at startup


def score_email_priority(email: dict) -> float:
    """
    Returns a priority score 0.0–1.0.
    1.0 = highest priority, 0.0 = lowest.
    """
    subject = (email.get("subject") or "").lower()
    sender  = (email.get("sender")  or "").lower()
    score   = 0.5  # default

    # Urgent keywords in subject → high priority
    if any(kw in subject for kw in URGENT_KEYWORDS):
        score = max(score, 0.9)

    # VIP sender → high priority
    if any(vip in sender for vip in VIP_SENDERS):
        score = max(score, 0.85)

    # Newsletter / no-reply → low priority
    if any(term in sender for term in ["newsletter", "no-reply", "noreply", "digest"]):
        score = min(score, 0.2)

    return round(score, 2)


def rank_emails(emails: list[dict]) -> list[dict]:
    """Return emails sorted by priority score, highest first."""
    return sorted(emails, key=lambda e: score_email_priority(e), reverse=True)
