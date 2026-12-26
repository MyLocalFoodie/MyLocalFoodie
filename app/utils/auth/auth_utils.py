# -*- coding: utf-8 -*-
# -------------------------------------------- #
#            utils/auth/auth_utils.py          #
# -------------------------------------------- #
"""
Authentication & session utilities

Highlights
----------
- Uses PasswordManager (utils.security.passwordManager_utils) for hashing,
  verification, policy, and optional pepper/rounds config (via env/app config).
- JWT creation/verification with optional issuer/audience and standard claims.
- Safe serialization for Flask session (ObjectId-safe).
- Optional Google OAuth support (auto-stubbed if libs not available).
- Rate-limit helper for login attempts (session-scoped).
- Backward-compatible field resolution for flat/nested user documents.
- Registry exports for auto-discovery/auto-registration.

Environment / Config (optional)
-------------------------------
SECRET_KEY                  (required, app-level)
JWT_ISSUER                  (optional)
JWT_AUDIENCE                (optional)
JWT_DEFAULT_EXPIRY_HOURS    (optional, default: 8)
GOOGLE_OAUTH: via config.google_oauth_config.GoogleOAuthConfig if present.

Mongo access
------------
- Tries current_app.mongo.db
- Else uses current_app.config["MONGO_DB"] if injected directly

Collection
----------
USERS_COLLECTION = "business_users"
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple, Iterable
import logging
import re
from datetime import datetime, timedelta

from flask import current_app, session, g
from bson import ObjectId
import jwt

# -----------------------------------------------------------------------------
# Optional Google OAuth imports (graceful fallback)
# -----------------------------------------------------------------------------
HAS_GOOGLE_OAUTH = False
try:
    from google.oauth2 import credentials
    from google.auth.transport.requests import Request
    from config.google_oauth_config import GoogleOAuthConfig  # type: ignore

    # Provide sane defaults if missing
    if not hasattr(GoogleOAuthConfig, "TOKEN_EXPIRY_SECONDS"):
        setattr(GoogleOAuthConfig, "TOKEN_EXPIRY_SECONDS", 8 * 3600)  # 8h
    if not hasattr(GoogleOAuthConfig, "SESSION_KEYS"):
        class _SessionKeys:
            credentials = "google_credentials"
            last_refresh = "google_last_refresh"
        setattr(GoogleOAuthConfig, "SESSION_KEYS", _SessionKeys)
    if not hasattr(GoogleOAuthConfig, "LOGIN_ATTEMPT_WINDOW"):
        setattr(GoogleOAuthConfig, "LOGIN_ATTEMPT_WINDOW", 300)  # 5 minutes
    if not hasattr(GoogleOAuthConfig, "MAX_LOGIN_ATTEMPTS"):
        setattr(GoogleOAuthConfig, "MAX_LOGIN_ATTEMPTS", 5)

    HAS_GOOGLE_OAUTH = True
except Exception:
    HAS_GOOGLE_OAUTH = False

# -----------------------------------------------------------------------------
# Local utilities (graceful fallbacks)
# -----------------------------------------------------------------------------
try:
    from utils.security.passwordManager_utils import PasswordManager  # type: ignore
except Exception:
    # Ultra-minimal fallback if import ever fails (shouldn't in prod)
    import bcrypt

    class PasswordManager:  # type: ignore
        def verify_password(self, plain_password: str, hashed_password: str) -> bool:
            return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

        def hash_password(self, password: str) -> tuple[str, bytes]:
            salt = bcrypt.gensalt()
            hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
            return hashed.decode("utf-8"), salt

        def _validate_password_policy(self, password: str) -> bool:
            if len(password) < 12:
                raise ValueError("Password must be at least 12 characters long")
            return True

        def check_password_age(self, last_change: datetime) -> bool:
            return (datetime.utcnow() - last_change) > timedelta(days=90)

try:
    from utils.security_utils import generate_secure_token  # type: ignore
except Exception:
    import secrets
    def generate_secure_token(length: int = 32) -> str:
        return secrets.token_hex(length)

try:
    from utils.logging_utils import log_security_event  # type: ignore
except Exception:
    def log_security_event(event_type: str, user_id: str | None, message: str, success: bool = True) -> None:
        logging.getLogger(__name__).info(f"[security] {event_type} uid={user_id} success={success} :: {message}")

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# Constants & Helpers
# -----------------------------------------------------------------------------
USERS_COLLECTION = "business_users"

# Payroll format D<code>-<6 digits>, e.g., DK-308020
_PAYROLL_RE = r"^D[KBROFPSGW]-\d{6}$"


def validate_payroll_id(payroll_id: str) -> bool:
    """Validate payroll ID format."""
    return bool(re.match(_PAYROLL_RE, payroll_id or ""))


def _get_db():
    """
    Resolve DB handle from Flask app.
    Tries current_app.mongo.db, then current_app.config["MONGO_DB"] (pre-injected).
    """
    if hasattr(current_app, "mongo") and hasattr(current_app.mongo, "db"):
        return current_app.mongo.db
    if "MONGO_DB" in current_app.config:
        return current_app.config["MONGO_DB"]
    raise RuntimeError("No MongoDB connection available in current_app")


def _oid_str(v: Any) -> Any:
    """Convert ObjectId to str (no-op for other values)."""
    return str(v) if isinstance(v, ObjectId) else v


def serialize_objectid(obj):
    """For json.dumps default=... compatibility."""
    if isinstance(obj, ObjectId):
        return str(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def get_user_field_value(user: Dict[str, Any], field_path: str, default: Any = None) -> Any:
    """
    Fetch value from flat or dotted-path in dict (ObjectId -> str).
    """
    if not user:
        return default
    if field_path in user:
        return _oid_str(user[field_path])
    parts = field_path.split(".")
    cur: Any = user
    for p in parts:
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return default
    return _oid_str(cur)


def sanitize_for_session(obj: Any) -> Any:
    """
    Ensure session-safe serialization (ObjectId -> str, nested lists/dicts).
    """
    if isinstance(obj, dict):
        return {k: sanitize_for_session(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_for_session(v) for v in obj]
    if isinstance(obj, tuple):
        return [sanitize_for_session(v) for v in obj]  # tuples -> lists for JSON
    if isinstance(obj, ObjectId):
        return str(obj)
    return obj


# -----------------------------------------------------------------------------
# Password helpers (delegate to PasswordManager)
# -----------------------------------------------------------------------------
def hash_password(password: str) -> str:
    """
    Hash a password using PasswordManager (honors env pepper/rounds when configured).
    Returns a string hash suitable for storage.
    """
    pm = PasswordManager()
    pm._validate_password_policy(password)
    hashed, _salt = pm.hash_password(password)
    return hashed


def check_password(stored_hash: str, password: str) -> bool:
    """Verify plaintext password against stored hash."""
    try:
        return PasswordManager().verify_password(password, stored_hash)
    except Exception as e:
        logger.error(f"Password verify error: {e}")
        return False


# -----------------------------------------------------------------------------
# JWT helpers
# -----------------------------------------------------------------------------
def _jwt_default_expiry() -> timedelta:
    hours = int(current_app.config.get("JWT_DEFAULT_EXPIRY_HOURS", 8))
    return timedelta(hours=hours)


def _jwt_signing_key() -> str:
    """
    Return the key used to sign/verify JWTs.
    Prefers JWT_SECRET_KEY if configured (defense in depth: separates JWT
    signing from Flask session signing). Falls back to SECRET_KEY.
    """
    return current_app.config.get("JWT_SECRET_KEY") or current_app.config["SECRET_KEY"]


def generate_token(user_data: Dict[str, Any], expiry: Optional[timedelta] = None) -> str:
    """
    Create a signed JWT for a user (HS256).
    Payload includes payroll_id, email, role, business/venue/work_area context.
    Adds exp/iat, and optional iss/aud if configured.

    Args:
        user_data: user dict (flat or nested)
        expiry: timedelta override; if None, uses JWT_DEFAULT_EXPIRY_HOURS or 8h
    """
    if "SECRET_KEY" not in current_app.config:
        raise RuntimeError("SECRET_KEY not configured")

    sanitized = sanitize_for_session(user_data)
    exp_delta = expiry or _jwt_default_expiry()
    now = datetime.utcnow()
    payload = {
        "payroll_id": get_user_field_value(sanitized, "payroll_id",
                     get_user_field_value(sanitized, "pay_details.payroll_id")),
        "email": get_user_field_value(sanitized, "work_email",
                  get_user_field_value(sanitized, "pay_details.email_work", "")),
        "role": get_user_field_value(sanitized, "role_name",
                 get_user_field_value(sanitized, "role", "")),
        "business_id": get_user_field_value(sanitized, "company_id",
                        get_user_field_value(sanitized, "linked.business_id", "")),
        "venue_id": get_user_field_value(sanitized, "venue_id",
                     get_user_field_value(sanitized, "linked.venue_id", "")),
        "work_area_id": get_user_field_value(sanitized, "work_area_id", ""),
        "iat": now,
        "exp": now + exp_delta,
    }

    issuer = current_app.config.get("JWT_ISSUER")
    audience = current_app.config.get("JWT_AUDIENCE")
    if issuer:
        payload["iss"] = issuer
    if audience:
        payload["aud"] = audience

    token = jwt.encode(payload, _jwt_signing_key(), algorithm="HS256")
    log_security_event("token_created", payload.get("payroll_id"), "JWT created", success=True)
    return token


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify a JWT (HS256). Honors optional iss/aud if configured.
    Returns decoded payload or None if invalid/expired.
    """
    try:
        kwargs: Dict[str, Any] = {"algorithms": ["HS256"], "key": _jwt_signing_key()}
        audience = current_app.config.get("JWT_AUDIENCE")
        issuer = current_app.config.get("JWT_ISSUER")
        if audience:
            kwargs["audience"] = audience
        if issuer:
            kwargs["issuer"] = issuer
        return jwt.decode(token, **kwargs)
    except jwt.ExpiredSignatureError:
        logger.warning("JWT expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid JWT: {e}")
        return None
    except Exception as e:
        logger.error(f"JWT verification error: {e}")
        return None


