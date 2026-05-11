"""
dispatch/task_builder.py — builds structured task payloads for Claude Dispatch.
Pure function. No I/O, no side effects.
"""

import uuid
from datetime import datetime


def build_task(action: str, target: str, params: dict) -> dict:
    """Return a structured payload dict for a single web action."""
    return {
        "task_id": uuid.uuid4().hex[:8],
        "action": action,
        "target_page": target,
        "params": params,
        "created_at": datetime.now().isoformat(),
        "description": _describe(action, target, params),
    }


def _describe(action: str, target: str, params: dict) -> str:
    if action == "update_content":
        field = params.get("field", "?")
        value = params.get("value", "?")
        return f"Update '{field}' on page '{target}' → \"{value}\""
    if action == "publish":
        return f"Publish page '{target}'"
    if action == "unpublish":
        return f"Unpublish page '{target}'"
    if action == "create_page":
        template = params.get("template", "default")
        return f"Create new page '{target}' from template '{template}'"
    if action == "list_pages":
        return "List all pages and their published state"
    if action == "get_status":
        return "Get site status snapshot"
    return f"{action} on '{target}': {params}"
