# -*- coding: utf-8 -*-
# ============================================================================
#                     app/utils/auth/decorators.py
#                Optional Authentication Decorators (Non-Breaking)
# ============================================================================
"""
Optional authentication decorators for route protection.

IMPORTANT: These decorators are OPTIONAL and NON-BREAKING additions.
- Existing routes continue to work without authentication
- Apply decorators only where explicit protection is needed
- Uses existing auth_utils infrastructure (no breaking changes)

Usage Examples:
    from app.utils.auth.decorators import require_auth, require_permission

    # Require authentication (any logged-in user)
    @bp.route('/protected')
    @require_auth
    def protected_route():
        user = g.user  # User info injected by decorator
        return {'message': f'Hello {user["payroll_id"]}'}

    # Require specific permission
    @bp.route('/admin')
    @require_permission('admin')
    def admin_route():
        return {'message': 'Admin access granted'}

    # Require specific role
    @bp.route('/manager')
    @require_role('manager')
    def manager_route():
        return {'message': 'Manager access granted'}

    # Optional authentication (add user to g if present, but don't require)
    @bp.route('/maybe-protected')
    @optional_auth
    def maybe_protected():
        if hasattr(g, 'user'):
            return {'message': f'Hello {g.user["payroll_id"]}'}
        return {'message': 'Hello anonymous'}
"""
from __future__ import annotations

import os
from functools import wraps
from typing import Callable, Any, Optional
import logging

from flask import request, jsonify, g, session, current_app

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Compatibility toggle: ALLOW_TOKEN_QUERY_PARAM
# ---------------------------------------------------------------------------
# Accepting JWT tokens via URL query parameters is a security risk (tokens
# leak via Referer headers, browser history, server logs, and proxies).
#
# Default: False (secure).
# Set env var ALLOW_TOKEN_QUERY_PARAM=true to re-enable legacy behavior
# temporarily while migrating clients to use the Authorization header.
#
# DEPRECATION NOTICE: This toggle will be removed in a future release.
# See SECURITY_COMPAT_DECISIONS.md and AUTH_MIGRATION_NOTES.md.
# ---------------------------------------------------------------------------
_ALLOW_TOKEN_QUERY_PARAM_DEFAULT = False

# Import existing auth utilities (graceful fallback if not available)
try:
    from app.utils.auth.auth_utils import verify_token, AuthUtils
    HAS_AUTH_UTILS = True
except Exception as e:
    logger.warning(f"Auth utilities not available: {e}")
    HAS_AUTH_UTILS = False

    # Minimal fallback stubs (should not be reached in production)
    class AuthUtils:  # type: ignore
        @staticmethod
        def is_authenticated() -> bool:
            return False

        @staticmethod
        def get_current_user() -> Optional[dict]:
            return None

        @staticmethod
        def has_permission(permission: str) -> bool:
            return False

        @staticmethod
        def has_role(role: str) -> bool:
            return False

    def verify_token(token: str) -> Optional[dict]:
        return None


# ============================================================================
# Helper Functions
# ============================================================================

def _is_query_param_token_allowed() -> bool:
    """
    Check whether the legacy query-parameter token path is enabled.

    Resolution order:
    1. Flask app config ``ALLOW_TOKEN_QUERY_PARAM`` (if inside app context)
    2. Environment variable ``ALLOW_TOKEN_QUERY_PARAM``
    3. Module-level default (False — secure by default)
    """
    try:
        cfg_val = current_app.config.get("ALLOW_TOKEN_QUERY_PARAM")
        if cfg_val is not None:
            if isinstance(cfg_val, bool):
                return cfg_val
            return str(cfg_val).strip().lower() in ("true", "1", "yes")
    except RuntimeError:
        pass  # outside app context
    env_val = os.environ.get("ALLOW_TOKEN_QUERY_PARAM", "")
    if env_val:
        return env_val.strip().lower() in ("true", "1", "yes")
    return _ALLOW_TOKEN_QUERY_PARAM_DEFAULT


