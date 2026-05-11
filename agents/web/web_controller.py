"""
agents/web/web_controller.py — entry point for all /web Telegram commands.

Safety flow (NEVER skip any step):
  1. parse subcommand → action + target + params
  2. web_rules.validate_action → block immediately if invalid
  3. task_builder.build_task → structured payload
  4. store in context_store["pending_web_action"] with confirmed=False
  5. send Telegram preview + /yes gate
  --- user types /yes ---
  6. execute_pending() confirms=True, double-checks rules, dispatches
  7. result logged to dispatch_log + context_store["web_action_log"]
  8. send Telegram result + save to outputs/web/

Exposed API (called by telegram_bot.py — Project Lead wires these):
  handle_web_command(subcommand, args)  — /web subcommand ...
  execute_pending()                      — /yes handler
  cancel_pending()                       — /no handler
"""

import json
import os
from datetime import datetime

from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
from skills.rules import web_rules
from dispatch import task_builder
from dispatch import claude_dispatch


async def handle_web_command(subcommand: str, args: list[str]) -> None:
    """Entry point for /web commands. Validates, previews, stores pending."""
    log_session("web_controller", "started", f"subcommand={subcommand}")
    try:
        action, target, params = _parse_subcommand(subcommand, args)

        # /web list and /web status are read-only — skip the /yes gate
        if action in ("list_pages", "get_status"):
            await _run_readonly(action)
            return

        # Step 1: validate
        ok, reason = web_rules.validate_action(action, target)
        if not ok:
            await send_message(f"⛔ Action blocked: {reason}")
            log_session("web_controller", "blocked", reason)
            return

        # Step 2: build payload
        payload = task_builder.build_task(action, target, params)

        # Step 3: store pending (confirmed=False — gate is open)
        await context_store.set(
            "pending_web_action",
            {
                "task_id": payload["task_id"],
                "payload": payload,
                "confirmed": False,
                "created_at": datetime.now().isoformat(),
            },
        )

        # Step 4: send preview
        await send_message(_format_preview(payload))
        log_session("web_controller", "preview_sent", f"task_id={payload['task_id']}")

    except ValueError as e:
        await send_message(f"⚠️ Invalid command: {e}")
        log_error("web_controller", e)
    except Exception as e:
        log_error("web_controller", e)
        await send_message(f"⚠️ Web command failed: {e}")
        raise


async def execute_pending() -> None:
    """/yes handler. Dispatches the stored pending action after confirmation."""
    log_session("web_controller", "execute_pending", "started")
    try:
        pending = await context_store.get("pending_web_action")
        if not pending:
            await send_message("⚠️ No pending web action found. Use /web <subcommand> first.")
            return

        payload = pending["payload"]
        action = payload["action"]
        target = payload.get("target_page", "")

        # Mark confirmed (belt + suspenders — still validate again below)
        pending["confirmed"] = True
        await context_store.set("pending_web_action", pending)

        # Double-check rules before ANY dispatch fires
        ok, reason = web_rules.validate_action(action, target)
        if not ok:
            await send_message(f"⛔ Dispatch blocked: {reason}")
            await context_store.set("pending_web_action", None)
            return

        await send_message(f"⚙️ Dispatching: {payload['description']}…")

        # Dispatch to Claude (all AI calls go through this layer)
        result = await claude_dispatch.dispatch_task(payload)

        # Save full result to outputs/web/
        os.makedirs("outputs/web", exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"outputs/web/action_{payload['task_id']}_{ts}.txt"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(json.dumps(result, indent=2, default=str))

        # Clear pending
        await context_store.set("pending_web_action", None)

        # Append to web_action_log
        action_log = await context_store.get("web_action_log", [])
        action_log.append(
            {
                "task_id": payload["task_id"],
                "action": action,
                "target": target,
                "success": result.get("success"),
                "output_file": output_file,
                "completed_at": datetime.now().isoformat(),
            }
        )
        await context_store.set("web_action_log", action_log)

        # Notify user
        if result.get("success"):
            preview = (result.get("output") or "")[:300]
            await send_message(
                f"✅ Web action complete\n"
                f"{'─' * 30}\n"
                f"Task: {payload['description']}\n"
                f"ID: {payload['task_id']}\n\n"
                f"{preview}\n\n"
                f"Full result: {output_file}"
            )
        else:
            await send_message(
                f"❌ Web action failed\n"
                f"{'─' * 30}\n"
                f"Task: {payload['description']}\n"
                f"Error: {result.get('error', 'unknown error')}"
            )

        log_session("web_controller", "execute_pending", f"completed task_id={payload['task_id']}")

    except Exception as e:
        log_error("web_controller", e)
        await send_message(f"⚠️ Dispatch error: {e}")
        raise


async def cancel_pending() -> None:
    """/no handler. Cancels and removes the pending action."""
    pending = await context_store.get("pending_web_action")
    if not pending:
        await send_message("⚠️ No pending web action to cancel.")
        return
    payload = pending.get("payload", {})
    await context_store.set("pending_web_action", None)
    await send_message(f"🚫 Cancelled: {payload.get('description', 'web action')}")
    log_session("web_controller", "cancelled", f"task_id={payload.get('task_id')}")


# ── Private helpers ────────────────────────────────────────────────────────────

async def _run_readonly(action: str) -> None:
    """Execute read-only actions (list, status) immediately — no /yes gate needed."""
    if action == "get_status":
        from agents.web.site_reporter import run as report
        await report()
    elif action == "list_pages":
        from tools import web_tool
        pages = await web_tool.list_pages()
        if not pages:
            await send_message("📄 No pages found (check WEBSITE_URL / WEBSITE_PAGES_JSON in .env).")
            return
        published = [p for p in pages if p.get("published")]
        drafts = [p for p in pages if not p.get("published")]
        lines = [f"📄 Pages ({len(pages)} total)", "─" * 30]
        lines += [f"  ✅ {p.get('name', '?')}" for p in published[:15]]
        if drafts:
            lines += [f"  📝 {p.get('name', '?')} (draft)" for p in drafts[:10]]
        await send_message("\n".join(lines))


def _parse_subcommand(subcommand: str, args: list[str]) -> tuple[str, str, dict]:
    """Map /web subcommands to (action, target_page, params)."""
    s = subcommand.lower()
    if s == "update":
        if len(args) < 3:
            raise ValueError("Usage: /web update <page> <field> <value>")
        page, field, value = args[0], args[1], " ".join(args[2:])
        return "update_content", page, {"field": field, "value": value}
    if s == "publish":
        if not args:
            raise ValueError("Usage: /web publish <page>")
        return "publish", args[0], {}
    if s == "unpublish":
        if not args:
            raise ValueError("Usage: /web unpublish <page>")
        return "unpublish", args[0], {}
    if s == "new":
        if len(args) < 2:
            raise ValueError("Usage: /web new <name> <template>")
        return "create_page", args[0], {"template": args[1]}
    if s == "list":
        return "list_pages", "", {}
    if s == "status":
        return "get_status", "", {}
    raise ValueError(
        f"Unknown subcommand '{subcommand}'. Options: update, publish, unpublish, new, list, status"
    )


def _format_preview(payload: dict) -> str:
    return (
        f"🌐 Web Action Preview\n"
        f"{'─' * 30}\n"
        f"Action:  {payload['action']}\n"
        f"Target:  {payload.get('target_page') or '(site-wide)'}\n"
        f"Task:    {payload['description']}\n"
        f"Task ID: {payload['task_id']}\n"
        f"{'─' * 30}\n"
        f"Reply /yes to confirm or /no to cancel.\n"
        f"⚠️  This action cannot be undone automatically."
    )
