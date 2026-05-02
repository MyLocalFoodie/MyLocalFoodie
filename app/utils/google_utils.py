# -*- coding: utf-8 -*-
"""
app/utils/google_utils.py

Google ID token validation for client-side Google Sign-In.

Uses ``google.oauth2.id_token.verify_oauth2_token`` to cryptographically
verify the JWT issued by Google, checking issuer, audience, and expiry.
Google's public JWKS keys are fetched and cached automatically by the
underlying ``google.auth.transport.requests.Request`` transport.

Environment / Config
--------------------
GOOGLE_CLIENT_ID   (required) — must match the ``aud`` claim in the token.

Usage
-----
::

    from app.utils.google_utils import validate_google_token

    user_info = validate_google_token(id_token_string)
    if user_info:
        # user_info == {"sub": "...", "email": "...", "name": "...", ...}
        ...
"""
from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Google auth library imports
# ---------------------------------------------------------------------------
try:
    from google.oauth2 import id_token as google_id_token
    from google.auth.transport import requests as google_requests
    _HAS_GOOGLE_AUTH = True
except ImportError:
    _HAS_GOOGLE_AUTH = False
    logger.warning("google-auth library not installed; Google token validation unavailable")

# ---------------------------------------------------------------------------
# Accepted issuers for Google ID tokens
# ---------------------------------------------------------------------------
_GOOGLE_ISSUERS = frozenset({"accounts.google.com", "https://accounts.google.com"})


def _get_client_id() -> Optional[str]:
    """Resolve the Google Client ID from Flask app config or environment."""
    try:
        from flask import current_app
        
        # Try specific config first (from feature branch)
        try:
            from app.config.auth.google_oauth_config import GoogleOAuthConfig
            if GoogleOAuthConfig.GOOGLE_CLIENT_ID:
                return GoogleOAuthConfig.GOOGLE_CLIENT_ID
        except ImportError:
            pass

        # Fallback to app config (from main branch)
        client_id = current_app.config.get("GOOGLE_CLIENT_ID")
        if client_id:
            return client_id
    except RuntimeError:
        pass  # outside Flask app context
    
    # Final fallback to environment
    return os.environ.get("GOOGLE_CLIENT_ID")


def validate_google_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Validate a Google ID token and return user profile information.

    Parameters
    ----------
    token : str
        The raw ID token JWT string received from the client.

    Returns
    -------
    dict or None
        On success, returns a dict with at least:
        ``sub``, ``email``, ``email_verified``, ``name``, ``picture``, ``iss``, ``aud``.
        On failure (invalid, expired, wrong audience), returns ``None``.
    """
    if not _HAS_GOOGLE_AUTH:
        logger.error("Cannot validate Google token: google-auth library not installed")
        return None

    if not token or not isinstance(token, str):
        logger.warning("validate_google_token: empty or non-string token")
        return None

    client_id = _get_client_id()
    if not client_id:
        logger.error("validate_google_token: GOOGLE_CLIENT_ID not configured")
        return None

    try:
        # verify_oauth2_token handles:
        #  - JWT signature verification against Google's JWKS
        #  - Issuer validation (accounts.google.com)
        #  - Audience validation (must match client_id)
        #  - Expiry validation
        id_info = google_id_token.verify_oauth2_token(
            token,
            google_requests.Request(),
            audience=client_id,
        )

        # Extra safety: verify issuer is Google
        issuer = id_info.get("iss", "")
        if issuer not in _GOOGLE_ISSUERS:
            logger.warning("validate_google_token: unexpected issuer %s", issuer)
            return None

        # Verify email is present and verified
        if not id_info.get("email"):
            logger.warning("validate_google_token: no email in token")
            return None

        if not id_info.get("email_verified", False):
            logger.warning("validate_google_token: email not verified for %s", id_info.get("email"))
            return None

        # Add convenience fields for MyLocalFoodie compatibility
        id_info['openId'] = id_info.get('sub')
        id_info['loginMethod'] = 'google'

        logger.info(
            "Google token validated for email=%s sub=%s",
            id_info.get("email"),
            id_info.get("sub"),
        )

        # Ensure backward compatibility with fields expected by AuthUtils.initialize_session
        # Merging fields from both branches
        id_info.update({
            "sub": id_info.get("sub"),
            "email": id_info.get("email"),
            "email_verified": id_info.get("email_verified", False),
            "name": id_info.get("name", ""),
            "given_name": id_info.get("given_name", ""),
            "family_name": id_info.get("family_name", ""),
            "picture": id_info.get("picture", ""),
            "iss": issuer,
            "aud": id_info.get("aud"),
            "work_email": id_info.get("email"),
            "first_name": id_info.get("given_name", id_info.get("name", "")),
            "preferred_name": id_info.get("given_name", ""),
            "role_name": "employee",  # default role for Google sign-in users
        })

        return id_info

    except ValueError as e:
        # Token verification failed (expired, invalid signature, wrong audience)
        logger.warning("validate_google_token: verification failed: %s", e)
        return None
    except Exception as e:
        logger.error("validate_google_token: unexpected error: %s", e)
        return None


# ---------------------------------------------------------------------------
# Registry exports
# ---------------------------------------------------------------------------
REGISTRY_NAMESPACE = "utils.google"
__registry_exports__ = {
    "validate_google_token": validate_google_token,
}


def get_registry_exports() -> Dict[str, Any]:
    return dict(__registry_exports__)


__all__ = ["validate_google_token", "REGISTRY_NAMESPACE", "get_registry_exports"]
