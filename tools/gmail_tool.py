"""
tools/gmail_tool.py — async Gmail wrapper using Google API Python client.
Credentials come from GMAIL_MCP_CONFIG in .env as JSON:
  {"client_id": "...", "client_secret": "...", "refresh_token": "..."}
"""

import asyncio
import json
import os
from datetime import datetime

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from core.logger import log_session, log_error

_config = json.loads(os.getenv("GMAIL_MCP_CONFIG", "{}"))


def _build_service():
    if not _config.get("refresh_token"):
        raise RuntimeError("GMAIL_MCP_CONFIG missing refresh_token — fill in .env")
    creds = Credentials(
        token=None,
        refresh_token=_config["refresh_token"],
        client_id=_config.get("client_id"),
        client_secret=_config.get("client_secret"),
        token_uri="https://oauth2.googleapis.com/token",
    )
    return build("gmail", "v1", credentials=creds)


def _parse_date(internal_date: str) -> str:
    try:
        ts = int(internal_date) / 1000
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return ""


def _normalise_email(msg: dict) -> dict:
    headers = {
        h["name"].lower(): h["value"]
        for h in msg.get("payload", {}).get("headers", [])
    }
    return {
        "id": msg.get("id", ""),
        "subject": headers.get("subject", "(no subject)"),
        "sender": headers.get("from", ""),
        "snippet": msg.get("snippet", ""),
        "date": _parse_date(msg.get("internalDate", "0")),
        "is_read": "UNREAD" not in msg.get("labelIds", []),
    }


def _fetch_messages(query: str, max_results: int) -> list[dict]:
    service = _build_service()
    result = (
        service.users()
        .messages()
        .list(userId="me", q=query, maxResults=max_results)
        .execute()
    )
    msgs = result.get("messages", [])
    out = []
    for m in msgs:
        full = (
            service.users()
            .messages()
            .get(userId="me", id=m["id"], format="full")
            .execute()
        )
        out.append(_normalise_email(full))
    return out


async def get_unread_emails(max_results: int = 20) -> list[dict]:
    log_session("gmail_tool", "get_unread_emails", f"max={max_results}")
    try:
        return await asyncio.to_thread(_fetch_messages, "is:unread", max_results)
    except Exception as e:
        log_error("gmail_tool", e)
        raise


async def search_emails(query: str, max_results: int = 10) -> list[dict]:
    log_session("gmail_tool", "search_emails", f"query={query} max={max_results}")
    try:
        return await asyncio.to_thread(_fetch_messages, query, max_results)
    except Exception as e:
        log_error("gmail_tool", e)
        raise
