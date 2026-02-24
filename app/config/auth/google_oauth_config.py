# -*- coding: utf-8 -*-
"""
Google OAuth configuration (centralized)

Best practice:
- Keep secrets in environment variables (never commit real values).
- Expose a minimal, typed surface that other modules can import safely.
- Include optional hints (TOKEN_EXPIRY_SECONDS, SESSION_KEYS) used by auth utilities.
"""
from __future__ import annotations

import os
from typing import List


def _env(name: str, default: str | None = None) -> str | None:
    val = os.getenv(name, default)
    return val if (val is None or isinstance(val, str)) else str(val)


class GoogleOAuthConfig:
    # --- Client credentials (env-driven) ---
    GOOGLE_CLIENT_ID: str | None = _env("GOOGLE_CLIENT_ID")
    GOOGLE_CLIENT_SECRET: str | None = _env("GOOGLE_CLIENT_SECRET")

    # --- OAuth endpoints (stable defaults) ---
    GOOGLE_DISCOVERY_URL: str = "https://accounts.google.com/.well-known/openid-configuration"
    GOOGLE_TOKEN_URI: str = "https://oauth2.googleapis.com/token"
    GOOGLE_AUTH_URI: str = "https://accounts.google.com/o/oauth2/auth"

    # --- Redirect URI (env-driven; default for local dev) ---
    GOOGLE_REDIRECT_URI: str = _env(
        "GOOGLE_REDIRECT_URI",
        "http://localhost:5000/auth/google/callback",
    )

    # --- Authorized JavaScript origins for GIS (comma-separated in env) ---
    # Must match the origins registered in Google Cloud Console.
    # For GitHub Codespaces, add the *.app.github.dev forwarded URL.
    GOOGLE_AUTHORIZED_ORIGINS: List[str] = [
        o.strip()
        for o in (_env("GOOGLE_AUTHORIZED_ORIGINS", "http://localhost:5000") or "").split(",")
        if o.strip()
    ]

    # --- Authentication scopes (minimal, used for sign-in) ---
    GOOGLE_AUTH_SCOPES: List[str] = [
        "openid",
        "email",
        "profile",
    ]

    # --- API scopes (used when accessing Google APIs, not for basic sign-in) ---
    GOOGLE_API_SCOPES: List[str] = [
        "https://www.googleapis.com/auth/calendar",
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/tasks",
    ]

    # --- Combined scopes (backwards compatible; existing code reads GOOGLE_SCOPES) ---
    GOOGLE_SCOPES: List[str] = GOOGLE_AUTH_SCOPES + GOOGLE_API_SCOPES

    # --- Optional: token lifetime hint (read by utils/auth/auth_utils.py if present) ---
    TOKEN_EXPIRY_SECONDS: int = int(_env("GOOGLE_TOKEN_EXPIRY_SECONDS", "28800"))  # 8 hours

    # --- Optional: session key names (read by utils/auth/auth_utils.py if present) ---
    class SESSION_KEYS:
        credentials: str = "google_credentials"
        last_refresh: str = "google_last_refresh"
