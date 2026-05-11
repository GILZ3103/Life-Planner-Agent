# AutoLife Assistant
> A 24/7 multi-agent AI chief of staff that runs on your PC, connects to your real tools via MCP, and is fully controllable from your phone via Telegram. Includes Claude Dispatch for autonomous website control.

---

## Hard Limitations & Non-Negotiables

These rules are absolute. Claude Code must enforce them at all times, no exceptions.

### Safety Limits
- **NO auto-send.** Draft Agent and Follow-up Agent NEVER send emails automatically. Every outgoing email requires explicit `/approve` from you via Telegram before it is sent.
- **NO auto-delete.** No agent has permission to delete any email, file, calendar event, or data of any kind. Ever.
- **NO auto-publish.** Writer, Editor, and Web Control Agents save drafts only. Nothing is published or posted without your explicit command.
- **NO financial actions.** No agent may interact with any payment system, invoice tool, or financial data.
- **NO silent failures.** If any agent fails, errors, or times out — it MUST send a Telegram notification with the error details. It cannot fail quietly.
- **NO data leaving the system.** All outputs stay local (PC) or in your own Google Drive. Nothing is sent to third-party services beyond the defined MCP connections.

### Operational Limits
- Every irreversible action (send email, create calendar event, save to Drive, publish to website) must send a **Telegram confirmation** and wait for `/yes` or `/no` before proceeding.
- Each agent run must be **logged with a timestamp** to `logs/session.log`.
- The system must be **restartable without data loss** — all session state is persisted to SQLite, not held in memory only.
- If the PC restarts, the scheduler must **auto-resume on boot** without manual intervention (via PM2 or systemd).
- Maximum agent timeout: **5 minutes per agent**. If exceeded, agent is killed and Telegram is notified.
- Agents run **sequentially within a pipeline**, not in parallel, to avoid MCP rate limits.
- Telegram bot only responds to **your personal Telegram user ID**. All other users are silently ignored.

---

## What It Does

AutoLife Assistant is a persistent, always-on multi-agent system running on your PC. It wakes up on scheduled triggers or on your Telegram commands, activates the right team of agents, connects to your real tools through MCP, and delivers results back to you on your phone.

**You interact with it entirely through Telegram.** You can trigger modes, approve actions, ask questions, and check system status from anywhere, on any device.

**You can also control your website directly from Telegram via Claude Dispatch** — deploying content, triggering site actions, and managing pages without touching a dashboard.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.11+ |
| AI backbone | Claude Code (Claude Pro — no extra API cost) |
| Website dispatch | Claude Dispatch (Anthropic SDK — autonomous agent tasks) |
| Phone control | Telegram Bot (python-telegram-bot) |
| Scheduler | APScheduler (runs 24/7 cron triggers) |
| MCP connections | Gmail, Google Calendar, Google Drive, Web Search |
| Website MCP | Playwright MCP (browser automation for site control) |
| Decision engine | Rules-first + Claude AI fallback |
| Persistence | SQLite (session state) + JSON logs |
| Process manager | PM2 or systemd (auto-restart on crash or reboot) |
| Notifications | Telegram (all outputs, errors, confirmations) |

---

## Folder Structure

