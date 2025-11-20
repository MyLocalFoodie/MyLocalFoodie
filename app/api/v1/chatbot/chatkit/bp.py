# -*- coding: utf-8 -*-
# ============================================================================
#                  app/api/v1/chatbot/chatkit/bp.py
#            OpenAI ChatKit Session Management Blueprint
# ============================================================================
"""
OpenAI ChatKit session management endpoint for MyLocalFoodie.

This blueprint provides ChatKit session creation with:
- Persona-based workflow selection
- Session cookie management for user persistence
- Configurable workflow IDs based on persona
- Comprehensive error handling and logging
- CSRF protection and MongoDB sanitization
- Authentication requirements

Endpoints:
    POST /api/v1/chatbot/chatkit/create-session
        - Creates a new ChatKit session with OpenAI
        - Returns client_secret and expires_after
        - Supports persona-based workflow routing
        - Manages session cookies for user tracking

Environment Variables:
    OPENAI_API_KEY: Required - OpenAI API key for authentication
    CHATKIT_API_BASE: Optional - Custom ChatKit API base URL
                      (defaults to https://api.openai.com)

Security Features:
    - @require_auth: Requires user authentication
    - @sanitize_request_json(): Prevents NoSQL injection
    - CSRF protection via Flask-WTF
    - Secure session cookie management (HttpOnly, SameSite, Secure in production)

Usage Example:
    POST /api/v1/chatbot/chatkit/create-session
    Content-Type: application/json
    Authorization: Bearer <token>

    {
        "persona": "hr-pro",
        "workflow_id": "workflow_abc123",  // optional, auto-selected if omitted
        "chatkit_configuration": {
            "file_upload": {
                "enabled": false
            }
        }
    }

    Response:
    {
        "ok": true,
        "client_secret": "cs_...",
        "expires_after": 3600,
        "workflow_id": "workflow_abc123",
        "persona": "hr-pro",
        "user_id": "usr_..."
    }
"""

from __future__ import annotations

import logging
import os
import traceback
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from flask import Blueprint, current_app, g, jsonify, request, make_response

# Security imports - authentication and input sanitization
from app.utils.auth.decorators import require_auth
from app.utils.validation.mongodb_sanitization import sanitize_request_json

# OpenAI SDK
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False
    OpenAI = None

# ============================================================================
# Blueprint Configuration
# ============================================================================

bp = Blueprint(
    "chatkit",
    __name__,
    url_prefix="/api/v1/chatbot/chatkit"
)

logger = logging.getLogger(__name__)

# ============================================================================
# Constants
# ============================================================================

DEFAULT_CHATKIT_BASE = "https://api.openai.com"
SESSION_COOKIE_NAME = "chatkit_session_id"
SESSION_COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 days in seconds

# Persona to Workflow ID mapping
# This maps persona names to their corresponding ChatKit workflow IDs
# Update this mapping as new personas/workflows are added
PERSONA_WORKFLOW_MAP: Dict[str, str] = {
    "default": os.getenv("CHATKIT_DEFAULT_WORKFLOW_ID", ""),
    "hr-pro": os.getenv("CHATKIT_HR_PRO_WORKFLOW_ID", ""),
    "hr-manager": os.getenv("CHATKIT_HR_MANAGER_WORKFLOW_ID", ""),
    "maestro": os.getenv("CHATKIT_MAESTRO_WORKFLOW_ID", ""),
    "chef": os.getenv("CHATKIT_CHEF_WORKFLOW_ID", ""),
    "nutritionist": os.getenv("CHATKIT_NUTRITIONIST_WORKFLOW_ID", ""),
}

# ============================================================================
# Error Response Helpers
# ============================================================================

def _bad_request(msg: str, **extra) -> tuple:
    """
    Return a 400 Bad Request response.

    Args:
        msg: Error message to return
        **extra: Additional fields to include in response

    Returns:
        Tuple of (jsonify response, status_code)
    """
    payload = {"ok": False, "error": msg}
    if extra:
        payload.update(extra)
    return jsonify(payload), 400


def _unauthorized(msg: str = "Authentication required") -> tuple:
    """
    Return a 401 Unauthorized response.

    Args:
        msg: Error message to return

    Returns:
        Tuple of (jsonify response, status_code)
    """
    return jsonify({"ok": False, "error": msg}), 401


def _server_error(msg: str, *, exc: Optional[BaseException] = None) -> tuple:
    """
    Return a 500 Internal Server Error response.

    Includes debug information (traceback) when app.debug is True.

    Args:
        msg: Error message to return
        exc: Optional exception to log and include in debug mode

    Returns:
        Tuple of (jsonify response, status_code)
    """
    payload = {"ok": False, "error": msg}

    if exc is not None:
        current_app.logger.exception(msg)
        if current_app.debug:
            payload["debug"] = {
                "type": type(exc).__name__,
                "message": str(exc),
                "traceback": traceback.format_exc(limit=10),
            }

    return jsonify(payload), 500


