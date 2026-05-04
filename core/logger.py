"""
core/logger.py — structured logger for all agents and system components.
NEVER use print() or bare logging elsewhere. Always import from here.
"""

import logging
import os

# Ensure logs directory exists
os.makedirs("logs", exist_ok=True)

def _get_logger(name: str, filename: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG)
    handler = logging.FileHandler(f"logs/{filename}", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)
    return logger

_session_logger  = _get_logger("session",  "session.log")
_error_logger    = _get_logger("errors",   "errors.log")
_telegram_logger = _get_logger("telegram", "telegram.log")


def log_session(agent_name: str, event: str, detail: str = "") -> None:
    """Log a normal agent lifecycle event to session.log."""
    msg = f"[{agent_name}] {event}"
    if detail:
        msg += f" | {detail}"
    _session_logger.info(msg)


def log_error(agent_name: str, error: Exception | str, detail: str = "") -> None:
    """Log an error to errors.log."""
    msg = f"[{agent_name}] ERROR: {error}"
    if detail:
        msg += f" | {detail}"
    _error_logger.error(msg)


def log_telegram(user_id: int | str, command: str) -> None:
    """Log an incoming Telegram command to telegram.log."""
    _telegram_logger.info(f"user={user_id} | cmd={command}")