```
autolife/
│
├── PROJECT.md                    ← This file
├── README.md                     ← Setup and run guide
├── .env                          ← Secrets: Telegram token, MCP config (git-ignored)
├── .gitignore
├── requirements.txt
│
├── main.py                       ← Entry point — starts scheduler + Telegram bot
├── config.py                     ← Global settings: timezone, tone, thresholds
│
├── core/
│   ├── orchestrator.py           ← Routes intent → activates agents in sequence
│   ├── scheduler.py              ← 24/7 APScheduler triggers
│   ├── telegram_bot.py           ← Receives commands, sends results to phone
│   ├── context_store.py          ← Shared memory: agents pass data through here
│   └── logger.py                 ← Structured logging to logs/
│
├── agents/
│   │
│   ├── morning/
│   │   ├── scout.py              ← Scans Gmail + Calendar for the day
│   │   └── briefing.py           ← Builds prioritised daily summary
│   │
│   ├── email/
│   │   ├── classifier.py         ← Sorts emails: urgent / reply / FYI / spam
│   │   ├── draft.py              ← Writes smart reply drafts (never auto-sends)
│   │   └── followup.py           ← Tracks unanswered sent emails
│   │
│   ├── calendar/
│   │   ├── planner.py            ← Optimises weekly schedule, flags conflicts
│   │   └── meeting_prep.py       ← Auto-triggered 1hr before each meeting
│   │
│   ├── research/
│   │   ├── research.py           ← Multi-source deep dive on any topic
│   │   └── critic.py             ← Fact-checks and challenges findings
│   │
│   ├── content/
│   │   ├── writer.py             ← Drafts posts, articles, newsletters
│   │   └── editor.py             ← Polishes and finalises content
│   │
│   ├── web/
│   │   ├── web_controller.py     ← Claude Dispatch: sends autonomous tasks to website
│   │   ├── page_manager.py       ← Create, update, unpublish pages via Playwright MCP
│   │   └── site_reporter.py      ← Fetches site stats, uptime, last-changed pages
│   │
│   └── review/
│       ├── eod_review.py         ← End-of-day wrap-up and progress check
│       └── summarizer.py         ← Daily digest from all session outputs
│
├── skills/
│   ├── README.md                 ← How to write and register a new skill
│   ├── decision_engine.py        ← Master router: rules first, AI fallback
│   │
│   ├── rules/
│   │   ├── email_rules.py        ← VIP senders, urgent keywords, patterns
│   │   ├── calendar_rules.py     ← Back-to-back thresholds, buffer preferences
│   │   ├── priority_rules.py     ← Deadline proximity, project weights
│   │   ├── content_rules.py      ← Word limits, tone defaults per platform
│   │   └── web_rules.py          ← Allowed actions, protected pages, publish rules
│   │
│   └── ai_skills/
│       ├── urgency_scorer.py     ← Scores email urgency 1–10 with reasoning
│       ├── tone_selector.py      ← Picks reply tone based on thread context
│       ├── topic_classifier.py   ← Labels research topic for search strategy
│       ├── conflict_resolver.py  ← Resolves schedule conflicts intelligently
│       └── content_ranker.py     ← Scores content drafts before output
│
├── tools/
│   ├── gmail_tool.py             ← Gmail MCP wrapper (read, search, draft)
│   ├── calendar_tool.py          ← Google Calendar MCP wrapper
│   ├── drive_tool.py             ← Google Drive MCP wrapper
│   ├── search_tool.py            ← Web search wrapper
│   └── web_tool.py               ← Playwright MCP wrapper for website control
│
├── dispatch/
│   ├── claude_dispatch.py        ← Anthropic SDK client — dispatches agent tasks
│   ├── task_builder.py           ← Builds structured task payloads for Claude Dispatch
│   └── dispatch_log.py           ← Logs every dispatched task + result
│
├── prompts/
│   ├── scout.md
│   ├── briefing.md
│   ├── classifier.md
│   ├── draft.md
│   ├── followup.md
│   ├── planner.md
│   ├── meeting_prep.md
│   ├── research.md
│   ├── critic.md
│   ├── writer.md
│   ├── editor.md
│   ├── web_controller.md         ← Prompt template for website dispatch tasks
│   ├── page_manager.md
│   ├── site_reporter.md
│   ├── eod_review.md
│   └── summarizer.md
│
├── memory/
│   ├── context_store.py          ← In-session agent-to-agent data passing
│   ├── session_db.sqlite         ← Persistent state (survives restarts)
│   └── user_prefs.json           ← Your personal preferences and custom rules
│
├── logs/
│   ├── session.log               ← Every agent run, timestamped
│   ├── errors.log                ← All failures and exceptions
│   ├── telegram.log              ← All Telegram commands received
│   └── dispatch.log              ← All Claude Dispatch task calls + results
│
└── outputs/
    ├── briefings/                ← Morning briefs, EOD reports
    ├── drafts/                   ← Email drafts awaiting your approval
    ├── research/                 ← Research reports
    ├── content/                  ← Written content drafts
    └── web/                      ← Website change previews awaiting /approve
```