# -----------------------------------------------------------------------------
# User lookups
# -----------------------------------------------------------------------------
def find_user_by_payroll_id(payroll_id: str) -> Optional[Dict[str, Any]]:
    """Find a user by payroll_id (tries flat and nested structures)."""
    try:
        db = _get_db()
        user = db[USERS_COLLECTION].find_one({"payroll_id": payroll_id}) or \
               db[USERS_COLLECTION].find_one({"pay_details.payroll_id": payroll_id})
        if not user:
            logger.warning(f"User not found for payroll_id={payroll_id}")
        return user
    except Exception as e:
        logger.error(f"find_user_by_payroll_id error: {e}")
        return None


def find_active_user_by_work_email(email: str) -> Optional[Dict[str, Any]]:
    """
    Find the one active staff member with this work email, ignoring case.

    Returns None if nobody matches or several staff share the email.
    Database errors are raised, so an outage isn't reported as "no match".
    """
    email = (email or "").strip()
    if not email:
        return None

    pattern = {"$regex": f"^{re.escape(email)}$", "$options": "i"}
    matches = list(_get_db()[USERS_COLLECTION].find({
        "$or": [{"work_email": pattern}, {"pay_details.email_work": pattern}],
        "status": {"$ne": "inactive"},
    }).limit(2))
    if len(matches) > 1:
        logger.error("Several active staff share one work email; refusing to pick one")
    return matches[0] if len(matches) == 1 else None


