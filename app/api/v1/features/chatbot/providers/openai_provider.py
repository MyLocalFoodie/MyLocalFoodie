"""
OpenAI chat provider.

Wraps the existing OpenAI-based ``generate_response`` pipeline and the
optional Maestro agentic RAG agent so they expose the unified
``ChatProvider`` interface.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from .base import ChatProvider, ChatProviderResponse

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy imports — keep module importable even when openai is not installed.
# ---------------------------------------------------------------------------
_openai_available: Optional[bool] = None
_maestro_agent_available: Optional[bool] = None
_generate_maestro_response = None


def _check_openai() -> bool:
    global _openai_available
    if _openai_available is None:
        try:
            from app.api.v1.chatbot.responses import generate_response  # noqa: F401
            _openai_available = True
        except Exception:
            _openai_available = False
    return _openai_available


def _check_maestro_agent():
    global _maestro_agent_available, _generate_maestro_response
    if _maestro_agent_available is None:
        try:
            from app.api.v1.chatbot.services.maestro.maestro_agent import (
                generate_maestro_response,
            )
            _generate_maestro_response = generate_maestro_response
            _maestro_agent_available = True
        except Exception:
            try:
                from app.api.v1.chatbot.services.maestro_agent import (
                    generate_maestro_response,
                )
                _generate_maestro_response = generate_maestro_response
                _maestro_agent_available = True
            except Exception:
                _maestro_agent_available = False
    return _maestro_agent_available


class OpenAIProvider(ChatProvider):
    """Chat provider backed by OpenAI Chat Completions API."""

    name = "openai"

    def generate(
        self,
        message: str,
        *,
        persona: str = "default",
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        history: Optional[List[Dict[str, Any]]] = None,
        session_id: Optional[str] = None,
        **kwargs: Any,
    ) -> ChatProviderResponse:
        started = time.perf_counter()
        reply_text: Optional[str] = None
        used_agentic = False

        # --- Preferred: agentic RAG path ---
        if _check_maestro_agent() and _generate_maestro_response is not None:
            try:
                sid = session_id or uuid.uuid4().hex
                reply_text = _generate_maestro_response(
                    session_id=sid,
                    user_input=message,
                    persona_name=persona or None,
                    persona_system_prompt=system_prompt,
                )
                used_agentic = True
            except Exception as exc:
                logger.warning(
                    "OpenAIProvider: agentic RAG failed, falling back: %s", exc
                )

        # --- Legacy OpenAI path ---
        if reply_text is None and _check_openai():
            try:
                from app.api.v1.chatbot.responses import (
                    ChatMessage as _CM,
                    ChatResponse as _CR,
                    generate_response,
                )

                messages_list = []
                if history:
                    for item in history:
                        if isinstance(item, dict) and "role" in item and "content" in item:
                            messages_list.append(
                                {"role": item["role"], "content": str(item["content"])}
                            )
                messages_list.append(message)

                resp = generate_response(
                    messages=messages_list,
                    system_prompt=system_prompt,
                    model=model,
                    temperature=temperature,
                )

                if isinstance(resp, str):
                    reply_text = resp
                else:
                    if (
                        getattr(resp, "finish_reason", None) == "error"
                        and not getattr(resp, "text", None)
                    ):
                        raw_err = getattr(resp, "raw", {})
                        raise RuntimeError(
                            f"LLM call failed: {raw_err.get('error', 'unknown')}"
                        )
                    reply_text = (
                        resp.text if isinstance(resp.text, str) else str(resp.text or "")
                    )
            except Exception as exc:
                logger.error("OpenAIProvider: generate_response failed: %s", exc)
                raise

        if reply_text is None:
            raise RuntimeError("OpenAI provider unavailable — no response generated")

        latency_ms = int((time.perf_counter() - started) * 1000)
        return ChatProviderResponse(
            text=reply_text,
            provider=self.name,
            model=model,
            latency_ms=latency_ms,
            agentic_rag=used_agentic,
        )

    def health(self) -> Dict[str, Any]:
        return {
            "provider": self.name,
            "available": _check_openai(),
            "agentic_rag_available": _check_maestro_agent(),
        }
