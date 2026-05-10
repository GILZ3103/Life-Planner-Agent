"""
skills/rules/email_rules.py — deterministic email classification rules.
No AI calls, no I/O. Pure functions only.
"""

VIP_SENDERS: list[str] = []  # populate via memory/user_prefs.json at startup

URGENT_KEYWORDS = [
    "urgent", "asap", "immediate", "critical", "emergency",
    "action required", "response needed", "deadline",
]

NEWSLETTER_PATTERNS = [
    "newsletter", "digest", "weekly update", "monthly update",
    "unsubscribe", "view in browser", "manage subscription",
]

NO_REPLY_PATTERNS = [
    "no-reply", "noreply", "do-not-reply", "notifications@",
    "alerts@", "mailer@", "automated@",
]

REPLY_NEEDED_KEYWORDS = [
    "please reply", "let me know", "your thoughts", "can you",
    "could you", "would you", "awaiting your", "please confirm",
    "get back to me", "please advise",
]


def classify(email: dict) -> dict:
    """
    Classify a single email deterministically.

    Returns:
        {"category": str | None, "confidence": float}
        category: "urgent" | "reply_needed" | "fyi" | "newsletter" | None
        None means no rule matched confidently — decision_engine falls back to AI.
    """
    subject = (email.get("subject") or "").lower()
    sender  = (email.get("sender")  or "").lower()
    snippet = (email.get("snippet") or "").lower()
    text    = subject + " " + snippet

    # 1. No-reply sender → newsletter
    if any(p in sender for p in NO_REPLY_PATTERNS):
        return {"category": "newsletter", "confidence": 0.95}

    # 2. Newsletter patterns in subject + snippet
    newsletter_hits = sum(1 for p in NEWSLETTER_PATTERNS if p in text)
    if newsletter_hits >= 2:
        return {"category": "newsletter", "confidence": 0.90}
    if newsletter_hits == 1:
        return {"category": "newsletter", "confidence": 0.75}

    # 3. Urgent keywords in subject
    if any(kw in subject for kw in URGENT_KEYWORDS):
        return {"category": "urgent", "confidence": 0.90}

    # 4. VIP sender → urgent
    if any(vip in sender for vip in VIP_SENDERS):
        return {"category": "urgent", "confidence": 0.85}

    # 5. Reply-needed keywords in subject + snippet
    reply_hits = sum(1 for kw in REPLY_NEEDED_KEYWORDS if kw in text)
    if reply_hits >= 2:
        return {"category": "reply_needed", "confidence": 0.85}
    if reply_hits == 1:
        return {"category": "reply_needed", "confidence": 0.72}

    # 6. No confident match → AI fallback
    return {"category": None, "confidence": 0.0}
