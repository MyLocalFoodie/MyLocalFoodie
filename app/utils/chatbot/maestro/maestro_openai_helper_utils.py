# app/utils/chatbot/maestro/maestro_openai_helper_utils.py
# -*- coding: utf-8 -*-
"""
OpenAI helper utilities for Maestro (registry + auto-discovery compliant).

- File name follows the "*_utils.py" convention so utils auto-loader imports it.
- Exposes `init_utils(app, registry)` for optional initialization.
- Provides a small, production-safe helper that wraps OpenAI clients (v1 and legacy).
- Stores a singleton in `app.extensions['maestro_openai_helper']`.

Environment/config (precedence):
- API key:
    1) explicit arg
    2) app.config['MAESTRO_OPENAI_API_KEY']
    3) app.config['OPENAI_API_KEY']
    4) env MAESTRO_OPENAI_API_KEY
    5) env OPENAI_API_KEY
- Base URL:
    1) explicit arg
    2) app.config['MAESTRO_OPENAI_BASE_URL']
    3) app.config['OPENAI_BASE_URL']
    4) env MAESTRO_OPENAI_BASE_URL
    5) env OPENAI_BASE_URL
- Default model:
    1) explicit arg
    2) app.config['MAESTRO_OPENAI_DEFAULT_MODEL']
    3) app.config['OPENAI_DEFAULT_MODEL']
    4) env MAESTRO_OPENAI_DEFAULT_MODEL
    5) env OPENAI_DEFAULT_MODEL
"""

from __future__ import annotations

import os
import logging
from typing import Any, Dict, Iterable, Optional

logger = logging.getLogger(__name__)


