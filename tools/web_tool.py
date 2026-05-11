"""
tools/web_tool.py — async Playwright wrapper for website control.
Auth: WEBSITE_URL from .env. All site actions route through these functions.
Agents never call Playwright directly — always use this wrapper.

NOTE: update_content and toggle_publish require site-specific CSS selectors.
      Set WEBSITE_CMS_TYPE in .env ("webflow", "wordpress", "custom") and wire
      the matching _selectors dict before going to production.
"""

import asyncio
import json
import os

from playwright.async_api import async_playwright, Browser, Page

from core.logger import log_session, log_error

_WEBSITE_URL: str = os.getenv("WEBSITE_URL", "")
_HEADLESS: bool = os.getenv("WEB_HEADLESS", "true").lower() != "false"


# ── Low-level sync helpers run via asyncio.to_thread where needed ─────────────

async def _with_page(url: str):
    """Context manager: yields a (browser, page) tuple, then closes both."""
    async with async_playwright() as pw:
        browser: Browser = await pw.chromium.launch(headless=_HEADLESS)
        page: Page = await browser.new_page()
        try:
            yield browser, page
        finally:
            await browser.close()


# ── Public async API ───────────────────────────────────────────────────────────

async def get_page_snapshot(url: str) -> dict:
    """Navigate to url and return a lightweight snapshot: title, status, link count, text preview."""
    log_session("web_tool", "get_page_snapshot", f"url={url}")
    if not url:
        return {"reachable": False, "error": "WEBSITE_URL not set"}
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=_HEADLESS)
            page = await browser.new_page()
            try:
                response = await page.goto(url, timeout=15_000)
                status = response.status if response else 0
                title = await page.title()
                links = await page.eval_on_selector_all("a[href]", "els => els.length")
                text_preview = (await page.inner_text("body"))[:400].strip()
                return {
                    "reachable": 200 <= status < 400,
                    "status_code": status,
                    "title": title,
                    "url": url,
                    "link_count": links,
                    "text_preview": text_preview,
                }
            finally:
                await browser.close()
    except Exception as e:
        log_error("web_tool", e, "get_page_snapshot")
        return {"reachable": False, "error": str(e), "url": url}


async def list_pages() -> list[dict]:
    """
    Return a list of pages from the site.
    Reads WEBSITE_PAGES_JSON from .env for a static manifest, or falls back to
    crawling the sitemap at <WEBSITE_URL>/sitemap.xml.
    """
    log_session("web_tool", "list_pages")

    # Static manifest override (fastest and safest for production)
    raw = os.getenv("WEBSITE_PAGES_JSON", "")
    if raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            log_error("web_tool", "WEBSITE_PAGES_JSON is not valid JSON", "list_pages")

    if not _WEBSITE_URL:
        return []

    # Fallback: try sitemap
    sitemap_url = _WEBSITE_URL.rstrip("/") + "/sitemap.xml"
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=_HEADLESS)
            page = await browser.new_page()
            try:
                resp = await page.goto(sitemap_url, timeout=10_000)
                if resp and resp.status == 200:
                    content = await page.content()
                    import re
                    urls = re.findall(r"<loc>(.*?)</loc>", content)
                    pages = []
                    base = _WEBSITE_URL.rstrip("/")
                    for u in urls:
                        slug = u.replace(base, "").strip("/") or "home"
                        pages.append({"name": slug, "url": u, "published": True})
                    return pages
            finally:
                await browser.close()
    except Exception as e:
        log_error("web_tool", e, "list_pages sitemap crawl")

    return []


async def update_content(page_name: str, field: str, value: str) -> dict:
    """
    Update a named content field on a CMS page.
    Requires WEBSITE_CMS_TYPE and matching selectors to be configured.
    Returns {"success": bool, "message": str}.

    This function is intentionally a stub — site-specific CSS selectors must be
    wired before it can execute real changes. All updates go through Claude
    Dispatch first, which determines the correct selector strategy.
    """
    log_session("web_tool", "update_content", f"page={page_name} field={field}")
    # Stub: real implementation requires site-specific selectors.
    # Claude Dispatch (claude_dispatch.py) generates the instruction set;
    # page_manager.py calls this with the approved field/value after /yes.
    return {
        "success": False,
        "message": (
            f"update_content for '{page_name}.{field}' requires site-specific "
            "selectors. Set WEBSITE_CMS_TYPE in .env and implement the matching "
            "selector map in tools/web_tool.py before using this action in production."
        ),
        "page": page_name,
        "field": field,
        "value": value,
    }


async def toggle_publish(page_name: str, state: bool) -> dict:
    """
    Publish (state=True) or unpublish (state=False) a CMS page.
    Requires WEBSITE_CMS_TYPE and matching selectors to be configured.
    Returns {"success": bool, "message": str}.

    This function is intentionally a stub — same reason as update_content above.
    Protected pages are blocked upstream by web_rules.validate_action before
    this function is ever reached.
    """
    action_str = "publish" if state else "unpublish"
    log_session("web_tool", "toggle_publish", f"page={page_name} action={action_str}")
    return {
        "success": False,
        "message": (
            f"toggle_publish ('{action_str}') for '{page_name}' requires "
            "site-specific selectors. Set WEBSITE_CMS_TYPE in .env and implement "
            "the matching selector map in tools/web_tool.py."
        ),
        "page": page_name,
        "state": state,
    }
