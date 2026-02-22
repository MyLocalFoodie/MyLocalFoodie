"""
Base chat provider interface.

All providers implement `generate()` and return a `ChatProviderResponse`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ChatProviderResponse:
    """Unified response object returned by every provider."""

    text: str
    provider: str  # "openai" | "bedrock"
    model: Optional[str] = None
    latency_ms: int = 0
    agentic_rag: bool = False
    raw: Dict[str, Any] = field(default_factory=dict)


class ChatProvider:
    """
    Abstract base for chat providers.

    Subclasses must implement ``generate`` and ``health``.
    """

    name: str = "base"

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
        """
        Generate a chat response.

        Args:
            message: User's message text.
            persona: Persona identifier for system prompt selection.
            system_prompt: Pre-resolved system prompt (overrides persona lookup).
            model: LLM model identifier override.
            temperature: Sampling temperature override.
            history: Conversation history (list of role/content dicts).
            session_id: Session identifier for memory/continuity.

        Returns:
            ChatProviderResponse with the assistant's reply.
        """
        raise NotImplementedError

    def health(self) -> Dict[str, Any]:
        """Return provider health status."""
        return {"provider": self.name, "available": False}
