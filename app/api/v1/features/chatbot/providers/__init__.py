"""
Maestro Chat - Dual Provider System
====================================

Abstracts chat providers (OpenAI, Bedrock/Anthropic) behind a unified
interface so the Maestro blueprint can switch between them at runtime.

Usage:
    from app.api.v1.features.chatbot.providers import get_provider, ChatProviderResponse

    provider = get_provider("openai")  # or "bedrock"
    response = provider.generate(message="Hello", persona="hr-pro")
"""

from .base import ChatProvider, ChatProviderResponse
from .factory import get_provider, get_available_providers, get_default_provider_name

__all__ = [
    "ChatProvider",
    "ChatProviderResponse",
    "get_provider",
    "get_available_providers",
    "get_default_provider_name",
]
