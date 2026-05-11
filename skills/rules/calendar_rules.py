"""
skills/rules/calendar_rules.py — deterministic calendar validation and conflict detection.
No AI calls, no I/O. Pure functions only.
"""

import config


def _parse_hhmm(time_str: str) -> int:
    """Convert 'HH:MM' to total minutes since midnight. Returns -1 on failure."""
    try:
        h, m = time_str.strip().split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return -1


def validate_event(event: dict) -> dict:
    """
    Validate a single calendar event for required fields and sensible times.

    Returns:
        {"ok": bool, "warnings": list[str]}
    """
    warnings = []

    if not event.get("title"):
        warnings.append("Missing title")

    start = _parse_hhmm(event.get("start_time", ""))
    end = _parse_hhmm(event.get("end_time", ""))

    if start == -1:
        warnings.append("Missing or unparseable start_time")
    if end == -1:
        warnings.append("Missing or unparseable end_time")
    if start != -1 and end != -1:
        if end <= start:
            warnings.append("end_time is not after start_time")
        duration = end - start
        if duration < 5:
            warnings.append(f"Event duration suspiciously short ({duration} min)")

    return {"ok": len(warnings) == 0, "warnings": warnings}


def detect_conflicts(events: list[dict]) -> list[dict]:
    """
    Detect scheduling issues across a list of calendar events.

    Checks:
    - Back-to-back meetings with gap < BACK_TO_BACK_THRESHOLD_MIN
    - Daily meeting count exceeding MAX_MEETINGS_PER_DAY
    - Overlapping events

    Returns:
        list of conflict dicts: {"type": str, "events": list, "detail": str}
    """
    conflicts = []

    # Filter to events with valid times and sort by start
    parseable = []
    for e in events:
        start = _parse_hhmm(e.get("start_time", ""))
        end = _parse_hhmm(e.get("end_time", ""))
        if start != -1 and end != -1:
            parseable.append({**e, "_start_min": start, "_end_min": end})

    parseable.sort(key=lambda e: e["_start_min"])

    # Check overloaded day
    if len(parseable) > config.MAX_MEETINGS_PER_DAY:
        conflicts.append({
            "type": "overloaded_day",
            "events": [e["title"] for e in parseable],
            "detail": (
                f"{len(parseable)} meetings today exceeds "
                f"MAX_MEETINGS_PER_DAY ({config.MAX_MEETINGS_PER_DAY})"
            ),
        })

    # Check consecutive pairs for overlap and tight gaps
    for i in range(len(parseable) - 1):
        a = parseable[i]
        b = parseable[i + 1]
        gap = b["_start_min"] - a["_end_min"]

        if gap < 0:
            conflicts.append({
                "type": "overlap",
                "events": [a["title"], b["title"]],
                "detail": (
                    f"'{a['title']}' ({a['start_time']}–{a['end_time']}) "
                    f"overlaps '{b['title']}' ({b['start_time']}–{b['end_time']})"
                ),
            })
        elif gap < config.BACK_TO_BACK_THRESHOLD_MIN:
            conflicts.append({
                "type": "back_to_back",
                "events": [a["title"], b["title"]],
                "detail": (
                    f"Only {gap} min between '{a['title']}' and '{b['title']}' "
                    f"(threshold: {config.BACK_TO_BACK_THRESHOLD_MIN} min)"
                ),
            })
        elif gap < config.BUFFER_MIN_BETWEEN:
            conflicts.append({
                "type": "tight_gap",
                "events": [a["title"], b["title"]],
                "detail": (
                    f"{gap} min gap between '{a['title']}' and '{b['title']}' "
                    f"(recommended buffer: {config.BUFFER_MIN_BETWEEN} min)"
                ),
            })

    return conflicts