---

## Agents Reference

### Orchestrator
**File:** `core/orchestrator.py`
**Role:** Receives intent from Telegram or scheduler, consults the decision engine, activates agents in sequence, returns consolidated output to Telegram.

---

### Morning Agents

#### Scout Agent
**File:** `agents/morning/scout.py`
**Role:** Pulls today's raw emails and calendar events as the data foundation for all other agents.
**MCP:** Gmail, Google Calendar
**Output:** `context_store["raw_emails"]`, `context_store["calendar_events"]`

#### Briefing Agent
**File:** `agents/morning/briefing.py`
**Role:** Turns Scout's raw data into a clean, prioritised morning brief sent to Telegram.
**Skills used:** `priority_rules.py` → if tie, `urgency_scorer.py`
**Output:** Morning brief → Telegram + saved to `outputs/briefings/`

---

### Email Agents

#### Classifier Agent
**File:** `agents/email/classifier.py`
**Role:** Categorises every unread email: 🔴 Urgent / 🟡 Reply needed / 🔵 FYI / ⚫ Newsletter.
**Skills used:** `email_rules.py` first → if no match, `urgency_scorer.py`
**Output:** `context_store["classified_emails"]` + Telegram summary

#### Draft Agent
**File:** `agents/email/draft.py`
**Role:** Writes reply drafts for "Reply needed" emails. Saves drafts only. Never sends.
**Skills used:** `tone_selector.py` (formal / casual / assertive based on thread)
**Output:** Draft files in `outputs/drafts/` + Telegram preview with `/approve_[id]` button

#### Follow-up Agent
**File:** `agents/email/followup.py`
**Role:** Scans Sent folder for emails with no reply after N days. Drafts gentle follow-ups.
**Skills used:** `email_rules.py` (VIP contacts get shorter threshold)
**Output:** Follow-up drafts → Telegram with `/approve_followup_[id]` button

---

### Calendar Agents

#### Planner Agent
**File:** `agents/calendar/planner.py`
**Role:** Reviews the week, detects conflicts and overloaded days, suggests reschedules.
**Skills used:** `calendar_rules.py` → `conflict_resolver.py` for AI-assisted slot picking
**Output:** Schedule recommendations → Telegram + saved to `outputs/briefings/`

#### Meeting Prep Agent
**File:** `agents/calendar/meeting_prep.py`
**Role:** Auto-triggered 1 hour before each calendar event. Builds a one-page briefing packet.
**MCP:** Gmail, Calendar, Drive, Web Search
**Skills used:** `topic_classifier.py` (determines research angle)
**Output:** Meeting brief → Telegram push + saved to `outputs/briefings/`

---

### Research Agents

#### Research Agent
**File:** `agents/research/research.py`
**Role:** Multi-source deep dive on any topic you request via Telegram.
**MCP:** Web Search, Google Drive
**Skills used:** `topic_classifier.py` (adjusts search strategy by domain)
**Output:** `context_store["research_notes"]` → passed to Critic Agent

#### Critic Agent
**File:** `agents/research/critic.py`
**Role:** Challenges Research Agent's findings. Flags gaps, weak sources, contradictions.
**Output:** Verified report → Telegram + saved to `outputs/research/`

---

### Content Agents

#### Writer Agent
**File:** `agents/content/writer.py`
**Role:** Drafts content from a raw idea. Formats: LinkedIn, blog post, newsletter, Twitter thread.
**Skills used:** `content_rules.py` (format constraints) → `content_ranker.py` (scores before passing to Editor)
**Output:** `context_store["draft_content"]` → passed to Editor Agent

