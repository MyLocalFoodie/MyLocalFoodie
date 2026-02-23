"""
Provider factory — resolves a provider name to a ``ChatProvider`` instance.

The default provider is determined (in order of precedence):

1. ``MAESTRO_DEFAULT_PROVIDER`` environment variable  (``openai`` | ``bedrock``)
2. Flask ``app.config["MAESTRO_DEFAULT_PROVIDER"]``
3. ``"openai"`` (fallback — preserves existing behaviour)
"""

from __future__ import annotations

import logging
import os
from typing import Dict, Optional

from .base import ChatProvider

logger = logging.getLogger(__name__)

# Registry — maps canonical name → lazy class path
_PROVIDER_REGISTRY: Dict[str, str] = {
    "openai": "app.api.v1.features.chatbot.providers.openai_provider.OpenAIProvider",
    "bedrock": "app.api.v1.features.chatbot.providers.bedrock_provider.BedrockProvider",
}

# Accept common aliases so callers can use user-friendly names
_ALIASES: Dict[str, str] = {
    "anthropic": "bedrock",
    "claude": "bedrock",
    "aws": "bedrock",
    "gpt": "openai",
    "chatgpt": "openai",
}

# Cached instances (one per provider name)
_instances: Dict[str, ChatProvider] = {}


def _import_class(dotted_path: str):
    """Import a class from its fully-qualified dotted path."""
    module_path, class_name = dotted_path.rsplit(".", 1)
    import importlib

    module = importlib.import_module(module_path)
    return getattr(module, class_name)


def get_default_provider_name() -> str:
    """Return the configured default provider name."""
    env_val = os.getenv("MAESTRO_DEFAULT_PROVIDER", "").strip().lower()
    if env_val and env_val in _PROVIDER_REGISTRY:
        return env_val

    # Try Flask app config (only if inside request context)
    try:
        from flask import current_app

        cfg_val = (
            current_app.config.get("MAESTRO_DEFAULT_PROVIDER", "")
            .strip()
            .lower()
        )
        if cfg_val and cfg_val in _PROVIDER_REGISTRY:
            return cfg_val
    except Exception:
        pass

    return "openai"


def _resolve_name(name: Optional[str]) -> str:
    """Normalise a provider name (or alias) to a canonical registry key."""
    if not name:
        return get_default_provider_name()
    key = name.strip().lower()
    key = _ALIASES.get(key, key)
    if key not in _PROVIDER_REGISTRY:
        logger.warning(
            "Unknown provider '%s'; falling back to default '%s'",
            name,
            get_default_provider_name(),
        )
        key = get_default_provider_name()
    return key


def get_provider(name: Optional[str] = None) -> ChatProvider:
    """
    Return a ``ChatProvider`` instance for the given name (or the default).

    Instances are cached for the lifetime of the process.
    """
    key = _resolve_name(name)
    if key not in _instances:
        cls_path = _PROVIDER_REGISTRY[key]
        cls = _import_class(cls_path)
        _instances[key] = cls()
        logger.info("Instantiated chat provider: %s", key)
    return _instances[key]


def get_available_providers() -> Dict[str, Dict]:
    """
    Return a dict mapping each registered provider name to its health status.
    """
    result = {}
    for key in _PROVIDER_REGISTRY:
        try:
            provider = get_provider(key)
            result[key] = provider.health()
        except Exception as exc:
            result[key] = {"provider": key, "available": False, "error": str(exc)}
    return result
