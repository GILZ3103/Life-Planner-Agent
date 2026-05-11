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

    # ── Email classification decision ────────────────────────────────────
    if agent_name == "classifier" and "email" in context:
        from skills.rules.email_rules import classify
        rule_result = classify(context["email"])

        if rule_result["confidence"] >= config.AI_SKILL_CONFIDENCE_THRESHOLD:
            log_session("decision_engine", "rules confident",
                        f"category={rule_result['category']} conf={rule_result['confidence']}")
            return {"result": rule_result["category"], "confidence": rule_result["confidence"], "source": "rules"}

        # Rules not confident → AI fallback
        log_session("decision_engine", "rules not confident, falling back to AI")
        from skills.ai_skills.urgency_scorer import score as ai_score
        ai_result = await ai_score(context["email"])
        score = ai_result["score"] / 10.0
        if score >= 0.8:
            category = "urgent"
        elif score >= 0.5:
            category = "reply_needed"
        elif score >= 0.3:
            category = "fyi"
        else:
            category = "newsletter"
        return {"result": category, "confidence": ai_result["confidence"], "source": "ai"}

    # ── Topic classification decision ─────────────────────────────────────
    if agent_name == "topic_classifier" and "topic" in context:
        from skills.rules.content_rules import classify_topic
        rule_result = classify_topic(context["topic"])

        if rule_result["confidence"] >= config.AI_SKILL_CONFIDENCE_THRESHOLD:
            log_session("decision_engine", "topic classified by rules",
                        f"category={rule_result['category']} conf={rule_result['confidence']}")
            return {"result": rule_result["category"], "confidence": rule_result["confidence"], "source": "rules"}

        log_session("decision_engine", "topic rules not confident, falling back to AI")
        from skills.ai_skills.topic_classifier import classify as ai_classify
        ai_result = await ai_classify(context["topic"])
        return {"result": ai_result["category"], "confidence": ai_result["confidence"], "source": "ai"}

    # ── Tone selection decision ───────────────────────────────────────────
    if agent_name == "tone_selector" and "content_format" in context:
        from skills.rules.content_rules import select_tone
        rule_result = select_tone(context["content_format"])

        if rule_result["confidence"] >= config.AI_SKILL_CONFIDENCE_THRESHOLD:
            log_session("decision_engine", "tone selected by rules",
                        f"tone={rule_result['tone']} conf={rule_result['confidence']}")
            return {"result": rule_result["tone"], "confidence": rule_result["confidence"], "source": "rules"}

        log_session("decision_engine", "tone rules not confident, falling back to AI")
        from skills.ai_skills.tone_selector import select as ai_select
        ai_result = await ai_select(context)
        return {"result": ai_result["tone"], "confidence": ai_result["confidence"], "source": "ai"}

    # ── Content ranking decision ──────────────────────────────────────────
    if agent_name == "content_ranker" and "content" in context:
        log_session("decision_engine", "content_ranker → AI")
        from skills.ai_skills.content_ranker import rank as ai_rank
        ai_result = await ai_rank(context["content"])
        return {"result": ai_result["score"], "confidence": ai_result["confidence"], "source": "ai"}

    # ── Outline generation decision ───────────────────────────────────────
    if agent_name == "outliner" and "content_format" in context:
        log_session("decision_engine", "outliner → AI")
        from skills.ai_skills.outline_generator import generate as ai_outline
        ai_result = await ai_outline(context)
        return {"result": ai_result["sections"], "confidence": ai_result["confidence"], "source": "ai"}

    # ── Brief building decision ───────────────────────────────────────────
    if agent_name == "brief_builder" and "topic" in context:
        log_session("decision_engine", "brief_builder → AI")
        from skills.ai_skills.brief_builder import build as ai_brief
        ai_result = await ai_brief(context)
        return {"result": ai_result, "confidence": ai_result["confidence"], "source": "ai"}

    # ── Planner conflict detection + resolution ───────────────────────────
    if agent_name == "planner" and "events" in context:
        from skills.rules.calendar_rules import detect_conflicts
        conflicts = detect_conflicts(context["events"])
        log_session("decision_engine", "planner conflict scan",
                    f"{len(conflicts)} conflict(s) found")
        return {"result": conflicts, "confidence": 1.0, "source": "rules"}

    if agent_name == "planner" and "conflict" in context:
        log_session("decision_engine", "planner conflict → AI resolver")
        from skills.ai_skills.conflict_resolver import resolve as ai_resolve
        ai_result = await ai_resolve(context["conflict"])
        return {"result": ai_result, "confidence": ai_result["confidence"], "source": "ai"}

    # ── Direct conflict resolver route (testing / future use) ────────────
    if agent_name == "conflict_resolver":
        log_session("decision_engine", "conflict_resolver → AI")
        from skills.ai_skills.conflict_resolver import resolve as ai_resolve
        ai_result = await ai_resolve(context.get("conflict", context))
        return {"result": ai_result, "confidence": ai_result["confidence"], "source": "ai"}

    # ── Default: no rule matched ─────────────────────────────────────────
    log_session("decision_engine", f"no rule for agent={agent_name}, returning default")
    return {"result": None, "confidence": 0.0, "source": "none"}
