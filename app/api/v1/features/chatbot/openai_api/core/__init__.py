# app/api/v1/chatbot/core/__init__.py
# -*- coding: utf-8 -*-
"""
Chatbot core package.

Exports:
- bp:     Flask Blueprint with minimal core routes (/health, /chat).
- main:   CLI entrypoint function (from .chatbot) used by run.py.
- create_flask_app: application factory wrapper (from .chatbot).

Notes:
- This module intentionally avoids importing anything that triggers heavy
  side-effects at import time. Only lightweight, local imports are used.
"""

from __future__ import annotations

# Re-export the blueprint for explicit imports such as:
#   from app.api.v1.chatbot.core import bp as chatbot_core_bp
try:
    from .bp import bp as chatbot_core_bp  # noqa: F401
except Exception:
    # Keep package import resilient; blueprint discovery will import bp.py directly.
    chatbot_core_bp = None  # type: ignore[assignment]

# Provide get_blueprint() function for blueprint registry auto-discovery
def get_blueprint():
    """Return the chatbot_core blueprint for registry auto-discovery"""
    from .bp import bp
    return bp

__all__ = [
    "chatbot_core_bp",
    "get_blueprint",
    "main",
    "create_flask_app",
]

# Lazily import CLI symbols to avoid side effects if package is only scanned.
def main() -> None:  # pragma: no cover - CLI
    from .chatbot import main as _main
    _main()


def create_flask_app():
    from .chatbot import create_flask_app as _factory
    return _factory()
