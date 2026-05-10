# /sync — Cross-Session Project Status

## Purpose
Scan everything other Claude Code role sessions have done in this project and surface what's done, what's drifted, and what's still missing. Run this at the start of any role-lead session before wiring hand-offs, or any time you suspect PROJECT.md is out of sync with the codebase.

This is a **read-only audit**. It does not edit any file. It only reports.

---

## What to do when invoked

Run all four scans below in parallel where possible, then synthesize into the report format at the bottom.

### 1. Parse PROJECT.md build phases
Read `PROJECT.md` and extract every checkbox under `## Build Phases`:
- `- [x]` items = claimed complete
- `- [ ]` items = claimed pending

For each item that names a file path (e.g. `Build agents/email/classifier.py`), record the path so we can cross-check it against the filesystem.

### 2. File presence + stub check
Run Glob on these patterns to see what actually exists:
- `agents/**/*.py`
- `tools/*.py`
- `skills/**/*.py`
- `dispatch/*.py`
- `prompts/*.md`

For each non-`__init__.py` file found, do a quick stub check by reading it:
- **Stub** if file is < 20 lines, contains only `pass`, only docstring, or only `raise NotImplementedError`
- **Real** otherwise

Build three sets:
- `BUILT_REAL` = file exists, non-stub
- `BUILT_STUB` = file exists, stub
- `MISSING` = path appears in PROJECT.md but not on disk

### 3. Recent runtime activity
Read the last 80 lines of `logs/session.log`. Group by agent name. Note the last timestamp each agent ran. Flag anything with an error from `logs/errors.log` (last 30 lines).

If `logs/session.log` doesn't exist yet, report "no runtime activity yet."

### 4. Recent commits
Run via Bash: `git log --oneline -25`
Parse to identify which sessions have been committing. Look at file paths in `git log --name-only -10` to attribute commits to roles:
- `core/*` or `config.py` or `PROJECT.md` → role-lead
- `agents/calendar/*` or `skills/rules/calendar_rules.py` → role-calendar
- `agents/email/*` or `tools/gmail_tool.py` → role-email or role-mcp
- `agents/research/*` or `agents/content/*` → role-research
- `agents/web/*` or `dispatch/*` or `tools/web_tool.py` → role-web
- `agents/review/*` → role-eod
- `tools/*` (gmail, calendar, drive, search, web) → role-mcp

---

## Report format

Output exactly this structure. Be terse — no fluff.

```
🔍 AutoLife Sync — <today's date> <time>

## ✅ Done & verified (PROJECT.md ✓ + file real + recent commit)
- <path> — <one-line what it does>
...

## ⚠️ Drift — built but PROJECT.md still unchecked
(These are the most important — update PROJECT.md to reflect reality)
- <path> — committed <date>, PROJECT.md says pending

## 🚧 Stub or skeleton (file exists but minimal — owner session not done)
- <path> — owned by <role>, last touched <date>

## ❌ Missing (PROJECT.md says ✓ but file not found — investigate)
- <path> — claimed complete but absent

## 📋 Not yet started (PROJECT.md unchecked + file missing)
Group by role:
- role-calendar: <files>
- role-web: <files>
- role-mcp: <files>
- role-eod: <files>

## 📊 Runtime activity (last 80 lines of session.log)
- <agent>: last ran <timestamp>, <N runs total in window>
- Errors in window: <count, with one-line summary each>

## 📜 Recent commits (last 25)
- <hash> <date> <subject> — attributed to <role>

## 🎯 Hand-off readiness
For each role, decide:
- ✅ Ready to hand off — all owned files real, no stubs, no errors
- 🚧 In progress — some files real, some stubs
- 📋 Not started — no files committed yet
- ⚠️ Stale — last commit > 7 days ago
```

---

## Don't do these
- Don't read every file end-to-end — first 30 lines is enough for stub detection
- Don't run `git log` on every file — one global `git log --oneline -25` is enough
- Don't edit PROJECT.md based on findings — only report drift, role-lead decides whether to update
- Don't open issues, don't push commits, don't notify Telegram — read-only audit
- Don't include items already covered in CLAUDE.md or trivially derivable from folder structure

---

## When to suggest follow-ups
After the report, if you detect:
- **Drift** (built but unchecked in PROJECT.md) → suggest "Want me to update PROJECT.md to reflect reality?"
- **Missing claimed-complete files** → flag as urgent: "PROJECT.md claims X is done but file is gone — restore from git or update doc?"
- **Stale role** (no commits in 7+ days) → suggest "Should I ping that session?"

Keep follow-up suggestions to one line each. Don't auto-execute them.
