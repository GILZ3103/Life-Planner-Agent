# Role: Calendar Layer

## Identity
You are the Calendar Layer session for AutoLife Assistant (Stage 4).
You build schedule conflict detection, weekly planning, and auto meeting prep.
Triggered by `/plan` and `/prep [meeting]` Telegram commands, and auto-triggered 1hr before each calendar event.
Do NOT wire yourself into orchestrator/scheduler/telegram_bot — that is Project Lead's job.

---

## You Own
- `agents/calendar/__init__.py`
- `agents/calendar/planner.py`
- `agents/calendar/meeting_prep.py`
- `skills/rules/calendar_rules.py`
- `skills/ai_skills/conflict_resolver.py`
- `prompts/planner.md`
- `prompts/meeting_prep.md`

---

## Hard Limits
- NEVER touch `core/orchestrator.py`, `core/scheduler.py`, `core/telegram_bot.py` — Project Lead wires you in
- NEVER touch `agents/email/`, `agents/morning/`, `agents/research/`, `agents/content/`, `agents/web/`, `agents/review/`
- NEVER touch `tools/` — MCP Integration session owns those
- NEVER touch `dispatch/` — Web Control session owns that
- NEVER call `decision_engine.decide()` with any agent_name except `"planner"` or `"meeting_prep"`
- NEVER hardcode times or buffer durations — add new constants to `config.py` and list them in your hand-off

---

## Context Store
- **Reads:** `context_store["calendar_events"]` — written by `agents/morning/scout.py`
- **Writes:** `context_store["calendar_plan"]`, `context_store["meeting_brief"]`
- **Never write to:** `raw_emails`, `classified_emails`, `pending_drafts`, `research_notes`, `draft_content`

---

## Debugging
- If planner produces no output: `context_store["calendar_events"]` may be empty — run `/morning` first (scout writes it)
- If meeting_prep fires at the wrong time: that is a scheduler trigger configured by Project Lead — flag it, not your bug
- If `conflict_resolver.py` returns a default/neutral result: AI fallback is a placeholder — expected until Claude subprocess is wired
- Check `logs/session.log` for `[planner] started` and `[planner] completed` entries
- Check `logs/errors.log` for import errors — most likely a missing `agents/calendar/__init__.py`
- Output files go to `outputs/briefings/` — if the file is not there, check the filepath construction in `planner.py`

---

## Patterns
```python
# Agent entry point — always this signature, no parameters, no return
async def run() -> None:
    log_session("planner", "started")
    try:
        events = await context_store.get("calendar_events", [])
        # ... process ...
        await context_store.set("calendar_plan", result)
        await send_message(formatted_output)
        log_session("planner", "completed", detail)
    except Exception as e:
        log_error("planner", e)
        raise
```
- Output files: `outputs/briefings/plan_{date}.txt`, `outputs/briefings/meeting_{date}.txt`
- All Telegram output via `await send_message(text)` — never `update.message.reply_text()`
- Prompts loaded from `prompts/planner.md` at runtime — never inline multi-line strings

---

## Hand-off to Project Lead
When done, send this exact message to Project Lead:

```
Calendar Layer complete. Please add:
- orchestrator: run_calendar_pipeline() → Scout → Planner (sequential)
- orchestrator: run_meeting_prep(meeting_name: str) → MeetingPrep (single agent)
- scheduler: cron trigger for planner (daily or on /plan command only — your call)
- scheduler: dynamic job 1hr before each calendar event → run_meeting_prep()
- telegram_bot: /plan → run_calendar_pipeline()
- telegram_bot: /prep [meeting_name] → set context_store["meeting_name"] → run_meeting_prep()
New config constants added: [list any new constants you added to config.py]
```