def _get_token_from_request() -> Optional[str]:
    """
    Extract JWT token from request.

    Checks (in order):
    1. Authorization header (Bearer token)
    2. X-API-Key header
    3. Query parameter ``token`` — **only** if ``ALLOW_TOKEN_QUERY_PARAM``
       is enabled (opt-in legacy mode with deprecation warning).

    Security note
    -------------
    Tokens in URLs leak via Referer headers, browser history, server logs,
    and proxies.  The query-parameter path is disabled by default and will
    be removed in a future release.
    """
    # Check Authorization header
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header.replace('Bearer ', '', 1).strip()

    # Check X-API-Key header
    api_key = request.headers.get('X-API-Key', '')
    if api_key:
        return api_key.strip()

    # Legacy: query parameter (opt-in, deprecated)
    if _is_query_param_token_allowed():
        token = request.args.get('token', '')
        if token:
            import warnings
            warnings.warn(
                "Passing JWT tokens via the 'token' query parameter is deprecated "
                "and will be removed in a future release. Use the Authorization "
                "header (Bearer <token>) instead. "
                "See AUTH_MIGRATION_NOTES.md for details.",
                DeprecationWarning,
                stacklevel=2,
            )
            logger.warning(
                "DEPRECATED: Token received via query parameter for %s. "
                "Migrate clients to use Authorization header.",
                request.path,
            )
            return token.strip()

    return None


def _inject_user_to_g(user_data: dict) -> None:
    """Inject user data into Flask's g object for request context."""
    g.user = user_data


def _error_response(message: str, status_code: int = 401) -> tuple[dict, int]:
    """Return standardized error response."""
    return jsonify({'error': message, 'status': status_code}), status_code


# ============================================================================
# Core Authentication Decorators
# ============================================================================

def require_auth(f: Callable) -> Callable:
    """
    Decorator to require authentication for a route.

    How it works:
    1. Uses a valid token from the Authorization header, if one was sent. It names
       who the request is for, even if someone else is signed in on this browser
    2. Otherwise uses the signed-in session (Flask session)
    3. Falls back to the other token sources (X-API-Key header)
    4. Injects user data into g.user for use in the route
    5. Returns 401 if no valid authentication found

    Args:
        f: The route function to decorate

    Returns:
        Decorated function that requires authentication

    Example:
        @bp.route('/protected')
        @require_auth
        def protected_route():
            user = g.user  # User data available here
            return {'message': f'Hello {user["payroll_id"]}'}
    """
    @wraps(f)
    def decorated_function(*args, **kwargs) -> Any:
        # Method 1: Check for a valid token in the Authorization header
        token = _get_token_from_request()
        payload = verify_token(token) if token else None
        if payload and request.headers.get('Authorization', '').startswith('Bearer '):
            _inject_user_to_g(payload)
            logger.debug(f"Token auth: {payload.get('payroll_id', 'unknown')}")
            return f(*args, **kwargs)

        # Method 2: Check session-based authentication (existing users)
        if AuthUtils.is_authenticated():
            user = AuthUtils.get_current_user()
            if user:
                _inject_user_to_g(user)
                logger.debug(f"Session auth: {user.get('payroll_id', 'unknown')}")
                return f(*args, **kwargs)

        # Method 3: Check the other token sources (API users)
        if token:
            if payload:
                _inject_user_to_g(payload)
                logger.debug(f"Token auth: {payload.get('payroll_id', 'unknown')}")
                return f(*args, **kwargs)
            else:
                logger.warning(f"Invalid token for {request.path}")
                return _error_response('Invalid or expired token', 401)

        # No valid authentication found
        logger.warning(f"Unauthenticated access attempt to {request.path}")
        return _error_response('Authentication required', 401)

    return decorated_function


def optional_auth(f: Callable) -> Callable:
    """
    Decorator to optionally inject user data if authenticated.

    Unlike require_auth, this does NOT block unauthenticated users.
    It simply injects g.user if authentication is present.

    Args:
        f: The route function to decorate

    Returns:
        Decorated function that optionally uses authentication

    Example:
        @bp.route('/maybe-protected')
        @optional_auth
        def maybe_protected():
            if hasattr(g, 'user'):
                return {'message': f'Hello {g.user["payroll_id"]}'}
            return {'message': 'Hello anonymous'}
    """
    @wraps(f)
    def decorated_function(*args, **kwargs) -> Any:
        # Try session authentication
        if AuthUtils.is_authenticated():
            user = AuthUtils.get_current_user()
            if user:
                _inject_user_to_g(user)

        # Try token authentication (only if session didn't work)
        elif (token := _get_token_from_request()):
            payload = verify_token(token)
            if payload:
                _inject_user_to_g(payload)

        # Continue regardless of authentication status
        return f(*args, **kwargs)

    return decorated_function