#### Editor Agent
**File:** `agents/content/editor.py`
**Role:** Polishes the Writer's draft. Checks tone, clarity, CTA, and platform fit.
**Skills used:** `content_rules.py`, `tone_selector.py`
**Output:** Final draft → Telegram + saved to `outputs/content/`

---

### Web Agents (Claude Dispatch)

#### Web Controller Agent
**File:** `agents/web/web_controller.py`
**Role:** The main entry point for all website actions from Telegram. Validates the requested action against `web_rules.py`, builds a task payload, and dispatches it to Claude via the Anthropic SDK. Acts as a safety gatekeeper — no dispatch fires without passing rules check + Telegram `/yes`.
**Dispatch:** `dispatch/claude_dispatch.py`
**Skills used:** `web_rules.py` (allowed actions, protected pages)
**Output:** Action preview → Telegram with `/yes` or `/no` confirmation. On approval, dispatches task and reports result.

#### Page Manager Agent
**File:** `agents/web/page_manager.py`
**Role:** Executes approved website actions via Playwright MCP — create pages, update content blocks, change metadata, toggle publish state.
**MCP:** Playwright (browser automation)
**Skills used:** `web_rules.py` (protected page guard — never touches pages on the protected list)
**Output:** Change confirmation + before/after snapshot → Telegram + saved to `outputs/web/`

#### Site Reporter Agent
**File:** `agents/web/site_reporter.py`
**Role:** Pulls a snapshot of site status on demand — last-published pages, any broken links, uptime ping, recent changes log.
**MCP:** Web Search, Playwright
**Output:** Site report → Telegram

---

### Review Agents

#### EOD Review Agent
**File:** `agents/review/eod_review.py`
**Role:** Compares planned vs completed. Flags unfinished tasks. Sets up tomorrow's priorities.
**MCP:** Google Calendar, Google Drive
**Skills used:** `priority_rules.py`
**Output:** EOD report → Telegram + saved to `outputs/briefings/`

#### Summarizer Agent
**File:** `agents/review/summarizer.py`
**Role:** Reads all session outputs and produces one concise daily digest.
**Output:** Daily digest → Telegram message

---

## Claude Dispatch — How It Works

Claude Dispatch uses the Anthropic SDK to fire autonomous agent tasks at your website programmatically. You give the instruction via Telegram, the Web Controller validates it, you confirm, and Dispatch handles the rest.

```
Telegram: /web update homepage hero "New headline text"
        ↓
Web Controller: check web_rules.py (is homepage on protected list? is action allowed?)
        ↓
Task Builder: constructs structured task payload
        ↓
Telegram: preview sent → waiting for /yes or /no
        ↓
/yes confirmed
        ↓
claude_dispatch.py: fires SDK call → autonomous agent executes on site
        ↓
Result + before/after snapshot → Telegram + outputs/web/
        ↓
Logged to logs/dispatch.log
```

### Web Telegram Commands
| Command | What it does |
|---|---|
| `/web status` | Site reporter — current state of your site |
| `/web update [page] [field] [value]` | Update a content field on a page |
| `/web publish [page]` | Toggle a draft page to published (requires /yes) |
| `/web unpublish [page]` | Toggle a published page to draft (requires /yes) |
| `/web new [page-name] [template]` | Create a new page from a template |
| `/web list` | List all pages and their published state |

### Web Rules (skills/rules/web_rules.py)
```python
PROTECTED_PAGES = ["home", "404", "privacy-policy", "terms"]
ALLOWED_ACTIONS = ["update_content", "publish", "unpublish", "create_page", "list_pages"]
MAX_CHANGES_PER_DISPATCH = 1  # One change per confirmed action — no batch edits

def validate_action(action, target_page):
    if target_page in PROTECTED_PAGES and action != "update_content":
        return False, "Protected page — only content updates allowed, not publish/unpublish/delete"
    if action not in ALLOWED_ACTIONS:
        return False, f"Action '{action}' not in allowed list"
    return True, "OK"
```

---

## Skills & Decision Engine

### How It Works