# ============================================================================
# Session Cookie Management
# ============================================================================

def _get_cookie_value(cookie_header: Optional[str], name: str) -> Optional[str]:
    """
    Extract a specific cookie value from the Cookie header.

    Args:
        cookie_header: The Cookie header string
        name: The cookie name to extract

    Returns:
        Cookie value if found, None otherwise
    """
    if not cookie_header:
        return None

    cookies = cookie_header.split(";")
    for cookie in cookies:
        parts = cookie.split("=", 1)
        if len(parts) != 2:
            continue

        cookie_name, cookie_value = parts
        if cookie_name.strip() == name:
            return cookie_value.strip()

    return None


def _generate_user_id() -> str:
    """
    Generate a unique user ID for ChatKit sessions.

    Uses UUID4 for cryptographically secure random IDs.

    Returns:
        A unique user ID string
    """
    return str(uuid.uuid4())


def _resolve_user_id(request_obj) -> tuple[str, Optional[str]]:
    """
    Resolve user ID from existing session cookie or generate new one.

    Priority:
    1. Check for authenticated user (g.user from @require_auth)
    2. Check for existing chatkit_session_id cookie
    3. Generate new UUID

    Args:
        request_obj: Flask request object

    Returns:
        Tuple of (user_id, new_cookie_value_or_none)
        - user_id: The resolved or generated user ID
        - new_cookie_value_or_none: Serialized cookie string if new ID was generated,
                                     None if existing cookie was used
    """
    # Priority 1: Use authenticated user's ID if available
    if hasattr(g, 'user') and g.user:
        user_id = g.user.get('payroll_id') or g.user.get('id') or g.user.get('user_id')
        if user_id:
            logger.debug(f"Using authenticated user ID: {user_id}")
            return str(user_id), None

    # Priority 2: Check for existing session cookie
    cookie_header = request_obj.headers.get("Cookie")
    existing_cookie = _get_cookie_value(cookie_header, SESSION_COOKIE_NAME)

    if existing_cookie:
        logger.debug(f"Reusing existing session cookie")
        return existing_cookie, None

    # Priority 3: Generate new user ID
    new_user_id = _generate_user_id()
    logger.debug(f"Generated new user ID: {new_user_id}")

    return new_user_id, _serialize_session_cookie(new_user_id)


def _serialize_session_cookie(value: str) -> str:
    """
    Serialize a session cookie with appropriate security attributes.

    Attributes:
    - HttpOnly: Prevents JavaScript access (XSS protection)
    - SameSite=Lax: CSRF protection
    - Secure: Only sent over HTTPS (in production)
    - Max-Age: Cookie expiration time

    Args:
        value: The cookie value to set

    Returns:
        Serialized cookie string ready for Set-Cookie header
    """
    from urllib.parse import quote

    attributes = [
        f"{SESSION_COOKIE_NAME}={quote(value)}",
        "Path=/",
        f"Max-Age={SESSION_COOKIE_MAX_AGE}",
        "HttpOnly",
        "SameSite=Lax",
    ]

    # Only set Secure flag in production
    if not current_app.debug and os.getenv("FLASK_ENV") == "production":
        attributes.append("Secure")

    return "; ".join(attributes)


# ============================================================================
# Workflow Resolution
# ============================================================================

def _resolve_workflow_id(persona: Optional[str], explicit_workflow_id: Optional[str]) -> Optional[str]:
    """
    Resolve the ChatKit workflow ID based on persona or explicit ID.

    Resolution order:
    1. Use explicit workflow_id if provided
    2. Look up persona in PERSONA_WORKFLOW_MAP
    3. Fall back to default workflow
    4. Return None if no workflow found

    Args:
        persona: Persona name (e.g., "hr-pro", "chef")
        explicit_workflow_id: Explicitly provided workflow ID

    Returns:
        Resolved workflow ID string, or None if not found
    """
    # Priority 1: Explicit workflow ID
    if explicit_workflow_id:
        logger.debug(f"Using explicit workflow_id: {explicit_workflow_id}")
        return explicit_workflow_id

    # Priority 2: Persona mapping
    if persona:
        normalized_persona = persona.strip().lower()
        workflow_id = PERSONA_WORKFLOW_MAP.get(normalized_persona)

        if workflow_id:
            logger.debug(f"Resolved persona '{persona}' to workflow_id: {workflow_id}")
            return workflow_id
        else:
            logger.warning(f"Persona '{persona}' not found in workflow map")

    # Priority 3: Default workflow
    default_workflow = PERSONA_WORKFLOW_MAP.get("default")
    if default_workflow:
        logger.debug(f"Using default workflow_id: {default_workflow}")
        return default_workflow

    # No workflow found
    logger.warning("No workflow ID could be resolved")
    return None