# ============================================================================
# Permission-Based Decorators
# ============================================================================

def require_permission(permission: str) -> Callable:
    """
    Decorator to require a specific permission for a route.

    This decorator:
    1. First requires authentication (using require_auth)
    2. Then checks if user has the specified permission
    3. Returns 403 if permission is missing

    Args:
        permission: The permission string to check (e.g., 'admin', 'edit_recipes')

    Returns:
        Decorator function

    Example:
        @bp.route('/admin')
        @require_permission('admin')
        def admin_route():
            return {'message': 'Admin access granted'}
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs) -> Any:
            # First ensure user is authenticated
            if not AuthUtils.is_authenticated() and not hasattr(g, 'user'):
                # Try token authentication
                token = _get_token_from_request()
                if token:
                    payload = verify_token(token)
                    if payload:
                        _inject_user_to_g(payload)
                    else:
                        return _error_response('Invalid or expired token', 401)
                else:
                    return _error_response('Authentication required', 401)

            # Check permission
            user = g.user if hasattr(g, 'user') else AuthUtils.get_current_user()
            if not user:
                return _error_response('Authentication required', 401)

            # Check if user has the required permission
            user_permissions = user.get('permissions', [])
            if permission not in user_permissions:
                logger.warning(
                    f"Permission denied: {user.get('payroll_id')} "
                    f"lacks '{permission}' for {request.path}"
                )
                return _error_response(
                    f'Permission denied: requires {permission}',
                    403
                )

            # Permission granted
            return f(*args, **kwargs)

        return decorated_function
    return decorator


def require_role(role: str) -> Callable:
    """
    Decorator to require a specific role for a route.

    This decorator:
    1. First requires authentication (using require_auth)
    2. Then checks if user has the specified role
    3. Returns 403 if role doesn't match

    Args:
        role: The role string to check (e.g., 'admin', 'manager')

    Returns:
        Decorator function

    Example:
        @bp.route('/manager')
        @require_role('manager')
        def manager_route():
            return {'message': 'Manager access granted'}
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs) -> Any:
            # First ensure user is authenticated
            if not AuthUtils.is_authenticated() and not hasattr(g, 'user'):
                # Try token authentication
                token = _get_token_from_request()
                if token:
                    payload = verify_token(token)
                    if payload:
                        _inject_user_to_g(payload)
                    else:
                        return _error_response('Invalid or expired token', 401)
                else:
                    return _error_response('Authentication required', 401)

            # Check role
            user = g.user if hasattr(g, 'user') else AuthUtils.get_current_user()
            if not user:
                return _error_response('Authentication required', 401)

            user_role = user.get('role', '')
            if user_role != role:
                logger.warning(
                    f"Role mismatch: {user.get('payroll_id')} "
                    f"has role '{user_role}', requires '{role}' for {request.path}"
                )
                return _error_response(
                    f'Access denied: requires {role} role',
                    403
                )

            # Role granted
            return f(*args, **kwargs)

        return decorated_function
    return decorator


# ============================================================================
# Multi-Role/Permission Decorators
# ============================================================================

def require_any_role(*roles: str) -> Callable:
    """
    Decorator to require any one of multiple roles.

    Args:
        *roles: Variable number of role strings

    Example:
        @bp.route('/staff')
        @require_any_role('manager', 'supervisor', 'admin')
        def staff_route():
            return {'message': 'Staff access granted'}
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs) -> Any:
            # First ensure user is authenticated
            if not AuthUtils.is_authenticated() and not hasattr(g, 'user'):
                token = _get_token_from_request()
                if token:
                    payload = verify_token(token)
                    if payload:
                        _inject_user_to_g(payload)
                    else:
                        return _error_response('Invalid or expired token', 401)
                else:
                    return _error_response('Authentication required', 401)

            # Check if user has any of the required roles
            user = g.user if hasattr(g, 'user') else AuthUtils.get_current_user()
            if not user:
                return _error_response('Authentication required', 401)

            user_role = user.get('role', '')
            if user_role not in roles:
                logger.warning(
                    f"Role mismatch: {user.get('payroll_id')} "
                    f"has role '{user_role}', requires one of {roles}"
                )
                return _error_response(
                    f'Access denied: requires one of {", ".join(roles)}',
                    403
                )

            return f(*args, **kwargs)

        return decorated_function
    return decorator


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'require_auth',
    'optional_auth',
    'require_permission',
    'require_role',
    'require_any_role',
]