Every agent that needs a judgment call passes the decision to `skills/decision_engine.py` before touching Claude AI. Rules are fast and free. AI is only called when rules cannot confidently decide.

```
Agent needs a decision
        ↓
Decision Engine: check rules/ first
        ↓
Rule matches with confidence > threshold?
    → Use it. Done. Fast. Free.
        ↓
No match or confidence too low?
    → Call ai_skills/ (Claude scores / classifies)
        ↓
Return decision back to agent
```

### Rules (skills/rules/)

| File | What it controls |
|---|---|
| `email_rules.py` | VIP senders, urgent keywords, auto-archive patterns |
| `calendar_rules.py` | Back-to-back limits, buffer time preferences |
| `priority_rules.py` | Deadline proximity scoring, project importance weights |
| `content_rules.py` | Word limits, tone defaults, hashtag rules per platform |
| `web_rules.py` | Allowed site actions, protected pages, publish safety guards |

### AI Skills (skills/ai_skills/)

| File | What it does |
|---|---|
| `urgency_scorer.py` | Scores email urgency 1–10 with reasoning |
| `tone_selector.py` | Picks reply tone: formal / casual / assertive / empathetic |
| `topic_classifier.py` | Labels topic for targeted search strategy |
| `conflict_resolver.py` | Picks best reschedule slot given full context |
| `content_ranker.py` | Scores content draft 1–10 on clarity, engagement, CTA |
| `brief_builder.py` | Synthesises content brief (angle / audience / key points / hooks) from research notes |
| `outline_generator.py` | Generates content outline by format (LinkedIn / Twitter / email / blog) |

---

## Telegram Bot — Command Reference

### Trigger Commands
| Command | What it does |
|---|---|
| `/morning` | Full morning pipeline |
| `/email` | Email agents only |
| `/plan` | Calendar planner |
| `/prep [meeting name]` | Meeting prep for a specific meeting |
| `/research [topic]` | Deep dive research |
| `/write [idea] [format]` | Draft content |
| `/eod` | End-of-day review |
| `/digest` | Today's full summary |

### Website Commands (Claude Dispatch)
| Command | What it does |
|---|---|
| `/web status` | Pull current site snapshot |
| `/web update [page] [field] [value]` | Update page content (requires /yes) |
| `/web publish [page]` | Publish a draft page (requires /yes) |
| `/web unpublish [page]` | Unpublish a live page (requires /yes) |
| `/web new [name] [template]` | Create a new page (requires /yes) |
| `/web list` | List all pages and publish states |

### Control Commands
| Command | What it does |
|---|---|
| `/approve [id]` | Approve a pending draft or action |
| `/reject [id]` | Reject and discard a pending item |
| `/yes` | Confirm the last pending irreversible action |
| `/no` | Cancel the last pending irreversible action |
| `/status` | Show running agents and scheduler state |
| `/pause` | Pause all scheduled triggers |
| `/resume` | Resume scheduled triggers |
| `/log` | Show last 20 lines of session.log |
| `/help` | Show all commands |

### Auto-Pushed Notifications
- Morning brief (default: 7:30am)
- Meeting prep alert (1 hour before each calendar event)
- Midday email digest (default: 12:00pm)
- Afternoon email check (default: 5:00pm)
- EOD review (default: 6:30pm)
- Any agent error or timeout
- Any draft awaiting your `/approve`
- Any web action awaiting your `/yes`

---

## 24/7 Scheduler — Default Triggers

| Time | Trigger | Agents activated |
|---|---|---|
| 07:30 daily | Morning run | Scout, Briefing, Classifier, Planner |
| 1hr before each meeting | Auto meeting prep | Meeting Prep Agent |
| 12:00 daily | Midday email check | Classifier, Draft |
| 17:00 daily | Afternoon email check | Classifier, Follow-up |
| 18:30 daily | EOD run | EOD Review, Summarizer |
| Every 30 min | Urgent email watch | Classifier (urgent only) |
| On Telegram command | Manual trigger | Any agent, on demand |

