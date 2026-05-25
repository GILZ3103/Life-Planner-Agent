# AutoLife — Email Intelligence Agent

## What This Agent Does

This agent handles the full email lifecycle: reading, classifying, prioritizing, drafting, and linking each email to the right calendar event or note. It does not just sort email — it reasons about what each email means in the context of your schedule and ongoing work, then surfaces actionable decisions.

---

## Intelligence Stack

### 1. Email Triage

Every incoming email is scored on three axes:

| Axis | What it measures | Source |
|---|---|---|
| **Urgency** | Time-sensitivity of the request | `ai_skills/urgency_scorer.py` |
| **Priority** | Importance relative to your known work and contacts | `skills/rules/priority_rules.py` |
| **Action type** | Reply needed / info only / schedule-triggering / skip | `skills/rules/email_rules.py` |

Rules are checked first. AI scoring only fires when rules return no confident match (threshold in `config.py → AI_SKILL_CONFIDENCE_THRESHOLD`).

Output: every email lands in one of four buckets — `urgent`, `reply_needed`, `info_only`, `skip`.

---

### 2. Calendar Alignment

After triage, the agent checks whether an email is connected to an existing or needed calendar event:

- **Pre-meeting emails** — if an email mentions a meeting that exists in your calendar, the agent links them and adds context to the calendar event note.
- **Meeting requests** — if an email is an invite or a scheduling ask, the agent proposes a calendar event and drafts a reply with a suggested time using `tools/calendar_tool.py`.
- **Deadline signals** — if an email mentions a date or deadline, the agent flags the date and optionally proposes a calendar block.

The agent writes linked summaries to `context_store["email_calendar_links"]` so the calendar agent can read them without any direct coupling.

---

### 3. Notes Integration

For emails that carry substantive information (research findings, decisions, briefs, vendor proposals), the agent creates a structured note:

```
Subject: [email subject]
From: [sender]
Date: [received]
Summary: [1–3 sentence AI summary]
Action: [what is required from you]
Calendar link: [linked event ID if any]
Saved to: outputs/drafts/[date]/[email_id].md
```

Notes are saved to `outputs/drafts/` and referenced in the morning briefing. They are not sent anywhere automatically.

---

### 4. Draft Reply Generation

For `reply_needed` emails, the agent generates a draft using:

1. `ai_skills/tone_selector.py` — matches tone to sender relationship and email type
2. `prompts/email_agent.md` — the instruction template for drafting
3. `tools/gmail_tool.py` — saves the draft to Gmail (draft folder, not sent)

Every draft is shown in Telegram before anything is saved. No draft is created without your visibility.

---

## Decision Flow

```
Incoming email
  → email_rules.py (deterministic triage)
      → confident result? → assign bucket
      → not confident? → urgency_scorer.py (AI)
  → calendar_tool.py (check for linked events)
  → if reply needed: tone_selector.py + email_agent.md prompt → draft
  → context_store["email_triage"] = result
  → Telegram notification with summary + action options
```

---

## Telegram Interface

The agent surfaces to you via structured Telegram messages:

**Triage summary (sent after each batch run):**
```
[Email Agent] 09:15
5 new emails processed.
• 1 URGENT — Reply needed: [sender] re: [subject]
• 2 REPLY — Drafts ready
• 2 INFO — Saved to notes
• 0 SKIP

/review_drafts | /approve_all_info | /view_urgent
```

**Individual urgent item:**
```
URGENT — [sender]
Subject: [subject]
Summary: [2-line summary]
Calendar match: [linked event or "none"]
Draft ready: /approve_draft_001 | /reject | /edit
```

---

## What the Agent Knows

The agent reads from `context_store` at the start of each run:

- `user_prefs["known_contacts"]` — for priority scoring
- `user_prefs["current_projects"]` — for topic classification
- `calendar_today` — for detecting meeting-linked emails
- `last_run_timestamp` — to avoid reprocessing

It writes back:

- `email_triage` — full triage results for this batch
- `email_calendar_links` — emails matched to calendar events
- `email_notes` — structured summaries of info-only emails

---

## Files

| File | Role |
|---|---|
| `agents/email/email_agent.py` | Main agent entrypoint |
| `skills/rules/email_rules.py` | Deterministic triage rules |
| `skills/rules/priority_rules.py` | Contact and project priority rules |
| `skills/ai_skills/urgency_scorer.py` | AI urgency scoring fallback |
| `skills/ai_skills/tone_selector.py` | AI tone matching for drafts |
| `tools/gmail_tool.py` | Gmail read/draft wrapper |
| `tools/calendar_tool.py` | Calendar lookup and event creation |
| `prompts/email_agent.md` | Draft generation prompt template |
| `outputs/drafts/` | All generated draft notes |

---

## Constraints

- Reads email on a schedule defined in `config.py → EMAIL_CHECK_INTERVAL_MINUTES`
- Never sends — only saves drafts to Gmail draft folder
- Never deletes emails
- Every AI call routes through `skills/decision_engine.py`
- Timeout guard: `config.py → AGENT_TIMEOUT_SECONDS` (max 5 minutes per run)
- Errors logged to `logs/errors.log` and pushed to Telegram immediately
