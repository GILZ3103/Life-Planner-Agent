"""
dispatch/dispatch_log.py — append-only logger for every Claude Dispatch call + result.
Writes to logs/dispatch.log. Never modifies or deletes entries.
"""

import json
import logging
import os

os.makedirs("logs", exist_ok=True)

_logger: logging.Logger | None = None


def _get_logger() -> logging.Logger:
    global _logger
    if _logger is None:
        _logger = logging.getLogger("dispatch")
        if not _logger.handlers:
            _logger.setLevel(logging.DEBUG)
            handler = logging.FileHandler("logs/dispatch.log", encoding="utf-8")
            handler.setFormatter(
                logging.Formatter("%(asctime)s | %(message)s")
            )
            _logger.addHandler(handler)
    return _logger


def log_dispatch(payload: dict, result: dict) -> None:
    """Append one structured entry per dispatch call. Never raises."""
    try:
        entry = {
            "task_id": payload.get("task_id"),
            "action": payload.get("action"),
            "target": payload.get("target_page"),
            "success": result.get("success"),
            "error": result.get("error"),
            "output_preview": (result.get("output") or "")[:200],
            "cache_read_tokens": (result.get("usage") or {}).get("cache_read", 0),
        }
        _get_logger().info(json.dumps(entry))
    except Exception:
        pass  # dispatch log must never crash the caller
