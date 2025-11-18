# app/config/chatbot/__init__.py
# -*- coding: utf-8 -*-
"""
Chatbot config package entrypoint.

- get_maestro_config(app): Fetch merged Maestro config from the ConfigRegistry.
- ChatBotConfig: Backward-compatible shim so legacy code that called
  ChatBotConfig().api_key or similar doesn't explode. Prefer migrating to
  get_maestro_config(app) in new code.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import Any, Dict, Optional

# Primary helper backed by the registry
def get_maestro_config(app) -> Dict[str, Any]:
    from app.api.v1.chatbot.core.chatbot import DEFAULTS as _legacy_defaults  # optional if you want legacy fallbacks
    # Fetch from registry when available
    try:
        from app.registries.config.config_registry import get_config_registry
        registry = get_config_registry(app)
        merged = registry.get_merged_dicts()  # registry’s merged view
        if "chatbot.maestro" in merged:
            return merged["chatbot.maestro"]
        # Fall back to whatever the registry merged (if flattened)
        return merged
    except Exception:
        # Safe fallback to lightweight defaults if registry not yet initialized
        try:
            from app.config.chatbot.maestro_config import DEFAULTS as _defaults
            return dict(_defaults)
        except Exception:
            # Last resort: attempt to use any legacy defaults if you keep them
            return dict(_legacy_defaults) if "_legacy_defaults" in locals() else {}

# --------------------- Backwards-compatibility shim -------------------------
class ChatBotConfig:
    """
    Backward-compat shim so existing code that did:

        from app.config.chatbot import ChatBotConfig
        cfg = ChatBotConfig()
        key = cfg.api_key

    still works. Internally it resolves env-first API key and exposes a
    dict-like `data` containing the merged maestro config.
    """
    _instance: "ChatBotConfig|None" = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(ChatBotConfig, cls).__new__(cls)
        return cls._instance

    def __init__(self, app=None, *, config_path: Optional[str] = None):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        self._app = app  # may be None during early imports; callers can set later
        self.data: Dict[str, Any] = {}

        # Try to populate data from registry (if app available)
        try:
            if app is not None:
                self.data = get_maestro_config(app)
        except Exception:
            self.data = {}

        # Always make sure we have some defaults
        if not self.data:
            try:
                from app.config.chatbot.maestro_config import DEFAULTS as _defaults
                self.data = dict(_defaults)
            except Exception:
                self.data = {}

        # Env-first API key (kept here to avoid breaking downstream code)
        self._api_key: Optional[str] = self._resolve_api_key()

    # Prefer new pattern: get_maestro_config(app)['...']
    def get(self, key: str, default: Any = None) -> Any:
        ctx: Any = self.data
        for part in key.split("."):
            if isinstance(ctx, dict):
                ctx = ctx.get(part, default)
            else:
                return default
        return ctx

    @property
    def api_key(self) -> Optional[str]:
        return self._api_key

    # Same resolution strategy you were using previously
    def _resolve_api_key(self) -> Optional[str]:
        # 1) Env var
        env_key = os.getenv("OPENAI_API_KEY")
        if env_key:
            return env_key.strip()

        # 2) File pointer
        env_key_file = os.getenv("OPENAI_API_KEY_FILE")
        if env_key_file and Path(env_key_file).is_file():
            try:
                return Path(env_key_file).read_text(encoding="utf-8").strip()
            except Exception:
                pass

        # 3) Local .key file (plaintext)
        key_path = Path(__file__).resolve().parent / ".key"
        if key_path.exists():
            try:
                material = key_path.read_text(encoding="utf-8").strip()
                # Heuristic: if not Fernet-length, assume plaintext API key
                if not (43 <= len(material) <= 44):
                    return material
            except Exception:
                pass

        # 4) FINAL fallback if someone put it in config.json (discouraged)
        try:
            return (self.get("api_key") or "").strip() or None
        except Exception:
            return None
