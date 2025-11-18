# app/utils/chatbot/maestro/maestro_security_utils.py
# -*- coding: utf-8 -*-
"""
Maestro · Security Utilities

- Auto-discovered by utils_registry
- Exports: ValidationError, SecurityUtils, get_security_utils
- Namespaced: "chatbot.maestro.sec"
- Provides init_utils(app, registry) for app-scoped singleton + registry keys
"""

from __future__ import annotations

import re
import logging
from typing import Tuple, Dict, Any
from datetime import datetime
from collections import deque
from threading import Lock

log = logging.getLogger(__name__)

UTIL_NAMESPACE: str = "chatbot.maestro.sec"

__all__ = [
    "ValidationError",
    "SecurityUtils",
    "get_security_utils",
    "init_utils",
]


class ValidationError(Exception):
    """Custom exception for validation errors."""


class SecurityUtils:
    """
    Security utilities for input validation, sanitization, and logging of suspicious patterns.
    Thread-safe, stores bounded event history.
    """

    def __init__(self, max_events: int = 1000) -> None:
        self.logger = logging.getLogger(__name__)
        self.security_events = deque(maxlen=max_events)
        self.patterns = self._compile_patterns()
        self.lock = Lock()

    def _compile_patterns(self) -> Dict[str, re.Pattern]:
        """Compile regex patterns for detecting malicious input."""
        # Note: command_injection pattern is conservative but avoids
        # blocking normal text containing parentheses, etc.
        return {
            "sql_injection": re.compile(
                r"(?i)\b(select|insert|update|delete|drop|union|exec|declare)\b"
            ),
            "xss": re.compile(r"<[^>]*>|&lt;|&gt;|&quot;|&#39;"),
            "path_traversal": re.compile(r"\.\./|\.\.\\"),
            # Shell-ish operators: backtick, $(), pipes, &&, ; etc.
            "command_injection": re.compile(
                r"(?i)(`|\$\(|\|\||&&|;)"
            ),
            "file_inclusion": re.compile(
                r"(?i)\b(include|require|include_once|require_once)\b"
            ),
        }

    def sanitize_input(self, text: str) -> str:
        """Remove potentially dangerous characters from the input."""
        return re.sub(r"[^\w\s\-.,!?]", "", (text or "")).strip()

    def validate_input(self, text: str, max_length: int = 1000) -> Tuple[bool, str]:
        """
        Validate input for security and log suspicious patterns.

        Returns:
            (is_valid, error_message)
        """
        try:
            if not isinstance(text, str):
                return False, "Input must be a string"

            if len(text) > max_length:
                return False, f"Input exceeds maximum length of {max_length}"

            for pattern_name, pattern in self.patterns.items():
                if pattern.search(text):
                    self._log_security_event(pattern_name, text)
                    return False, "Input contains forbidden patterns"

            return True, ""
        except Exception as e:
            self.logger.error("Validation error: %s", e, exc_info=True)
            return False, "Validation error occurred"

    def _log_security_event(self, event_type: str, details: str) -> None:
        """Log a security event for monitoring."""
        with self.lock:
            event = {
                "type": event_type,
                "details": details,
                "timestamp": datetime.now().isoformat(),
            }
            self.security_events.append(event)
            self.logger.warning("Security event detected: %s", event_type)

    def get_security_status(self) -> Dict[str, Any]:
        """Get summary of recent security events for monitoring."""
        with self.lock:
            return {
                "total_events": len(self.security_events),
                "recent_events": list(self.security_events)[-10:],
            }


# --- Flask integration helpers ---


def get_security_utils(app=None) -> SecurityUtils:
    """
    Return an app-scoped SecurityUtils singleton (stored in app.extensions).

    If called outside of an app context, returns a standalone instance.
    """
    if app is None:
        try:
            from flask import current_app
            app = current_app  # type: ignore[assignment]
        except Exception:
            # Standalone instance, useful in scripts/tests
            return SecurityUtils()

    ext_key = "maestro_security_utils"
    inst = app.extensions.get(ext_key)  # type: ignore[attr-defined]
    if not isinstance(inst, SecurityUtils):
        max_events = int(app.config.get("MAESTRO_SECURITY_MAX_EVENTS", 2000))
        inst = SecurityUtils(max_events=max_events)
        app.extensions[ext_key] = inst
        log.info(
            "Maestro SecurityUtils created (max_events=%s)",
            max_events,
        )
    return inst


# ---------------------------------------------------------------------------
# Utils Registry integration
# ---------------------------------------------------------------------------

UTIL_EXPORTS = {
    "ValidationError": ValidationError,
    "SecurityUtils": SecurityUtils,
    "get_security_utils": get_security_utils,
}


def init_utils(app, registry=None) -> None:
    """
    Called by utils_registry after module import to register keys and attach singleton.
    """
    sec = get_security_utils(app)

    if registry is not None:
        try:
            if hasattr(registry, "register_class"):
                registry.register_class(
                    f"{UTIL_NAMESPACE}.SecurityUtils", SecurityUtils
                )
                registry.register_class(
                    f"{UTIL_NAMESPACE}.ValidationError", ValidationError
                )
            if hasattr(registry, "register_func"):
                registry.register_func(
                    f"{UTIL_NAMESPACE}.get_security_utils",
                    lambda: get_security_utils(app),
                )
        except Exception as e:
            log.warning(
                "utils init (security) registration issue: %s",
                e,
            )

    log.debug(
        "Maestro SecurityUtils initialised (events=%s)",
        len(sec.security_events),
    )