# ============================================================================
# ChatKit API Integration
# ============================================================================

def _extract_upstream_error(response_json: Optional[Dict[str, Any]]) -> Optional[str]:
    """
    Extract error message from OpenAI ChatKit API response.

    Handles various error response formats:
    - {"error": "message"}
    - {"error": {"message": "..."}}
    - {"details": "message"}
    - {"message": "message"}

    Args:
        response_json: Parsed JSON response from ChatKit API

    Returns:
        Extracted error message string, or None if no error found
    """
    if not response_json:
        return None

    # Check direct error field
    error = response_json.get("error")
    if isinstance(error, str):
        return error

    if isinstance(error, dict):
        message = error.get("message")
        if isinstance(message, str):
            return message

    # Check details field
    details = response_json.get("details")
    if isinstance(details, str):
        return details

    # Check message field
    message = response_json.get("message")
    if isinstance(message, str):
        return message

    return None


def _create_chatkit_session(
    api_key: str,
    workflow_id: str,
    user_id: str,
    api_base: str,
    file_upload_enabled: bool = False
) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
    """
    Create a ChatKit session with OpenAI API.

    Args:
        api_key: OpenAI API key
        workflow_id: ChatKit workflow ID
        user_id: User identifier for the session
        api_base: ChatKit API base URL
        file_upload_enabled: Whether to enable file uploads

    Returns:
        Tuple of (response_json, error_message)
        - response_json: Parsed JSON response if successful
        - error_message: Error message if failed, None if successful
    """
    try:
        # Initialize OpenAI client
        client = OpenAI(
            api_key=api_key,
            base_url=api_base,
            timeout=30.0,
        )

        # Prepare request payload
        payload = {
            "workflow": {"id": workflow_id},
            "user": user_id,
            "chatkit_configuration": {
                "file_upload": {
                    "enabled": file_upload_enabled
                }
            }
        }

        logger.debug(f"Creating ChatKit session for workflow={workflow_id}, user={user_id}")

        # Make API request
        # Note: Using the client's internal HTTP client for direct API access
        # since ChatKit is not yet a first-class OpenAI SDK feature
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "OpenAI-Beta": "chatkit_beta=v1",
        }

        url = f"{api_base}/v1/chatkit/sessions"

        with httpx.Client(timeout=30.0) as http_client:
            response = http_client.post(url, json=payload, headers=headers)

        # Parse response
        response_json = response.json() if response.content else {}

        if response.status_code != 200:
            error_msg = _extract_upstream_error(response_json)
            logger.error(
                f"ChatKit session creation failed: "
                f"status={response.status_code}, "
                f"error={error_msg or response.text}"
            )
            return None, error_msg or f"ChatKit API error: {response.status_code}"

        logger.info(f"ChatKit session created successfully for user={user_id}")
        return response_json, None

    except ImportError as e:
        logger.error("httpx library not installed", exc_info=True)
        return None, "Server configuration error: missing httpx dependency"

    except Exception as e:
        logger.error(f"ChatKit session creation exception: {e}", exc_info=True)
        return None, f"Failed to create ChatKit session: {str(e)}"


# ============================================================================
# Routes
# ============================================================================

@bp.route("/health", methods=["GET"])
def health():
    """
    Health check endpoint for ChatKit integration.

    Returns:
        JSON response with service status and configuration info
    """
    return jsonify({
        "ok": True,
        "service": "chatkit",
        "version": "1.0.0",
        "openai_sdk_available": HAS_OPENAI,
        "api_key_configured": bool(os.getenv("OPENAI_API_KEY")),
        "api_base": os.getenv("CHATKIT_API_BASE", DEFAULT_CHATKIT_BASE),
        "personas_configured": len([k for k, v in PERSONA_WORKFLOW_MAP.items() if v]),
    }), 200


