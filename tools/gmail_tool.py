"""
tools/gmail_tool.py — async Gmail wrapper.
TODO: Replace mock data with real Gmail MCP calls when credentials are ready.
"""

from core.logger import log_session


async def get_unread_emails(max_results: int = 20) -> list[dict]:
    """
    Return a list of unread emails.
    Each dict: {id, subject, sender, snippet, date, is_read}
    """
    log_session("gmail_tool", "get_unread_emails", f"max={max_results}")
    # TODO: Replace with real Gmail MCP call
    return [
        {
            "id": "mock_001",
            "subject": "Q2 Report Due Friday",
            "sender": "boss@company.com",
            "snippet": "Please have the Q2 report ready by end of week.",
            "date": "2026-05-04 08:00",
            "is_read": False,
        },
        {
            "id": "mock_002",
            "subject": "URGENT: Server outage",
            "sender": "alerts@infra.com",
            "snippet": "Production server is down. Immediate attention required.",
            "date": "2026-05-04 07:45",
            "is_read": False,
        },
        {
            "id": "mock_003",
            "subject": "Weekly newsletter",
            "sender": "newsletter@techdigest.com",
            "snippet": "This week in AI: top stories and updates.",
            "date": "2026-05-04 06:00",
            "is_read": False,
        },
    ]


async def search_emails(query: str, max_results: int = 10) -> list[dict]:
    """
    Search emails by query string.
    TODO: Replace with real Gmail MCP call.
    """
    log_session("gmail_tool", "search_emails", f"query={query} max={max_results}")
    # TODO: Replace with real Gmail MCP call
    return []
