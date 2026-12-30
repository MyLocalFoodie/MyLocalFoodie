# -*- coding: utf-8 -*-
"""
app/utils/security/passwordManager_utils.py

Production-grade password management utilities.

Features
--------
- Strong, configurable password policy (env or Flask app.config)
- BCrypt hashing & verification
- Password age/rotation helper
- Safe defaults with secure fallbacks
- Auto-discovery exports for utils registry

Environment / app.config Keys
-----------------------------
Policy switches (all optional; secure defaults shown):
    PASSWORD_POLICY_MIN_LENGTH=12
    PASSWORD_POLICY_REQUIRE_UPPER=1
    PASSWORD_POLICY_REQUIRE_LOWER=1
    PASSWORD_POLICY_REQUIRE_DIGIT=1
    PASSWORD_POLICY_REQUIRE_SPECIAL=1
    PASSWORD_POLICY_SPECIAL_CHARS=!"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~

Rotation (days):
    PASSWORD_ROTATION_DAYS=90
"""
from __future__ import annotations

from app.clock import utc_naive
import os
import re
import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple, Any

import bcrypt

logger = logging.getLogger(__name__)


# -----------------------------------------------------------------------------
# Internal helpers: config loading with safe defaults
# -----------------------------------------------------------------------------
def _as_bool(v: Any, default: bool) -> bool:
    if v is None:
        return default
    if isinstance(v, bool):
        return v
    s = str(v).strip().lower()
    if s in {"1", "true", "yes", "y", "on"}:
        return True
    if s in {"0", "false", "no", "n", "off"}:
        return False
    return default


def _as_int(v: Any, default: int) -> int:
    try:
        return int(v)
    except Exception:
        return default


def _load_policy_from_env() -> dict:
    """Load password policy from environment with secure defaults."""
    return {
        "min_length": _as_int(os.getenv("PASSWORD_POLICY_MIN_LENGTH"), 12),
        "require_upper": _as_bool(os.getenv("PASSWORD_POLICY_REQUIRE_UPPER"), True),
        "require_lower": _as_bool(os.getenv("PASSWORD_POLICY_REQUIRE_LOWER"), True),
        "require_digit": _as_bool(os.getenv("PASSWORD_POLICY_REQUIRE_DIGIT"), True),
        "require_special": _as_bool(os.getenv("PASSWORD_POLICY_REQUIRE_SPECIAL"), True),
        "special_chars": os.getenv(
            "PASSWORD_POLICY_SPECIAL_CHARS",
            r"""!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~"""
        ),
        "rotation_days": _as_int(os.getenv("PASSWORD_ROTATION_DAYS"), 90),
    }


def _policy_from_app(app) -> Optional[dict]:
    """
    If a Flask app is present and has config, prefer values from app.config
    (still falling back to env defaults).
    """
    if not app or not hasattr(app, "config"):
        return None

    env = _load_policy_from_env()
    cfg = app.config

    return {
        "min_length": int(cfg.get("PASSWORD_POLICY_MIN_LENGTH", env["min_length"])),
        "require_upper": bool(cfg.get("PASSWORD_POLICY_REQUIRE_UPPER", env["require_upper"])),
        "require_lower": bool(cfg.get("PASSWORD_POLICY_REQUIRE_LOWER", env["require_lower"])),
        "require_digit": bool(cfg.get("PASSWORD_POLICY_REQUIRE_DIGIT", env["require_digit"])),
        "require_special": bool(cfg.get("PASSWORD_POLICY_REQUIRE_SPECIAL", env["require_special"])),
        "special_chars": str(cfg.get("PASSWORD_POLICY_SPECIAL_CHARS", env["special_chars"])),
        "rotation_days": int(cfg.get("PASSWORD_ROTATION_DAYS", env["rotation_days"])),
    }


def _get_effective_policy(app=None) -> dict:
    """
    Determine the effective policy, preferring app.config if present,
    otherwise environment variables, with secure defaults.
    """
    app_policy = _policy_from_app(app)
    return app_policy if app_policy is not None else _load_policy_from_env()