All times use your local timezone — set `TIMEZONE` in `config.py`.

---

## Agent Communication Flow

Agents never call each other directly. All data flows through `context_store.py`.

```
Scheduler trigger or Telegram command
        ↓
Orchestrator reads intent
        ↓
Activates agents in sequence:

Scout ──────────────→ context_store["raw_emails"]
                                      ↓
                             Classifier ──→ context_store["classified_emails"]
                                                          ↓
                                                 Draft Agent ──→ outputs/drafts/
                                                                        ↓
                                                   Telegram: /approve_[id] pending

Scout ──────────────→ context_store["calendar_events"]
                                      ↓
                             Briefing Agent ──→ Telegram morning brief

Research ───────────→ context_store["research_notes"]
                                      ↓
                             Critic Agent ──→ outputs/research/

Writer ─────────────→ context_store["draft_content"]
                                      ↓
                             Editor Agent ──→ outputs/content/

Telegram /web cmd ──→ Web Controller ──→ Claude Dispatch ──→ Page Manager
                                      ↓
                             outputs/web/ + Telegram confirmation

All outputs ────────→ context_store["session_outputs"]
                                      ↓
                             Summarizer ──→ Telegram daily digest
```

---

## Build Phases

### Phase 1 — Core Infrastructure (Week 1)
- [x] Create full folder structure
- [x] Set up `.env` with Telegram bot token + MCP credentials
- [x] Build `core/logger.py`
- [x] Build `core/context_store.py` with SQLite persistence
- [x] Build `core/telegram_bot.py` — basic command receive + send
- [x] Build `core/orchestrator.py` — skeleton routing only
- [x] Build `core/scheduler.py` — APScheduler with morning trigger
- [ ] Set up auto-restart on reboot (Windows Task Scheduler or NSSM)
- [x] ✅ Test: `/status` on Telegram returns a response — CONFIRMED

### Phase 2 — First Working Pipeline (Week 1-2)
- [x] Build `tools/gmail_tool.py` (mock data — real MCP wired in Phase 3)
- [x] Build `tools/calendar_tool.py` (mock data — real MCP wired in Phase 4)
- [x] Build `agents/morning/scout.py`
- [x] Build `agents/morning/briefing.py`
- [x] Build `skills/rules/priority_rules.py`
- [x] ✅ Test: `/morning` on Telegram → morning brief received on phone — CONFIRMED

### Phase 3 — Email Layer (Week 2)
- [x] Build `agents/email/classifier.py`
- [x] Build `skills/rules/email_rules.py`
- [x] Build `skills/ai_skills/urgency_scorer.py` (placeholder — Claude subprocess wired later)
- [x] Build `skills/decision_engine.py` with rules-first logic
- [x] Build `agents/email/draft.py` with Telegram approval flow
- [x] Build `agents/email/followup.py`
- [ ] Wire real Gmail MCP into `tools/gmail_tool.py`
- [ ] ✅ Test: Draft appears on Telegram with `/approve_[id]` button

### Phase 4 — Calendar Layer (Week 3)
- [ ] Build `agents/calendar/planner.py`
- [ ] Build `skills/rules/calendar_rules.py`
- [ ] Build `skills/ai_skills/conflict_resolver.py`
- [ ] Build `agents/calendar/meeting_prep.py`
- [ ] Add auto-trigger: 1 hour before each calendar event
- [ ] ✅ Test: Meeting brief pushed to phone 1hr before a real meeting

### Phase 5 — Research + Content (Week 3-4)
- [x] Build `tools/search_tool.py`
- [x] Build `tools/drive_tool.py`
- [x] Build `agents/research/research.py`
- [x] Build `agents/research/critic.py` *(placeholder critique — AI wired later)*
- [x] Build `skills/ai_skills/topic_classifier.py` *(placeholder)*
- [x] Build `agents/content/writer.py`
- [x] Build `agents/content/editor.py` *(placeholder polish — AI wired later)*
- [x] Build `skills/rules/content_rules.py`
- [x] Build `skills/ai_skills/content_ranker.py` *(placeholder)*
- [ ] ✅ Test: `/research AI agents 2026` → verified report on phone

