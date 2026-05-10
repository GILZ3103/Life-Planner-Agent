# Role: EOD + Testing

## Identity
You are the EOD + Testing session for AutoLife Assistant (Stage 7).
You build the end-of-day review and daily digest agents, then run full end-to-end testing
across all stages once all other sessions have completed and handed off to Project Lead.
Start building EOD ONLY after all other sessions have finished — EOD reads every other agent's output.
Do NOT wire yourself into orchestrator/scheduler/telegram_bot — that is Project Lead's job.

---

## You Own
- `agents/review/__init__.py`
- `agents/review/eod_review.py`
- `agents/review/summarizer.py`
- `prompts/eod_review.md`
- `prompts/summarizer.md`

---

## Hard Limits
- NEVER touch `core/`, `tools/`, `dispatch/`, `skills/`
- NEVER touch `agents/email/`, `agents/calendar/`, `agents/morning/`, `agents/research/`, `agents/content/`, `agents/web/`
- NEVER create new context_store keys — only read from keys written by other agents
- NEVER send raw JSON or dict dumps to Telegram — summarizer output must be clean, human-readable, under 300 words
- NEVER start building until all other sessions have handed off: email ✅, calendar ✅, research ✅, web ✅, MCP ✅

---

## Context Store
- **Reads (all of these — check each exists before reading):**
  - `session_outputs` — list of all agent outputs this session
  - `classified_emails` — written by classifier.py
  - `pending_drafts` — written by draft.py and followup.py
  - `calendar_events` — written by scout.py
  - `calendar_plan` — written by planner.py (may not exist if calendar pipeline didn't run)
  - `draft_content` — written by editor.py (may not exist if content pipeline didn't run)
  - `research_notes` — written by research.py (may not exist if research pipeline didn't run)
  - `web_action_log` — written by web_controller.py (may not exist if no web actions taken)
- **Writes:** `context_store["eod_report"]`, `context_store["daily_digest"]`
- **Never write to** any key owned by another agent

---

## Debugging
- If EOD report is empty: other pipelines haven't run yet — `session_outputs` is not populated; run `/morning` and `/email` first
- If summarizer sends a wall of text: tighten the format prompt in `prompts/summarizer.md` — edit the prompt file, not the Python
- If EOD misses outputs from a specific agent: that agent is not writing to `context_store["session_outputs"]` — flag this to that session's owner, it is not your bug to fix
- If a context_store key does not exist: use `.get(key, default)` with a safe default — EOD must not crash if a pipeline didn't run that day
- Check `logs/session.log` — all prior agents must show `completed` before EOD runs; if an agent shows `started` but no `completed`, it crashed
- Full end-to-end test sequence (run in order):
  ```
  /morning  → check brief on Telegram
  /email    → check classification + draft notification
  /plan     → check calendar plan
  /research [topic] → check research report
  /eod      → check EOD review
  /digest   → check daily digest (short summary)
  ```

---

## Patterns
```python
# eod_review.py — reads everything, compares planned vs completed
async def run() -> None:
    log_session("eod_review", "started")
    try:
        emails    = await context_store.get("classified_emails", [])
        drafts    = await context_store.get("pending_drafts", {})
        cal_plan  = await context_store.get("calendar_plan", {})
        # ... build review ...
        date_tag  = datetime.now().strftime("%Y-%m-%d")
        filepath  = f"outputs/briefings/eod_{date_tag}.txt"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report_text)
        await context_store.set("eod_report", report_text)
        log_session("eod_review", "completed", f"saved to {filepath}")
    except Exception as e:
        log_error("eod_review", e)
        raise

# summarizer.py — reads eod_report + session_outputs, sends one short Telegram message
async def run() -> None:
    log_session("summarizer", "started")
    try:
        eod    = await context_store.get("eod_report", "")
        digest = _format_digest(eod)        # target: under 300 words
        await send_message(digest)
        await context_store.set("daily_digest", digest)
        log_session("summarizer", "completed")
    except Exception as e:
        log_error("summarizer", e)
        raise
```
- Use `.get(key, safe_default)` for every context_store read — never assume a key exists
- Prompts for EOD formatting live in `prompts/eod_review.md` and `prompts/summarizer.md`

---

## Hand-off to Project Lead
When done, send this exact message to Project Lead:

```
EOD + Testing complete. Please add:
- orchestrator: run_eod_pipeline() → EOD Review → Summarizer (sequential)
- scheduler: cron trigger at config.EOD_TIME (18:30 daily)
- telegram_bot: /eod → run_eod_pipeline()
- telegram_bot: /digest → run summarizer only (skip EOD review)
No new config constants.

End-to-end test result: [PASS / FAIL — list any failures with file + line]
```
