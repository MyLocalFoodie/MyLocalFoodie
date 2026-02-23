"""
Amazon Bedrock (Anthropic Claude) chat provider.

Wraps the existing BedrockService so it conforms to the unified
``ChatProvider`` interface. Supports:
- Bedrock Knowledge Base RAG context retrieval
- Bedrock Converse API for Claude inference
- Non-streaming (collected) responses for the Maestro /chat endpoint
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

from .base import ChatProvider, ChatProviderResponse

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy availability check — keeps the module importable even without boto3.
# ---------------------------------------------------------------------------
_bedrock_available: Optional[bool] = None
_bedrock_service_instance = None


def _check_bedrock() -> bool:
    global _bedrock_available
    if _bedrock_available is None:
        try:
            import boto3  # noqa: F401
            from app.api.v1.features.chatbot.anthropic_api.services.bedrock_service import (
                BedrockService,
            )
            _bedrock_available = True
        except Exception:
            _bedrock_available = False
    return _bedrock_available


def _get_bedrock_service():
    """Lazy-initialise a shared BedrockService instance."""
    global _bedrock_service_instance
    if _bedrock_service_instance is None:
        from app.api.v1.features.chatbot.anthropic_api.services.bedrock_service import (
            BedrockService,
        )
        _bedrock_service_instance = BedrockService()
    return _bedrock_service_instance


class BedrockProvider(ChatProvider):
    """Chat provider backed by Amazon Bedrock (Anthropic Claude)."""

    name = "bedrock"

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
        if not _check_bedrock():
            raise RuntimeError(
                "Bedrock provider unavailable — boto3 or BedrockService not installed"
            )

        started = time.perf_counter()
        svc = _get_bedrock_service()

        # Build system prompt: persona prompt + optional RAG context
        final_system = system_prompt or "You are a helpful hospitality assistant."

        # Attempt RAG context retrieval
        rag_used = False
        try:
            from app.api.v1.features.chatbot.anthropic_api.system.config import MaestroConfig

            kb_id = MaestroConfig.BEDROCK_KB_ID
            if kb_id:
                chunks = svc.retrieve_context(
                    query=message,
                    knowledge_base_id=kb_id,
                    max_results=5,
                )
                if chunks:
                    ctx_text = "\n\n".join(
                        f"[Source: {c.get('source', 'unknown')}]\n{c['text']}"
                        for c in chunks
                        if c.get("text")
                    )
                    final_system = (
                        f"{final_system}\n\n"
                        f"--- Relevant Context ---\n{ctx_text}\n--- End Context ---"
                    )
                    rag_used = True
        except Exception as exc:
            logger.warning("BedrockProvider: RAG retrieval skipped: %s", exc)

        # Convert history to Bedrock format
        conv_history = None
        if history:
            conv_history = [
                {"role": h["role"], "content": str(h["content"])}
                for h in history
                if isinstance(h, dict) and "role" in h and "content" in h
            ]

        # Collect streamed response into a single string
        reply_parts: list[str] = []
        try:
            for chunk in svc.generate_response_stream(
                system_prompt=final_system,
                user_message=message,
                conversation_history=conv_history,
                temperature=temperature,
            ):
                reply_parts.append(chunk)
        except Exception as exc:
            logger.error("BedrockProvider: inference failed: %s", exc)
            raise

        reply_text = "".join(reply_parts)
        if not reply_text:
            raise RuntimeError("Bedrock returned empty response")

        latency_ms = int((time.perf_counter() - started) * 1000)

        return ChatProviderResponse(
            text=reply_text,
            provider=self.name,
            model=model or "bedrock-claude",
            latency_ms=latency_ms,
            agentic_rag=rag_used,
        )

    def health(self) -> Dict[str, Any]:
        if not _check_bedrock():
            return {"provider": self.name, "available": False}

        try:
            svc = _get_bedrock_service()
            result = svc.health_check()
            return {
                "provider": self.name,
                "available": result.get("healthy", False),
                "details": result,
            }
        except Exception as exc:
            return {
                "provider": self.name,
                "available": False,
                "error": str(exc),
            }