# -----------------------------------------------------------------------------
# Public API
# -----------------------------------------------------------------------------
class PasswordManager:
    """
    Password management for validation, hashing, verification, and rotation.

    Notes
    -----
    - `_validate_password_policy(password)` raises ValueError on failure.
    - `hash_password(password)` returns (hashed_password:str, salt:bytes).
    - `verify_password(plain, hashed)` returns bool.
    - `check_password_age(last_change)` returns True if rotation is due.
    - Configuration is sourced from Flask app.config when available,
      otherwise from environment variables (see file header).
    """

    def __init__(self, app=None):
        self._policy = _get_effective_policy(app)
        self._compiled_special = None  # lazy

        # Precompile special-char regex when required
        if self._policy["require_special"]:
            special = re.escape(self._policy["special_chars"])
            self._compiled_special = re.compile(f"[{special}]")
        logger.debug("PasswordManager initialized with policy: %s", self._policy)

    # -----------------------
    # Validation
    # -----------------------
    def _validate_password_policy(self, password: str) -> bool:
        """
        Validate password against the configured policy.

        Returns
        -------
        True on success.

        Raises
        ------
        ValueError with a human-readable reason when requirements are not met.
        """
        if not isinstance(password, str) or not password:
            raise ValueError("Password must be a non-empty string")

        min_len = self._policy["min_length"]
        if len(password) < min_len:
            raise ValueError(f"Password must be at least {min_len} characters long")

        if self._policy["require_upper"] and not re.search(r"[A-Z]", password):
            raise ValueError("Password must contain at least one uppercase letter")

        if self._policy["require_lower"] and not re.search(r"[a-z]", password):
            raise ValueError("Password must contain at least one lowercase letter")

        if self._policy["require_digit"] and not re.search(r"\d", password):
            raise ValueError("Password must contain at least one digit")

        if self._policy["require_special"]:
            # Use precompiled set of allowed special characters
            if not self._compiled_special.search(password):
                raise ValueError(
                    "Password must contain at least one special character "
                    f"from: {self._policy['special_chars']}"
                )

        return True

    # -----------------------
    # Hashing & verification
    # -----------------------
    def hash_password(self, password: str) -> Tuple[str, bytes]:
        """
        Hash a password with bcrypt.

        Returns
        -------
        (hashed_password:str, salt:bytes)
        """
        # Validate before hashing
        self._validate_password_policy(password)

        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8"), salt

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify a plaintext password against its bcrypt hash.
        """
        if not isinstance(plain_password, str) or not plain_password:
            return False
        if not isinstance(hashed_password, str) or not hashed_password:
            return False

        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                hashed_password.encode("utf-8"),
            )
        except Exception as exc:
            logger.warning("bcrypt verification error: %s", exc)
            return False

    # -----------------------
    # Rotation
    # -----------------------
    def check_password_age(self, last_change: Optional[datetime]) -> bool:
        """
        Return True if the password age exceeds the configured rotation period.

        Parameters
        ----------
        last_change : datetime or None
            Timestamp of the last successful password change.

        Returns
        -------
        bool
            True if rotation is due (or if last_change is None), else False.
        """
        if not isinstance(last_change, datetime):
            return True  # enforce rotation if unknown

        days = max(1, int(self._policy["rotation_days"]))  # never 0
        return (utc_naive() - last_change) > timedelta(days=days)


# -----------------------------------------------------------------------------
# Registry exports (for auto-discovery / auto-registration)
# -----------------------------------------------------------------------------
UTIL_NAMESPACE = "security"
UTIL_EXPORTS = {
    "PasswordManager": PasswordManager,
}


def init_utils(app=None, registry=None) -> None:
    """
    Optional hook executed by the utils registry when this module is loaded.

    This hook currently does nothing but is kept for forward compatibility
    (e.g., warming policy from app.config).
    """
    try:
        # Instantiating once to validate the config early can help fail-fast.
        PasswordManager(app=app)
        logger.info("passwordManager_utils initialized for registry namespace 'security'.")
    except Exception as exc:
        logger.warning("passwordManager_utils init: %s", exc)


__all__ = ["PasswordManager", "UTIL_NAMESPACE", "UTIL_EXPORTS", "init_utils"]