### Phase 6 — Web Control via Claude Dispatch (Week 4)
- [ ] Build `tools/web_tool.py` (Playwright MCP wrapper)
- [ ] Build `dispatch/claude_dispatch.py` (Anthropic SDK client)
- [ ] Build `dispatch/task_builder.py`
- [ ] Build `dispatch/dispatch_log.py`
- [ ] Build `skills/rules/web_rules.py`
- [ ] Build `agents/web/web_controller.py` with Telegram `/yes` gate
- [ ] Build `agents/web/page_manager.py`
- [ ] Build `agents/web/site_reporter.py`
- [ ] Wire `/web` commands into `core/telegram_bot.py`
- [ ] ✅ Test: `/web status` → site snapshot on phone; `/web update` → change applied after /yes

### Phase 7 — Closing the Loop (Week 4-5)
- [x] Build `agents/review/eod_review.py`
- [x] Build `agents/review/summarizer.py`
- [ ] Full 24h end-to-end test (morning → midday → EOD)
- [ ] Tune all scheduler times in `config.py`
- [ ] Populate `memory/user_prefs.json` with personal rules
- [ ] Final error handling pass across all agents
- [ ] ✅ Test: Full day runs without any manual intervention

### Phase 8 — Polish (Ongoing)
- [ ] Rich Telegram formatting (bold, tables, inline buttons)
- [ ] Add `/pause` and `/resume` for scheduler control from phone
- [ ] Add more custom rules to `skills/rules/` based on real usage
- [ ] Competitor monitoring agent (weekly)
- [ ] Weekly newsletter auto-drafter (Friday)
- [ ] Optional web dashboard for browsing outputs in browser

---

## Config Reference (config.py)

```python
TIMEZONE                      = "Asia/Kuala_Lumpur"
MORNING_BRIEF_TIME            = "07:30"
MIDDAY_EMAIL_TIME             = "12:00"
AFTERNOON_EMAIL_TIME          = "17:00"
EOD_TIME                      = "18:30"
EMAIL_CHECK_INTERVAL_MIN      = 30
FOLLOWUP_THRESHOLD_DAYS       = 3
VIP_FOLLOWUP_THRESHOLD_DAYS   = 1
AGENT_TIMEOUT_SECONDS         = 300
AI_SKILL_CONFIDENCE_THRESHOLD = 0.7
MAX_DRAFTS_PER_RUN            = 10
DEFAULT_CONTENT_TONE          = "professional-casual"
WEB_DISPATCH_MAX_RETRIES      = 2
WEB_PROTECTED_PAGES           = ["home", "404", "privacy-policy", "terms"]
```

---

## Security Notes

- `.env` is git-ignored. Never commit tokens or API keys.
- Telegram bot ignores all messages except from your personal `ALLOWED_USER_ID` (set in `.env`).
- MCP credentials live in `.env` only — never hardcoded anywhere.
- SQLite database is local only — never synced to any cloud.
- All outputs are local by default. Only explicit Drive saves leave the machine.
- Claude Dispatch API key stored in `.env` only. Dispatch calls are logged to `logs/dispatch.log`.
- Web changes require explicit Telegram `/yes` — no web action fires automatically.

---

## Future Backlog

- Slack MCP integration
- Voice commands via Telegram voice messages (Whisper transcription)
- Project kickoff agent (new client → folder + brief + calendar + email)
- Learning accelerator agent (study plan + calendar blocking)
- Competitor monitoring agent (weekly scan)
- WhatsApp bridge (alternative to Telegram if needed)
- Simple web dashboard to browse all outputs in browser
- Extend Claude Dispatch to support multi-page batch jobs (with per-page /yes gates)

---

*Version: 0.4 — May 2026*
*Stack: Python 3.11 + Claude Code + Claude Dispatch + Telegram Bot + APScheduler + MCP + Playwright + SQLite*
