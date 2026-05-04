"""
tools/calendar_tool.py — async Google Calendar wrapper.
TODO: Replace mock data with real Google Calendar MCP calls when credentials are ready.
"""

from core.logger import log_session


async def get_todays_events() -> list[dict]:
    """
    Return today's calendar events.
    Each dict: {id, title, start_time, end_time, attendees, location}
    """
    log_session("calendar_tool", "get_todays_events")
    # TODO: Replace with real Google Calendar MCP call
    return [
        {
            "id": "evt_001",
            "title": "Team Standup",
            "start_time": "09:00",
            "end_time": "09:30",
            "attendees": ["alice@company.com", "bob@company.com"],
            "location": "Google Meet",
        },
        {
            "id": "evt_002",
            "title": "Client Demo",
            "start_time": "14:00",
            "end_time": "15:00",
            "attendees": ["client@example.com"],
            "location": "Zoom",
        },
    ]


async def get_weeks_events() -> list[dict]:
    """
    Return this week's calendar events.
    TODO: Replace with real Google Calendar MCP call.
    """
    log_session("calendar_tool", "get_weeks_events")
    # TODO: Replace with real Google Calendar MCP call
    return []