@bp.route("/create-session", methods=["POST"])
@require_auth  # ✅ Require authentication
@sanitize_request_json()  # ✅ Prevent NoSQL injection
def create_session():
    """
    Create a new ChatKit session with OpenAI.

    This endpoint creates a ChatKit session that can be used to establish
    a real-time chat connection with OpenAI's ChatKit API. The session
    includes a client_secret for authentication and supports persona-based
    workflow routing.

    Request Body (JSON):
        {
            "persona": str (optional) - Persona name for workflow routing
            "workflow_id": str (optional) - Explicit workflow ID (overrides persona)
            "workflow": {  (optional) - Alternative workflow specification
                "id": str - Workflow ID
            }
            "chatkit_configuration": {  (optional)
                "file_upload": {
                    "enabled": bool - Enable file uploads (default: false)
                }
            }
        }

    Returns:
        200 OK:
            {
                "ok": true,
                "client_secret": "cs_...",  // Use this for ChatKit WebSocket auth
                "expires_after": 3600,      // Seconds until expiration
                "workflow_id": "workflow_...",
                "persona": "hr-pro",
                "user_id": "usr_..."
            }

        400 Bad Request:
            {
                "ok": false,
                "error": "Missing workflow_id or persona"
            }

        401 Unauthorized:
            {
                "ok": false,
                "error": "Authentication required"
            }

        500 Internal Server Error:
            {
                "ok": false,
                "error": "Failed to create ChatKit session",
                "debug": { ... }  // Only in debug mode
            }

    Headers:
        Set-Cookie: chatkit_session_id=...  // Session persistence cookie
    """
    # Check OpenAI SDK availability
    if not HAS_OPENAI:
        return _server_error(
            "OpenAI SDK not installed. Install with: pip install openai"
        )

    # Check API key configuration
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _server_error("Missing OPENAI_API_KEY environment variable")

    # Parse request body (already sanitized by @sanitize_request_json)
    try:
        payload = request.get_json(silent=True) or {}
    except Exception as e:
        logger.warning(f"Failed to parse request JSON: {e}")
        return _bad_request("Invalid JSON in request body")

    # Extract parameters
    persona = (payload.get("persona") or "").strip() or None
    explicit_workflow_id = payload.get("workflow_id") or payload.get("workflow", {}).get("id")
    file_upload_enabled = (
        payload.get("chatkit_configuration", {})
        .get("file_upload", {})
        .get("enabled", False)
    )

    # Log request details
    logger.info(
        f"ChatKit session request: "
        f"persona={persona}, "
        f"workflow_id={explicit_workflow_id}, "
        f"file_upload={file_upload_enabled}"
    )

    # Resolve workflow ID
    workflow_id = _resolve_workflow_id(persona, explicit_workflow_id)
    if not workflow_id:
        return _bad_request(
            "Missing or invalid workflow configuration. "
            "Provide either 'persona' or 'workflow_id' in request body, "
            "or configure CHATKIT_DEFAULT_WORKFLOW_ID environment variable.",
            available_personas=list(PERSONA_WORKFLOW_MAP.keys())
        )

    # Resolve user ID and session cookie
    user_id, new_cookie = _resolve_user_id(request)

    # Configure API base
    api_base = os.getenv("CHATKIT_API_BASE", DEFAULT_CHATKIT_BASE)

    # Create ChatKit session
    response_json, error = _create_chatkit_session(
        api_key=api_key,
        workflow_id=workflow_id,
        user_id=user_id,
        api_base=api_base,
        file_upload_enabled=file_upload_enabled
    )

    if error:
        return _server_error(
            f"Failed to create ChatKit session: {error}",
            exc=Exception(error)
        )

    if not response_json:
        return _server_error("ChatKit API returned empty response")

    # Extract response fields
    client_secret = response_json.get("client_secret")
    expires_after = response_json.get("expires_after")

    if not client_secret:
        logger.error(f"ChatKit response missing client_secret: {response_json}")
        return _server_error("Invalid response from ChatKit API: missing client_secret")

    # Build response
    response_payload = {
        "ok": True,
        "client_secret": client_secret,
        "expires_after": expires_after,
        "workflow_id": workflow_id,
        "persona": persona or "default",
        "user_id": user_id,
    }

    # Create response with session cookie if needed
    response = make_response(jsonify(response_payload), 200)

    if new_cookie:
        response.headers["Set-Cookie"] = new_cookie
        logger.debug(f"Set new session cookie for user={user_id}")

    # Add security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"

    return response


# ============================================================================
# Method Not Allowed Handlers
# ============================================================================

@bp.route("/create-session", methods=["GET", "PUT", "DELETE", "PATCH"])
def create_session_method_not_allowed():
    """Handle unsupported HTTP methods for create-session endpoint."""
    return jsonify({
        "ok": False,
        "error": "Method not allowed. Use POST to create a session."
    }), 405


# ============================================================================
# Error Handlers (Blueprint-specific)
# ============================================================================

@bp.errorhandler(400)
def handle_bad_request(e):
    """Handle 400 Bad Request errors."""
    logger.warning(f"Bad request: {e}")
    return jsonify({"ok": False, "error": "Bad request"}), 400


@bp.errorhandler(401)
def handle_unauthorized(e):
    """Handle 401 Unauthorized errors."""
    logger.warning(f"Unauthorized: {e}")
    return jsonify({"ok": False, "error": "Authentication required"}), 401


@bp.errorhandler(500)
def handle_internal_error(e):
    """Handle 500 Internal Server Error."""
    logger.error(f"Internal error: {e}", exc_info=True)
    return jsonify({"ok": False, "error": "Internal server error"}), 500