# -----------------------------------------------------------------------------
# AuthError
# -----------------------------------------------------------------------------
class AuthError(Exception):
    """Custom exception for authentication errors."""
    def __init__(self, message: str, error_code: str = "AUTH_ERROR"):
        super().__init__(message)
        self.message = message
        self.error_code = error_code


# -----------------------------------------------------------------------------
# AuthUtils (class facade)
# -----------------------------------------------------------------------------
class AuthUtils:
    """Authentication utilities facade for views/services."""

    # ---------- Session-safe serialization ----------
    @staticmethod
    def sanitize_for_session(obj: Any) -> Any:
        return sanitize_for_session(obj)

    # ---------- JWT session tokens ----------
    @staticmethod
    def create_session_token(user_data: Dict[str, Any]) -> str:
        try:
            exp_seconds = 8 * 3600
            if HAS_GOOGLE_OAUTH and hasattr(GoogleOAuthConfig, "TOKEN_EXPIRY_SECONDS"):
                exp_seconds = int(getattr(GoogleOAuthConfig, "TOKEN_EXPIRY_SECONDS", exp_seconds))
            return generate_token(user_data, expiry=timedelta(seconds=exp_seconds))
        except Exception as e:
            logger.error(f"create_session_token error: {e}")
            raise AuthError(f"Failed to create session token: {e}")

    @staticmethod
    def verify_session_token(token: str) -> Dict[str, Any]:
        payload = verify_token(token)
        if payload is None:
            # We don't expose which exact failure here (security-friendly)
            raise AuthError("Invalid or expired session token", "INVALID_TOKEN")
        return payload

    # ---------- Session init / teardown ----------
    @staticmethod
    def initialize_session(user_data: Dict[str, Any], google_credentials: Optional[Dict] = None) -> None:
        try:
            sanitized_user = sanitize_for_session(user_data)

            # Mitigate session fixation: clear old session data before
            # populating with authenticated user info.  Flask's default
            # cookie-based sessions regenerate the cookie value implicitly
            # when the dict contents change after clear().
            session.clear()

            session["user"] = {
                "payroll_id": get_user_field_value(sanitized_user, "payroll_id",
                              get_user_field_value(sanitized_user, "pay_details.payroll_id")),
                "email_work": get_user_field_value(sanitized_user, "work_email",
                               get_user_field_value(sanitized_user, "pay_details.email_work")),
                "role": get_user_field_value(sanitized_user, "role_name",
                         get_user_field_value(sanitized_user, "role")),
                "business_id": get_user_field_value(sanitized_user, "company_id",
                                get_user_field_value(sanitized_user, "linked.business_id")),
                "venue_id": get_user_field_value(sanitized_user, "venue_id",
                             get_user_field_value(sanitized_user, "linked.venue_id")),
                "work_area_id": get_user_field_value(sanitized_user, "work_area_id"),
                "work_area_name": get_user_field_value(sanitized_user, "work_area_name"),
                # Add optional convenience for templates:
                "venue_name": get_user_field_value(sanitized_user, "venue_name",
                               get_user_field_value(sanitized_user, "linked.venue_name", "")),
                "first_name": get_user_field_value(sanitized_user, "first_name", ""),
                "preferred_name": get_user_field_value(sanitized_user, "preferred_name", ""),
                "permissions": get_user_field_value(sanitized_user, "permissions", []),
            }

            if google_credentials and HAS_GOOGLE_OAUTH:
                creds_key = getattr(GoogleOAuthConfig.SESSION_KEYS, "credentials", "google_credentials")
                refresh_key = getattr(GoogleOAuthConfig.SESSION_KEYS, "last_refresh", "google_last_refresh")
                session[creds_key] = sanitize_for_session(google_credentials)
                session[refresh_key] = datetime.utcnow().isoformat()

            g.user = session["user"]
            log_security_event("login", session["user"]["payroll_id"], "Session initialized", success=True)

        except Exception as e:
            logger.error(f"initialize_session error: {e}")
            raise AuthError(f"Failed to initialize session: {e}")

    @staticmethod
    def end_session() -> None:
        try:
            uid = session.get("user", {}).get("payroll_id")
            if uid:
                log_security_event("logout", uid, "User logged out", success=True)
            session.clear()
            if hasattr(g, "user"):
                delattr(g, "user")
        except Exception as e:
            logger.error(f"end_session error: {e}")
            raise AuthError(f"Failed to end session: {e}")

    # ---------- Rate limiting (session-scoped) ----------
    @staticmethod
    def validate_login_attempt(payroll_id: str) -> Tuple[bool, Optional[str]]:
        """
        Session-scoped rate limiting: MAX_LOGIN_ATTEMPTS per LOGIN_ATTEMPT_WINDOW seconds.
        """
        try:
            attempts_key = f"login_attempts_{payroll_id}"
            now = datetime.utcnow()

            window = 300
            max_attempts = 5
            if HAS_GOOGLE_OAUTH:
                window = int(getattr(GoogleOAuthConfig, "LOGIN_ATTEMPT_WINDOW", window))
                max_attempts = int(getattr(GoogleOAuthConfig, "MAX_LOGIN_ATTEMPTS", max_attempts))

            attempts = session.get(attempts_key, [])
            cleaned = []
            for ts in attempts:
                try:
                    t = datetime.fromisoformat(ts) if isinstance(ts, str) else ts
                except Exception:
                    continue
                if (now - t).total_seconds() < window:
                    cleaned.append(t)

            if len(cleaned) >= max_attempts:
                return False, "Too many login attempts. Please try again later."

            cleaned.append(now)
            session[attempts_key] = [t.isoformat() for t in cleaned]
            return True, None

        except Exception as e:
            logger.error(f"validate_login_attempt error: {e}")
            return False, "Login validation error"

    @staticmethod
    def clear_login_attempts(payroll_id: str) -> None:
        try:
            session.pop(f"login_attempts_{payroll_id}", None)
        except Exception as e:
            logger.error(f"clear_login_attempts error: {e}")

    # ---------- Convenience checks ----------
    @staticmethod
    def get_current_user() -> Optional[Dict[str, Any]]:
        return session.get("user")

    @staticmethod
    def is_authenticated() -> bool:
        return "user" in session

    @staticmethod
    def has_role(role: str) -> bool:
        return session.get("user", {}).get("role") == role

    @staticmethod
    def has_permission(permission: str) -> bool:
        return permission in session.get("user", {}).get("permissions", [])

    # ---------- User/password auth ----------
    @staticmethod
    def authenticate_user(user_id: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate user by payroll_id or email (flat or nested doc).
        Inactive staff are treated as not found.
        """
        try:
            db = _get_db()
            user: Optional[Dict[str, Any]] = None
            active = {"status": {"$ne": "inactive"}}

            if validate_payroll_id(user_id):
                user = db[USERS_COLLECTION].find_one({"payroll_id": user_id, **active}) or \
                       db[USERS_COLLECTION].find_one({"pay_details.payroll_id": user_id, **active})

            if not user and "@" in (user_id or ""):
                user = db[USERS_COLLECTION].find_one({"work_email": user_id, **active}) or \
                       db[USERS_COLLECTION].find_one({"pay_details.email_work": user_id, **active})

            if not user:
                logger.warning(f"authenticate_user: no active user found ({user_id})")
                return None

            stored_hash = get_user_field_value(user, "password",
                           get_user_field_value(user, "pay_details.password"))
            if not stored_hash:
                logger.warning(f"authenticate_user: no stored hash for ({user_id})")
                return None

            if not check_password(stored_hash, password):
                logger.warning(f"authenticate_user: invalid password for ({user_id})")
                return None

            return user

        except Exception as e:
            logger.error(f"authenticate_user error: {e}")
            return None


# -----------------------------------------------------------------------------
# Registry exports (for auto-discovery / auto-registration)
# -----------------------------------------------------------------------------
REGISTRY_NAMESPACE = "utils.auth"
__registry_exports__ = {
    # functions
    "validate_payroll_id": validate_payroll_id,
    "hash_password": hash_password,
    "check_password": check_password,
    "generate_token": generate_token,
    "verify_token": verify_token,
    "find_user_by_payroll_id": find_user_by_payroll_id,
    "find_active_user_by_work_email": find_active_user_by_work_email,
    # class
    "AuthUtils": AuthUtils,
}


def get_registry_exports() -> Dict[str, Any]:
    return dict(__registry_exports__)


__all__ = [
    "AuthError",
    "AuthUtils",
    "validate_payroll_id",
    "hash_password",
    "check_password",
    "generate_token",
    "verify_token",
    "find_user_by_payroll_id",
    "REGISTRY_NAMESPACE",
    "get_registry_exports",
]
