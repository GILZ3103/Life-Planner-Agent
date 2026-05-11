"""
agents/web/page_manager.py — executes approved web actions via tools/web_tool.py.
Only ever called after the /yes gate has fired in web_controller.py.
Never calls Claude directly — all AI goes through dispatch/claude_dispatch.py.
"""

from core.logger import log_session, log_error
from tools import web_tool


async def execute(action: str, target: str, params: dict) -> dict:
    """
    Route an approved action to the appropriate web_tool function.
    Returns {"success": bool, ...result fields...}.
    """
    log_session("page_manager", "started", f"action={action} target={target}")
    try:
        result = await _route(action, target, params)
        log_session(
            "page_manager", "completed",
            f"action={action} success={result.get('success')}",
        )
        return result
    except Exception as e:
        log_error("page_manager", e, f"action={action} target={target}")
        raise


async def _route(action: str, target: str, params: dict) -> dict:
    import os

    if action == "get_status":
        url = os.getenv("WEBSITE_URL", "")
        snapshot = await web_tool.get_page_snapshot(url)
        return {"success": True, "snapshot": snapshot}

    if action == "list_pages":
        pages = await web_tool.list_pages()
        return {"success": True, "pages": pages}

    if action == "update_content":
        field = params.get("field", "")
        value = params.get("value", "")
        return await web_tool.update_content(target, field, value)

    if action == "publish":
        return await web_tool.toggle_publish(target, state=True)

    if action == "unpublish":
        return await web_tool.toggle_publish(target, state=False)

    if action == "create_page":
        # create_page is not yet implemented in web_tool (needs CMS selectors).
        return {
            "success": False,
            "message": (
                f"create_page for '{target}' is not yet implemented. "
                "Wire CMS-specific selectors in tools/web_tool.py first."
            ),
        }

    return {"success": False, "error": f"Unknown action '{action}'"}
