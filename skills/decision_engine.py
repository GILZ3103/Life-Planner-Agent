"""
skills/decision_engine.py — master router for all agent decisions.
Check rules first. Only call AI when rules can't decide confidently.
Agents NEVER import ai_skills directly — always go through here.
"""

from core.logger import log_session
import config


async def decide(agent_name: str, context: dict) -> dict:
    """
    Route a decision request through the rules → AI fallback pipeline.

    Args:
        agent_name: which agent is asking (e.g. "classifier")
        context: relevant data for the decision (e.g. {"email": {...}})

    Returns:
        {"result": ..., "confidence": float, "source": "rules" | "ai"}
    """
    log_session("decision_engine", f"decide called by {agent_name}")

    # ── Email priority decision ──────────────────────────────────────────
    if agent_name == "classifier" and "email" in context:
        from skills.rules.priority_rules import score_email_priority
        score = score_email_priority(context["email"])
        confidence = abs(score - 0.5) * 2  # 0.0 at 0.5 score, 1.0 at 0.0 or 1.0

        if confidence >= config.AI_SKILL_CONFIDENCE_THRESHOLD:
            log_session("decision_engine", "rules confident", f"score={score} conf={confidence}")
            return {"result": score, "confidence": confidence, "source": "rules"}

        # Rules not confident enough → AI fallback
        log_session("decision_engine", "rules not confident, falling back to AI")
        from skills.ai_skills.urgency_scorer import score as ai_score
        ai_result = await ai_score(context["email"])
        return {"result": ai_result["score"] / 10, "confidence": ai_result["confidence"], "source": "ai"}

    # ── Default: no rule matched ─────────────────────────────────────────
    log_session("decision_engine", f"no rule for agent={agent_name}, returning default")
    return {"result": None, "confidence": 0.0, "source": "none"}
