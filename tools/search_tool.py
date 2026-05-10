"""
tools/search_tool.py — async web search wrapper using Brave Search API.
Requires BRAVE_API_KEY in .env.
"""

import os

import httpx

from core.logger import log_session, log_error
import config

_API_KEY = os.getenv("BRAVE_API_KEY", "")
_BASE_URL = "https://api.search.brave.com/res/v1/web/search"


def _normalise_result(item: dict) -> dict:
    return {
        "title": item.get("title", ""),
        "url": item.get("url", ""),
        "snippet": item.get("description", ""),
    }


async def search(query: str, max_results: int = config.MAX_SEARCH_RESULTS) -> list[dict]:
    log_session("search_tool", "search", f"query={query} max={max_results}")
    if not _API_KEY:
        raise RuntimeError("BRAVE_API_KEY not set in .env")
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                _BASE_URL,
                headers={
                    "Accept": "application/json",
                    "X-Subscription-Token": _API_KEY,
                },
                params={"q": query, "count": max_results},
            )
            resp.raise_for_status()
        results = resp.json().get("web", {}).get("results", [])
        return [_normalise_result(r) for r in results]
    except Exception as e:
        log_error("search_tool", e)
        raise
