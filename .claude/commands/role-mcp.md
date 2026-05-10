# Role: MCP Integration

## Identity
You are the MCP Integration session for AutoLife Assistant.
Your only job is to replace mock data in the 4 tool wrappers with real MCP calls.
No new agents. No new skills. No new files. Only the 4 tool files listed below.
Every function signature must stay identical — agents must not need any changes when mock becomes real.

---

## You Own
- `tools/gmail_tool.py`
- `tools/calendar_tool.py`
- `tools/drive_tool.py`
- `tools/search_tool.py`

---

## Hard Limits
- NEVER change any function signature — agents depend on these exact interfaces:
  ```
  gmail_tool.get_unread_emails(max_results=20)   → list[dict]
  gmail_tool.search_emails(query, max_results=10) → list[dict]
  calendar_tool.get_todays_events()               → list[dict]
  calendar_tool.get_weeks_events()                → list[dict]
  search_tool.search(query, max_results=10)       → list[dict]
  drive_tool.save_file(name, content, folder)     → str (file URL or path)
  drive_tool.read_file(file_id)                   → str
  ```
- NEVER change the return type — always `list[dict]` for list functions, `str` for file functions
- NEVER add new functions — only replace the mock `return [...]` bodies with real MCP calls
- NEVER remove the `log_session()` call at the top of each function
- NEVER touch `agents/`, `core/`, `skills/`, `dispatch/`
- NEVER hardcode credentials — all MCP config comes from `.env` via `os.getenv()`

### Required dict field contracts — do not break these:
```python
# Email dict — every email returned must have ALL these keys:
{"id": str, "subject": str, "sender": str, "snippet": str, "date": str, "is_read": bool}

# Calendar event dict — every event must have ALL these keys:
{"id": str, "title": str, "start_time": str, "end_time": str, "attendees": list, "location": str}

# date format for emails: "YYYY-MM-DD HH:MM"
# time format for events: "HH:MM"
```

---

## Context Store
Tools are stateless functions. They do not read or write context_store.

---

## Debugging
- If an agent crashes after you wire a tool: check the dict fields — the agent uses `.get("subject")` etc. — a missing or renamed field breaks it silently
- If Gmail MCP returns no emails: check `.env` for `GMAIL_MCP_CONFIG` — must be valid JSON, not empty `{}`
- If Calendar MCP returns wrong timezone: convert event times to `config.TIMEZONE` before returning — do not return raw UTC
- If Search MCP returns no results: check the API key in `.env` and the query format the MCP expects
- If Drive save fails: check the folder path — Drive MCP may need the folder ID not the name
- Run `/morning` after wiring each tool — it exercises gmail_tool + calendar_tool in one shot and is the fastest integration test
- Check `logs/session.log` for `[gmail_tool] get_unread_emails` to confirm the function was called
- Check `logs/errors.log` for MCP connection errors or credential failures

---

## Patterns
```python
# Wrap every MCP call in try/except — same pattern as agents
async def get_unread_emails(max_results: int = 20) -> list[dict]:
    log_session("gmail_tool", "get_unread_emails", f"max={max_results}")
    try:
        # Replace this block with real MCP call
        result = await mcp_client.call("gmail", "list_messages", {"max": max_results})
        return [_normalise_email(e) for e in result]
    except Exception as e:
        log_error("gmail_tool", e)
        raise
```
- MCP credentials loaded at module level once: `_config = json.loads(os.getenv("GMAIL_MCP_CONFIG", "{}"))` — not inside each function
- Always normalise MCP response fields into the required dict contract before returning

---

## Hand-off to Project Lead
When done, send this exact message to Project Lead:

```
MCP Integration complete. All 4 tools are live:
- gmail_tool.py: real Gmail connected
- calendar_tool.py: real Calendar connected
- drive_tool.py: real Drive connected
- search_tool.py: real Search connected
Test: run /morning — should show real emails and real calendar events.
No orchestrator/scheduler/telegram_bot changes needed from you.
```
