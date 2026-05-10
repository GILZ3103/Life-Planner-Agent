"""
agents/content/writer.py — drafts content for a given idea and format.
Reads content_idea, content_format, content_brief from context_store.
Writes draft_content. Does NOT send to Telegram — editor.py sends the final output.
"""

from datetime import datetime
from core.logger import log_session, log_error
from core import context_store
from skills.decision_engine import decide
from skills.rules.content_rules import validate_format
import config


def _build_draft(idea: str, fmt: str, tone: str, outline: list[str], brief: dict | None) -> str:
    date_str = datetime.now().strftime("%d %b %Y")
    header = f"[DRAFT — {fmt.upper()} — {date_str}]\n\n"

    angle      = (brief or {}).get("angle")      or idea
    hook_ideas = (brief or {}).get("hook_ideas") or []
    key_points = (brief or {}).get("key_points") or []
    hook = hook_ideas[0] if hook_ideas else f"Opening line about: {angle}"

    # Build scaffold from outline sections, injecting brief signals where available
    section_parts: list[str] = []
    for i, section in enumerate(outline):
        if i == 0:
            section_parts.append(f"[{section}: {hook}]")
        elif key_points and (i - 1) < len(key_points):
            section_parts.append(f"[{section}: {key_points[i - 1]}]")
        else:
            section_parts.append(f"[{section}]")

    body = "\n\n".join(section_parts)

    if fmt == "linkedin":
        body += "\n\n#topic #relevant #tags"
    elif fmt == "email":
        body = f"Subject: {angle}\n\nHi [Name],\n\n{body}\n\nBest,\n[Your name]"
    elif fmt == "twitter":
        body = body[:280]

    return header + body + f"\n\nTone: {tone}"


async def run() -> None:
    log_session("writer", "started")
    try:
        idea = await context_store.get("content_idea", "")
        fmt  = await context_store.get("content_format", config.VALID_CONTENT_FORMATS[0])

        validation = validate_format(fmt)
        if not validation["valid"]:
            log_session("writer", f"invalid format {fmt!r}, defaulting to linkedin")
            fmt = "linkedin"

        # Route tone selection through decision_engine
        tone_decision = await decide("tone_selector", {"content_format": fmt})
        tone = tone_decision["result"] or config.DEFAULT_CONTENT_TONE

        # Get outline from decision_engine (topic-specific structure)
        outline_decision = await decide("outliner", {"idea": idea, "content_format": fmt})
        outline = outline_decision["result"] or ["Introduction", "Body", "Conclusion"]

        # Get structured brief from research pipeline (None if no research was run)
        brief = await context_store.get("content_brief", None)

        draft = _build_draft(idea, fmt, tone, outline, brief)

        await context_store.set("draft_content", draft)
        await context_store.set("content_tone", tone)
        log_session("writer", "completed",
                    f"idea={idea!r} format={fmt} tone={tone} outline_sections={len(outline)}")
    except Exception as e:
        log_error("writer", e)
        raise
