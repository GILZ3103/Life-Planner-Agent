"""
dispatch/claude_dispatch.py — Anthropic SDK client for Claude Dispatch.
Fires one API call per approved web action. Uses prompt caching on the stable
system prompt so repeated dispatches share the cached prefix.

Model: claude-opus-4-7 (no temperature/top_p — both 400 on Opus 4.7).
Caching: cache_control on system prompt (ephemeral, 5-min TTL).
Key:  ANTHROPIC_API_KEY in .env.
"""

import os
from pathlib import Path

import anthropic

from core.logger import log_session, log_error
from dispatch.dispatch_log import log_dispatch
import config

_client: anthropic.AsyncAnthropic | None = None


def _get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Add it to .env before using Claude Dispatch."
            )
        _client = anthropic.AsyncAnthropic(api_key=api_key)
    return _client


def _load_system_prompt() -> str:
    path = Path("prompts/web_controller.md")
    if path.exists():
        return path.read_text(encoding="utf-8")
    return (
        "You are an autonomous web automation agent. "
        "You receive structured task payloads describing site changes. "
        "Analyse the task, confirm you understand it, and describe how you would "
        "execute it step-by-step. Be precise, concise, and safety-conscious."
    )


async def dispatch_task(task_payload: dict) -> dict:
    """
    Fire one Anthropic API call for the given task_payload.
    Returns {"success": bool, "output": str, "usage": dict, "payload": dict}.
    Retries up to config.WEB_DISPATCH_MAX_RETRIES times on transient errors.
    All calls are logged to logs/dispatch.log via dispatch_log.
    """
    action = task_payload.get("action", "unknown")
    log_session("claude_dispatch", "started", f"action={action} task_id={task_payload.get('task_id')}")

    client = _get_client()
    system_prompt = _load_system_prompt()
    task_text = task_payload.get("description", str(task_payload))

    last_error: Exception | None = None

    for attempt in range(config.WEB_DISPATCH_MAX_RETRIES + 1):
        try:
            response = await client.messages.create(
                model=config.WEB_DISPATCH_MODEL,
                max_tokens=config.WEB_DISPATCH_MAX_TOKENS,
                system=[
                    {
                        "type": "text",
                        "text": system_prompt,
                        # Cache the stable system prompt — saves cost on repeated dispatches.
                        # Below ~4096 tokens the cache won't write but no error is raised.
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[
                    {
                        "role": "user",
                        "content": (
                            f"Execute this approved web action:\n\n"
                            f"Action: {task_payload.get('action')}\n"
                            f"Target page: {task_payload.get('target_page') or '(site-wide)'}\n"
                            f"Params: {task_payload.get('params', {})}\n"
                            f"Task ID: {task_payload.get('task_id')}\n\n"
                            f"Description: {task_text}\n\n"
                            f"Describe the exact steps you would take to complete this action "
                            f"safely. This action has already been validated and approved by "
                            f"the user via /yes."
                        ),
                    }
                ],
            )

            output_text = next(
                (b.text for b in response.content if b.type == "text"), ""
            )
            usage = response.usage
            result = {
                "success": True,
                "output": output_text,
                "usage": {
                    "input_tokens": usage.input_tokens,
                    "output_tokens": usage.output_tokens,
                    "cache_read": getattr(usage, "cache_read_input_tokens", 0) or 0,
                    "cache_creation": getattr(usage, "cache_creation_input_tokens", 0) or 0,
                },
                "payload": task_payload,
            }
            log_dispatch(task_payload, result)
            log_session(
                "claude_dispatch",
                "completed",
                f"task_id={task_payload.get('task_id')} "
                f"output_tokens={usage.output_tokens} "
                f"cache_read={result['usage']['cache_read']}",
            )
            return result

        except anthropic.APIStatusError as e:
            last_error = e
            log_error("claude_dispatch", e, f"attempt={attempt + 1}/{config.WEB_DISPATCH_MAX_RETRIES + 1}")
            if e.status_code < 500:
                # 4xx errors won't improve with retries
                break
        except anthropic.APIConnectionError as e:
            last_error = e
            log_error("claude_dispatch", e, f"attempt={attempt + 1} connection error")

    error_result = {
        "success": False,
        "error": str(last_error),
        "output": "",
        "usage": {},
        "payload": task_payload,
    }
    log_dispatch(task_payload, error_result)
    log_session("claude_dispatch", "failed", f"task_id={task_payload.get('task_id')} error={last_error}")
    return error_result