class OpenAIHelper:
    """
    Thin helper that abstracts OpenAI chat calls across client variants.

    Methods:
      - chat(messages, **kwargs): returns a non-stream response object (dict-like)
      - chat_stream(messages, **kwargs): yields tokens/chunks when supported
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        default_model: Optional[str] = None,
    ) -> None:
        # Prefer modern `openai` package (>= 1.x with `OpenAI` class)
        self._client = None
        self._mode = "unknown"

        # Resolve config (prefer Maestro-specific, then generic)
        self.api_key = (
            api_key
            or os.getenv("MAESTRO_OPENAI_API_KEY")
            or os.getenv("OPENAI_API_KEY")
        )
        self.base_url = (
            base_url
            or os.getenv("MAESTRO_OPENAI_BASE_URL")
            or os.getenv("OPENAI_BASE_URL")
        )
        self.default_model = (
            default_model
            or os.getenv("MAESTRO_OPENAI_DEFAULT_MODEL")
            or os.getenv("OPENAI_DEFAULT_MODEL")
        )

        if not self.api_key:
            # Defer error until first call so the app can still boot
            logger.warning(
                "[maestro-openai-helper] API key not configured at init; "
                "will raise on first use."
            )

        # Try modern client
        try:
            # openai>=1.x
            from openai import OpenAI  # type: ignore

            kwargs: Dict[str, Any] = {"api_key": self.api_key}
            if self.base_url:
                kwargs["base_url"] = self.base_url
            self._client = OpenAI(**kwargs)
            self._mode = "openai_v1"
            logger.info("[maestro-openai-helper] Initialized OpenAI v1 client")
        except Exception:
            # Try legacy openai (<=0.28) global module API
            try:
                import openai  # type: ignore

                if self.api_key:
                    openai.api_key = self.api_key
                if self.base_url:
                    # type: ignore[attr-defined] for older clients
                    openai.base_url = self.base_url  # type: ignore[attr-defined]
                self._client = openai
                self._mode = "openai_legacy"
                logger.info("[maestro-openai-helper] Initialized legacy OpenAI client")
            except Exception:
                self._client = None
                self._mode = "unavailable"
                logger.error("[maestro-openai-helper] OpenAI client unavailable")

    # ---------------- Core chat APIs ----------------

    def chat(self, messages: Iterable[Dict[str, str]], **kwargs: Any) -> Dict[str, Any]:
        """
        Non-streaming chat completion that returns a dict with minimal normalized fields:
        {
          "model": ...,
          "content": "...",
          "raw": <original response object>
        }
        """
        if not self.api_key:
            raise RuntimeError("OpenAI API key not configured")

        # Modern OpenAI client (>=1.x)
        if self._mode == "openai_v1" and self._client is not None:
            model = kwargs.pop("model", None) or self.default_model or "gpt-4o-mini"

            # Prefer chat.completions if present, otherwise fall back to responses API
            try:
                resp = self._client.chat.completions.create(
                    model=model,
                    messages=list(messages),
                    **kwargs,
                )
                content = (resp.choices[0].message.content if resp.choices else "") or ""
                return {"model": model, "content": content, "raw": resp}
            except AttributeError:
                # Responses API
                resp = self._client.responses.create(
                    model=model,
                    input=list(messages),
                    **kwargs,
                )
                # Best-effort normalization: pick first text output
                text = ""
                try:
                    for out in getattr(resp, "output", []) or []:
                        if getattr(out, "type", "") == "message":
                            parts = getattr(out, "content", []) or []
                            for p in parts:
                                if getattr(p, "type", "") == "output_text":
                                    text += getattr(p, "text", "")
                except Exception:
                    logger.debug("[maestro-openai-helper] Failed to normalize responses output", exc_info=True)
                return {"model": model, "content": text, "raw": resp}

        # Legacy openai.ChatCompletion API
        if self._mode == "openai_legacy" and self._client is not None:
            import openai  # type: ignore

            model = kwargs.pop("model", None) or self.default_model or "gpt-3.5-turbo"
            resp = openai.ChatCompletion.create(
                model=model,
                messages=list(messages),
                **kwargs,
            )
            content = (resp["choices"][0]["message"]["content"] if resp.get("choices") else "") or ""
            return {"model": model, "content": content, "raw": resp}

        raise RuntimeError("OpenAI client unavailable")

    def chat_stream(self, messages: Iterable[Dict[str, str]], **kwargs: Any):
        """
        Streaming chat completion (yields text chunks). If streaming is unsupported,
        falls back to a single non-stream response.
        """
        if not self.api_key:
            raise RuntimeError("OpenAI API key not configured")

        # Modern OpenAI client (>=1.x)
        if self._mode == "openai_v1" and self._client is not None:
            model = kwargs.pop("model", None) or self.default_model or "gpt-4o-mini"
            try:
                stream = self._client.chat.completions.create(
                    model=model,
                    messages=list(messages),
                    stream=True,
                    **kwargs,
                )
                for chunk in stream:
                    try:
                        yield chunk.choices[0].delta.content or ""
                    except Exception:
                        yield ""
                return
            except AttributeError:
                # Responses API streaming not normalized here; fall back
                out = self.chat(messages, model=model, **kwargs)
                yield out.get("content", "")
                return

        # Legacy streaming via ChatCompletion
        if self._mode == "openai_legacy" and self._client is not None:
            import openai  # type: ignore

            model = kwargs.pop("model", None) or self.default_model or "gpt-3.5-turbo"
            stream = openai.ChatCompletion.create(
                model=model,
                messages=list(messages),
                stream=True,
                **kwargs,
            )
            for chunk in stream:
                try:
                    yield chunk["choices"][0]["delta"].get("content", "") or ""
                except Exception:
                    yield ""
            return

        # Fallback: non-stream
        out = self.chat(messages, **kwargs)
        yield out.get("content", "")


# ---------------- Registry / app bindings ----------------

def get_openai_helper(app) -> OpenAIHelper:
    """
    Return the app-scoped OpenAIHelper singleton, creating it on first use.
    """
    ext_key = "maestro_openai_helper"
    helper = app.extensions.get(ext_key)
    if isinstance(helper, OpenAIHelper):
        return helper

    helper = OpenAIHelper(
        api_key=app.config.get("MAESTRO_OPENAI_API_KEY")
                or app.config.get("OPENAI_API_KEY"),
        base_url=app.config.get("MAESTRO_OPENAI_BASE_URL")
                 or app.config.get("OPENAI_BASE_URL"),
        default_model=app.config.get("MAESTRO_OPENAI_DEFAULT_MODEL")
                      or app.config.get("OPENAI_DEFAULT_MODEL"),
    )
    app.extensions[ext_key] = helper
    return helper


# ---------------- Utils Registry integration ----------------

# This namespace will prefix keys in the utils registry, e.g.:
#   "chatbot.maestro.openai.OpenAIHelper"
#   "chatbot.maestro.openai.get_openai_helper"
UTIL_NAMESPACE = "chatbot.maestro.openai"

# Explicit exports so utils_registry doesn't rely on heuristics
UTIL_EXPORTS = {
    "OpenAIHelper": OpenAIHelper,
    "get_openai_helper": get_openai_helper,
}


def init_utils(app, registry=None) -> None:
    """
    Utils auto-loader entrypoint (called by utils_registry).

    - Ensures the OpenAIHelper singleton exists on the app.
    - Optionally registers helper-related functions into the utils registry.
    """
    # Initialize singleton (will be reused by callers)
    _ = get_openai_helper(app)

    if registry is not None:
        try:
            # Register a convenience key that returns the helper class itself
            # (most use-cases will import directly, but this keeps the pattern symmetric).
            if hasattr(registry, "register_class"):
                registry.register_class(f"{UTIL_NAMESPACE}.OpenAIHelper", OpenAIHelper)
            if hasattr(registry, "register_func"):
                registry.register_func(
                    f"{UTIL_NAMESPACE}.get_openai_helper", get_openai_helper
                )
        except Exception as e:
            # Non-fatal; keep startup resilient
            app.logger.debug(
                "[maestro-openai-helper] utils registry registration skipped: %s", e
            )
