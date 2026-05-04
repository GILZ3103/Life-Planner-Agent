# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

---

## 5. AutoLife Assistant — Project Context

- 24/7 multi-agent AI chief of staff, Python 3.11+, PC-hosted, controlled entirely via Telegram.
- Entry points: APScheduler (scheduled triggers) + Telegram bot (manual commands) — nothing else.
- Persistence: SQLite at `memory/session_db.sqlite` — nothing important lives in memory only.
- All drafts and outputs land in `outputs/` before any approval action fires.

---

## 6. Folder Map

```
core/           orchestrator, scheduler, telegram_bot, context_store, logger
agents/         morning/, email/, calendar/, research/, content/, web/, review/
skills/
  rules/        email_rules, calendar_rules, priority_rules, content_rules, web_rules
  ai_skills/    urgency_scorer, tone_selector, topic_classifier, conflict_resolver, content_ranker
  decision_engine.py   ← ALWAYS route decisions through here, never inline
tools/          gmail_tool, calendar_tool, drive_tool, search_tool, web_tool
dispatch/       claude_dispatch, task_builder, dispatch_log
prompts/        one .md file per agent — load these, don't inline prompts in code
memory/         context_store.py, session_db.sqlite, user_prefs.json
logs/           session.log, errors.log, telegram.log, dispatch.log
outputs/        briefings/, drafts/, research/, content/, web/
config.py       all timing/threshold constants live here, never inline
```

---

## 7. Safety Rules — Never Violate

1. NEVER auto-send email — drafts only, every send needs `/approve` via Telegram.
2. NEVER auto-delete anything (emails, files, calendar events, DB rows).
3. NEVER auto-publish — content saves to `outputs/` as drafts only.
4. NEVER interact with payment, invoice, or financial systems.
5. NEVER fail silently — all errors must send a Telegram notification with details.
6. NEVER hardcode secrets — all keys/tokens live in `.env` only.
7. NEVER skip the `/yes` gate — every irreversible action pauses for Telegram confirmation.
8. NEVER call Claude AI inline in agents — all AI calls go through `skills/decision_engine.py`.
9. NEVER let agents call each other — inter-agent data flows through `context_store.py` only.
10. NEVER remove the 5-minute timeout — every agent run must have a timeout guard.

---

## 8. Coding Conventions

1. Use `core/logger.py` for all logging — never `print()` or bare `logging`.
2. Every agent logs a timestamped entry to `session.log` at start and end.
3. All exceptions caught at agent level, logged to `errors.log`, sent to Telegram.
4. All AI calls go through `decision_engine.py` — never import `ai_skills/` directly from an agent.
5. All MCP calls go through `tools/` wrappers — never call MCP directly from agent code.
6. Prompts live in `prompts/[agent].md` — never inline multi-line prompt strings in Python.
7. All thresholds and timing constants live in `config.py` — never hardcode them.
8. Agents write to `outputs/[category]/` and `context_store` via defined patterns, not ad-hoc file I/O.
9. Web/Dispatch actions always pass `web_rules.py` validation before any task is built.
10. Telegram bot silently ignores any user ID that is not `ALLOWED_USER_ID` from `.env`.

---

## 9. Agent & Skill Pattern

**Decision routing:**
```
Agent needs judgment
  → decision_engine.py
  → check rules/ first
  → confidence >= AI_SKILL_CONFIDENCE_THRESHOLD (config.py)? → return rule result
  → else → call ai_skills/ module → return result
```

**5 rules (deterministic):** `email_rules`, `calendar_rules`, `priority_rules`, `content_rules`, `web_rules`

**5 AI fallbacks (Claude call, only when rules don't match):** `urgency_scorer`, `tone_selector`, `topic_classifier`, `conflict_resolver`, `content_ranker`

**Inter-agent data flow:**
```python
context_store["key"] = value   # agent writes
value = context_store["key"]   # next agent reads
# agents never import each other
```

**MCP tool wrappers:**

| Purpose | Wrapper |
|---|---|
| Gmail | `tools/gmail_tool.py` |
| Google Calendar | `tools/calendar_tool.py` |
| Google Drive | `tools/drive_tool.py` |
| Web Search | `tools/search_tool.py` |
| Playwright / site control | `tools/web_tool.py` |
| Claude Dispatch | `dispatch/claude_dispatch.py` via `dispatch/task_builder.py` |
