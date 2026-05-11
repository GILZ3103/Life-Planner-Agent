# config.py — all constants live here, never hardcode these elsewhere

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
MAX_SEARCH_RESULTS            = 5
RESEARCH_MAX_SOURCES          = 5
VALID_CONTENT_FORMATS         = ["linkedin", "twitter", "email", "blog"]
BACK_TO_BACK_THRESHOLD_MIN    = 10
BUFFER_MIN_BETWEEN            = 15
MAX_MEETINGS_PER_DAY          = 6
MEETING_PREP_LEAD_TIME_MIN    = 60
WEB_DISPATCH_MAX_RETRIES      = 2
WEB_PROTECTED_PAGES           = ["home", "404", "privacy-policy", "terms"]
WEB_DISPATCH_TIMEOUT_SECONDS  = 600
WEB_DISPATCH_MODEL            = "claude-opus-4-7"
WEB_DISPATCH_MAX_TOKENS       = 16000
