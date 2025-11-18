# -*- coding: utf-8 -*-
"""
Auth Config package

Exports:
- GoogleOAuthConfig (re-export)
- get_registry_exports() for the config registry
"""

from __future__ import annotations

from .google_oauth_config import GoogleOAuthConfig  # re-export


# ---- Registry exports (for auto-discovery / auto-registration) ----
REGISTRY_NAMESPACE = "config.auth"

__registry_exports__ = {
    "GoogleOAuthConfig": GoogleOAuthConfig,
}


def get_registry_exports():
    """
    Return a stable mapping the registry can import without side effects.
    """
    return dict(__registry_exports__)


__all__ = [
    "GoogleOAuthConfig",
    "get_registry_exports",
    "REGISTRY_NAMESPACE",
]
