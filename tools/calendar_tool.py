"""
tools/calendar_tool.py — async Google Calendar wrapper using Google API Python client.
Credentials come from CALENDAR_MCP_CONFIG in .env as JSON:
  {"client_id": "...", "client_secret": "...", "refresh_token": "..."}
"""

import asyncio
import json
import os
from datetime import datetime, timedelta

import pytz
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from core.logger import log_session, log_error
import config

_config = json.loads(os.getenv("CALENDAR_MCP_CONFIG", "{}"))
_tz = pytz.timezone(config.TIMEZONE)


def _build_service():
    if not _config.get("refresh_token"):
        raise RuntimeError("CALENDAR_MCP_CONFIG missing refresh_token — fill in .env")
    creds = Credentials(
        token=None,
        refresh_token=_config["refresh_token"],
        client_id=_config.get("client_id"),
        client_secret=_config.get("client_secret"),
        token_uri="https://oauth2.googleapis.com/token",
    )
    return build("calendar", "v3", credentials=creds)


def _parse_time(dt_str: str) -> str:
    if not dt_str:
        return ""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.astimezone(_tz).strftime("%H:%M")
    except (ValueError, TypeError):
        return dt_str[:5]  # best-effort if already "HH:MM"


def _normalise_event(event: dict) -> dict:
    attendees = [a.get("email", "") for a in event.get("attendees", [])]
    start = event.get("start", {})
    end = event.get("end", {})
    return {
        "id": event.get("id", ""),
        "title": event.get("summary", "(no title)"),
        "start_time": _parse_time(start.get("dateTime") or start.get("date", "")),
        "end_time": _parse_time(end.get("dateTime") or end.get("date", "")),
        "attendees": attendees,
        "location": event.get("location", ""),
    }


def _fetch_events(time_min: str, time_max: str) -> list[dict]:
    service = _build_service()
    result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )
    return [_normalise_event(e) for e in result.get("items", [])]


def _today_range() -> tuple[str, str]:
    now = datetime.now(_tz)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = now.replace(hour=23, minute=59, second=59, microsecond=0)
    return start.isoformat(), end.isoformat()


def _week_range() -> tuple[str, str]:
    now = datetime.now(_tz)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = (now + timedelta(days=7)).replace(hour=23, minute=59, second=59, microsecond=0)
    return start.isoformat(), end.isoformat()


async def get_todays_events() -> list[dict]:
    log_session("calendar_tool", "get_todays_events")
    try:
        time_min, time_max = _today_range()
        return await asyncio.to_thread(_fetch_events, time_min, time_max)
    except Exception as e:
        log_error("calendar_tool", e)
        raise


async def get_weeks_events() -> list[dict]:
    log_session("calendar_tool", "get_weeks_events")
    try:
        time_min, time_max = _week_range()
        return await asyncio.to_thread(_fetch_events, time_min, time_max)
    except Exception as e:
        log_error("calendar_tool", e)
        raise
