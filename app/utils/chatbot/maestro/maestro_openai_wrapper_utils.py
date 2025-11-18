# app/utils/chatbot/maestro/maestro_openai_wrapper_utils.py
# -*- coding: utf-8 -*-
"""
Compatibility wrapper for OpenAI helper utilities (Maestro).

Provides a simplified interface that matches the expected signature
from persona / HR Assistant modules:

logger = logging.getLogger(__name__)

    complete_chat({"system": "...", "user": "..."})
    complete_chat_stream({"system": "...", "user": "..."})

This module is:
- Auto-discoverable by utils_registry (name ends with `_utils.py`)
- Registered under the namespace: "chatbot.maestro.openai"
"""

from __future__ import annotations

import logging

from typing import Any, Dict, Generator
from logging import getLogger

from flask import current_app

log = getLogger(__name__)

# ---------------------------------------------------------------------------
# Core wrapper functions
# ---------------------------------------------------------------------------


def _build_messages_from_prompt(prompt_dict: Dict[str, Any]) -> list[Dict[str, str]]:
    """
    Convert a {"system": ..., "user": ...} style dict into OpenAI messages.
    Coerces values to strings and filters out empty/null entries.
    """
    messages: list[Dict[str, str]] = []

    system_val = prompt_dict.get("system")
    if system_val:
        messages.append(
            {
                "role": "system",
                "content": str(system_val),
            }
        )

    user_val = prompt_dict.get("user")
    if user_val:
        messages.append(
            {
                "role": "user",
                "content": str(user_val),
            }
        )

    return messages


def _extract_usage(result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Best-effort extraction of usage from the underlying OpenAI response.

    Normalizes to:
        {
            "model": ...,
            "prompt_tokens": int | 0,
            "completion_tokens": int | 0,
            "total_tokens": int | 0,
        }
    """
    usage = {
        "model": result.get("model", "unknown"),
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
    }

    raw = result.get("raw")
    if raw is None:
        return usage

    try:
        # Newer clients: resp.usage.prompt_tokens / completion_tokens / total_tokens
        if hasattr(raw, "usage"):
            u = raw.usage
            # usage may be a simple object or dict-like
            prompt_tokens = getattr(u, "prompt_tokens", None) or getattr(u, "input_tokens", None)
            completion_tokens = getattr(u, "completion_tokens", None) or getattr(
                u, "output_tokens", None
            )
            total_tokens = getattr(u, "total_tokens", None)

            if isinstance(getattr(u, "model_extra", None), dict):
                # Some client variants store extra info here; ignore for now
                pass

            if isinstance(prompt_tokens, int):
                usage["prompt_tokens"] = prompt_tokens
            if isinstance(completion_tokens, int):
                usage["completion_tokens"] = completion_tokens
            if isinstance(total_tokens, int):
                usage["total_tokens"] = total_tokens

        # Legacy dict-style response: resp["usage"]
        elif isinstance(raw, dict) and "usage" in raw:
            u = raw.get("usage") or {}
            if isinstance(u, dict):
                usage["prompt_tokens"] = int(u.get("prompt_tokens", 0) or 0)
                usage["completion_tokens"] = int(u.get("completion_tokens", 0) or 0)
                usage["total_tokens"] = int(u.get("total_tokens", 0) or 0)
    except Exception:
        # Keep usage zeros but don't break the call
        log.debug("[maestro-openai-wrapper] Failed to extract usage", exc_info=True)

    return usage


def complete_chat(prompt_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Complete a chat request using OpenAI with a simple structured prompt.

    Args:
        prompt_dict: Dictionary with 'system' and 'user' keys containing prompts.

    Returns:
        Dict with:
            "text":  response text (string)
            "usage": {model, prompt_tokens, completion_tokens, total_tokens}
            "error": optional error message (string) if something failed

    Example:
        >>> result = complete_chat({
        ...     "system": "You are an HR assistant",
        ...     "user": "Create a job description for a chef"
        ... })
        >>> logger.info(result["text"])
    """
    try:
        # Import the actual OpenAI helper (Maestro-specific wrapper)
        from app.utils.chatbot.maestro.maestro_openai_helper_utils import (  # type: ignore
            get_openai_helper,
        )

        helper = get_openai_helper(current_app)

        messages = _build_messages_from_prompt(prompt_dict)
        if not messages:
            return {
                "text": "",
                "usage": {},
                "error": "No valid prompts provided",
            }

        # Call the OpenAI helper
        result = helper.chat(messages)

        return {
            "text": result.get("content", ""),
            "usage": _extract_usage(result),
        }

    except Exception as e:
        log.exception("[maestro-openai-wrapper] OpenAI chat completion failed")
        return {
            "text": "",
            "usage": {},
            "error": str(e),
        }


def complete_chat_stream(prompt_dict: Dict[str, Any]) -> Generator[str, None, None]:
    """
    Stream a chat completion (generator function).

    Args:
        prompt_dict: Dictionary with 'system' and 'user' keys.

    Yields:
        Text chunks from the streaming response.
    """
    try:
        from app.utils.chatbot.maestro.maestro_openai_helper_utils import (  # type: ignore
            get_openai_helper,
        )

        helper = get_openai_helper(current_app)
        messages = _build_messages_from_prompt(prompt_dict)

        if not messages:
            yield ""
            return

        for chunk in helper.chat_stream(messages):
            yield chunk or ""

    except Exception as e:
        log.exception("[maestro-openai-wrapper] OpenAI streaming failed")
        yield f"\n\n[Error: {str(e)}]"


__all__ = [
    "complete_chat",
    "complete_chat_stream",
]

# ---------------------------------------------------------------------------
# Utils Registry integration
# ---------------------------------------------------------------------------

# Namespace under which these functions will be registered, e.g.:
#   "chatbot.maestro.openai.complete_chat"
#   "chatbot.maestro.openai.complete_chat_stream"
UTIL_NAMESPACE = "chatbot.maestro.openai"

UTIL_EXPORTS = {
    "complete_chat": complete_chat,
    "complete_chat_stream": complete_chat_stream,
}


def init_utils(app, registry=None) -> None:
    """
    Utils auto-loader entrypoint (called by utils_registry).

    - Optionally warms the OpenAI helper singleton.
    - Optionally registers wrapper functions into the utils registry.
    """
    # Warm the helper (non-fatal if it fails; errors will be raised on actual use)
    try:
        from app.utils.chatbot.maestro.maestro_openai_helper_utils import (  # type: ignore
            get_openai_helper,
        )

        _ = get_openai_helper(app)
    except Exception as e:
        app.logger.debug(
            "[maestro-openai-wrapper] OpenAI helper warm-up failed: %s", e
        )

    if registry is not None:
        try:
            if hasattr(registry, "register_func"):
                registry.register_func(
                    f"{UTIL_NAMESPACE}.complete_chat", complete_chat
                )
                registry.register_func(
                    f"{UTIL_NAMESPACE}.complete_chat_stream",
                    complete_chat_stream,
                )
        except Exception as e:
            app.logger.debug(
                "[maestro-openai-wrapper] utils registry registration skipped: %s", e
            )
