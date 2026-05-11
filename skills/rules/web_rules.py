"""
skills/rules/web_rules.py — deterministic safety rules for all web/site actions.
Pure functions only. No I/O, no imports of agents or tools.
Called by web_controller BEFORE any task is built or dispatched.
"""

from config import WEB_PROTECTED_PAGES

PROTECTED_PAGES = WEB_PROTECTED_PAGES

ALLOWED_ACTIONS = [
    "update_content",
    "publish",
    "unpublish",
    "create_page",
    "list_pages",
    "get_status",
]

MAX_CHANGES_PER_DISPATCH = 1  # one change per confirmed action — no batch edits


def validate_action(action: str, target_page: str) -> tuple[bool, str]:
    """
    Returns (True, "OK") if the action is permitted, or (False, reason) if blocked.
    Protected pages: only update_content is allowed — never publish/unpublish/delete.
    """
    if action not in ALLOWED_ACTIONS:
        return False, f"Action '{action}' not in allowed list: {ALLOWED_ACTIONS}"
    if target_page in PROTECTED_PAGES and action != "update_content":
        return (
            False,
            f"Protected page '{target_page}' — only update_content allowed, "
            f"not '{action}'. Protected pages: {PROTECTED_PAGES}",
        )
    return True, "OK"
