"""
agents/web/site_reporter.py — read-only site snapshot for /web status.
No changes, no dispatch, no /yes gate required.
Triggered by /web status via web_controller._run_readonly().
"""

import os
from datetime import datetime

from core.logger import log_session, log_error
from core import context_store
from core.telegram_bot import send_message
from tools import web_tool


async def run() -> None:
    log_session("site_reporter", "started")
    try:
        website_url = os.getenv("WEBSITE_URL", "")
        if not website_url:
            await send_message(
                "⚠️ WEBSITE_URL is not set in .env. "
                "Add it before using /web status."
            )
            return

        pages = await web_tool.list_pages()
        snapshot = await web_tool.get_page_snapshot(website_url)
        action_log = await context_store.get("web_action_log", [])
        recent = action_log[-3:] if action_log else []

        await send_message(_format_report(website_url, pages, snapshot, recent))
        log_session("site_reporter", "completed", f"{len(pages)} pages found")

    except Exception as e:
        log_error("site_reporter", e)
        await send_message(f"⚠️ Site reporter failed: {e}")
        raise


def _format_report(
    url: str,
    pages: list[dict],
    snapshot: dict,
    recent_actions: list[dict],
) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    published = [p for p in pages if p.get("published")]
    drafts = [p for p in pages if not p.get("published")]
    reachable = snapshot.get("reachable", False)

    lines = [
        f"🌐 Site Status — {now}",
        "─" * 30,
        f"URL:    {url}",
        f"Status: {'✅ reachable' if reachable else '❌ unreachable'}",
        f"Title:  {snapshot.get('title', '(unknown)')}",
        f"Pages:  {len(pages)} total — {len(published)} live, {len(drafts)} draft",
    ]

    if published:
        lines.append("\n📄 Live pages:")
        for p in published[:10]:
            lines.append(f"  • {p.get('name', '?')}")
        if len(published) > 10:
            lines.append(f"  … and {len(published) - 10} more")

    if drafts:
        lines.append("\n📝 Draft pages:")
        for p in drafts[:5]:
            lines.append(f"  • {p.get('name', '?')}")

    if recent_actions:
        lines.append("\n🕐 Recent actions:")
        for a in reversed(recent_actions):
            icon = "✅" if a.get("success") else "❌"
            target = a.get("target") or "(site-wide)"
            lines.append(f"  {icon} {a.get('action')} → {target}")

    return "\n".join(lines)
