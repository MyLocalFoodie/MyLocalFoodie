# -*- coding: utf-8 -*-
"""
Authentication and Core System Routes Blueprint (final, consolidated)
====================================================================

Routes:
- GET  /auth/                 -> index (login page)
- GET/POST /auth/login        -> local login form submission
- GET  /auth/dashboard        -> landing page post-auth
- GET  /auth/logout           -> end session
- GET  /auth/login/authorized -> Google OAuth server-side callback (optional)
- POST /auth/login/google     -> Client-side Google Sign-In (ID token exchange)
- POST /auth/token/refresh    -> Refresh JWT session token
- GET  /auth/google-config    -> Client init config (client_id, scopes)  <-- **added**

Notes
-----
- This blueprint is the single source of truth for client-side Google Sign-In
  endpoints (`/auth/google-config` + `/auth/login/google`), aligning with
  `static/js/auth/google_auth.js`.
- You may still keep a separate `g_auth` blueprint for server-side OAuth flows
  and Google API proxy endpoints; just avoid duplicating these two routes.
"""

from __future__ import annotations

import json
import traceback
import logging
from datetime import datetime
from flask import (
    Blueprint,
    request,
    jsonify,
    render_template,
    redirect,
    url_for,
    session,
    g,
    flash,
    current_app as app,
)

# -------------------------------------------------------------------
# Utilities and dependencies (robust imports for package layouts)
# -------------------------------------------------------------------
try:
    from app.utils.auth.auth_utils import (  # preferred explicit
        AuthUtils, AuthError, find_active_user_by_work_email,
    )
except Exception:  # pragma: no cover - fallback if package __init__ re-exports
    from app.utils.auth import AuthUtils, AuthError, find_active_user_by_work_email

try:
    from app.utils.security_utils import is_safe_url, safe_redirect
except Exception:
    # Minimal fallbacks to avoid import failures
    from urllib.parse import urlparse, urljoin

    def is_safe_url(target: str) -> bool:
        host_url = app.config.get("EXTERNAL_BASE_URL") or request.host_url
        ref_url = urlparse(host_url)
        test_url = urlparse(urljoin(host_url, target))
        return (test_url.scheme in ("http", "https")) and (ref_url.netloc == test_url.netloc)

    def safe_redirect(target: str):
         return redirect(target if is_safe_url(target) else url_for("auth_bp.index"))

try:
    from app.utils.sanitize_utils import sanitize_for_json
except Exception:
    def sanitize_for_json(obj):
        """Convert MongoDB documents with ObjectId to JSON-serializable dicts"""
        try:
            return json.loads(json.dumps(obj, default=str))
        except Exception:
            return obj


# Optional Google token validation (when server verifies ID tokens)
try:
    from app.utils.google_utils import validate_google_token
    HAS_GOOGLE_OAUTH = True
except ImportError:
    # Try relative import if absolute fails
    try:
        from ....utils.google_utils import validate_google_token
        HAS_GOOGLE_OAUTH = True
    except Exception:
        HAS_GOOGLE_OAUTH = False
except Exception:
    HAS_GOOGLE_OAUTH = False

# Google config surface (used by /auth/google-config)
try:
    from app.config.auth.google_oauth_config import GoogleOAuthConfig
except Exception:
    from app.config.google_oauth_config import GoogleOAuthConfig  # fallback if project used legacy path

from app.config.base_config import Config

logger = logging.getLogger(__name__)

NO_STAFF_MATCH_MESSAGE = (
    "This Google account isn't linked to a staff member. "
    "Sign in with your work email or ask your manager."
)

# -------------------------------------------------------------------
# Blueprint Definition
# -------------------------------------------------------------------
auth_bp = Blueprint(
    "auth_bp",
    __name__,
    url_prefix="/auth",
    template_folder="templates",
    static_folder="static",
)

# -------------------------------------------------------------------
# ROUTES
# -------------------------------------------------------------------

@auth_bp.route("/", methods=["GET"])
def index():
    """Root index route for the authentication module (login page)"""
    return render_template("index.html")


@auth_bp.route("/google-config", methods=["GET"])
def google_config():
    """
    Configuration endpoint consumed by static/js/auth/google_auth.js.

    Returns:
        {
          "client_id": "...",
          "scopes": [...]
        }
    """
    # Return only auth scopes for sign-in (not API scopes like calendar/gmail)
    auth_scopes = getattr(GoogleOAuthConfig, "GOOGLE_AUTH_SCOPES", GoogleOAuthConfig.GOOGLE_SCOPES)
    authorized_origins = getattr(GoogleOAuthConfig, "GOOGLE_AUTHORIZED_ORIGINS", [])
    return jsonify({
        "client_id": GoogleOAuthConfig.GOOGLE_CLIENT_ID,
        "scopes": auth_scopes,
        "authorized_origins": authorized_origins,
    })


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handle login page and form submission (username/password)"""
    if request.method == "POST":
        payload = request.get_json(silent=True) if request.is_json else None
        user_id = (payload or {}).get("user_id", request.form.get("user_id"))
        password = (payload or {}).get("password", request.form.get("password"))
        next_page = (payload or {}).get("next", request.form.get("next"))
        wants_json = request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest"

        if not (isinstance(user_id, str) and user_id.strip() and isinstance(password, str) and password):
            msg = {"success": False, "message": "User ID and password are required."}
            if wants_json:
                return jsonify(msg), 400
            flash(msg["message"])
            return redirect(url_for("auth_bp.index"))

        user_id = user_id.strip()
        try:
            allowed, blocked_message = AuthUtils.validate_login_attempt(user_id)
            if not allowed:
                msg = {"success": False, "message": blocked_message or "Too many login attempts."}
                if wants_json:
                    return jsonify(msg), 429
                flash(msg["message"])
                return redirect(url_for("auth_bp.index"))

            user_info = AuthUtils.authenticate_user(user_id, password)
            if user_info:
                sanitized_user = sanitize_for_json(user_info)
                AuthUtils.initialize_session(sanitized_user)
                AuthUtils.clear_login_attempts(user_id)

                token = AuthUtils.create_session_token(sanitized_user)

                # Ajax / fetch case
                if wants_json:
                    return jsonify({
                        "success": True,
                        "token": token,
                        "redirect_url": url_for("auth_bp.dashboard"),
                    })

                if not next_page or next_page == url_for("auth_bp.login") or "login.html" in (next_page or ""):
                    next_page = url_for("auth_bp.dashboard")

                return safe_redirect(next_page)

            # Invalid credentials
            msg = {"success": False, "message": "Invalid credentials. Check your payroll ID or email and password. Five failed attempts in five minutes lock sign-in for 15 minutes."}
            if wants_json:
                return jsonify(msg), 401
            flash(msg["message"])
            return redirect(url_for("auth_bp.index"))

        except AuthError as e:
            logger.error(f"Login auth error: {e.message}")
            msg = {"success": False, "message": "Login failed. Please try again later."}
            if wants_json:
                return jsonify(msg), 500
            flash(msg["message"])
            return redirect(url_for("auth_bp.index"))

        except Exception as e:
            logger.error(f"Login error: {str(e)}")
            msg = {"success": False, "message": "Login failed. Please try again later."}
            if wants_json:
                return jsonify(msg), 500
            flash(msg["message"])
            return redirect(url_for("auth_bp.index"))

    # GET request – show login page unless you want to auto-redirect to OAuth
    return render_template("index.html")


@auth_bp.before_app_request
def expire_changed_sessions():
    from app.utils.auth.auth_utils import current_credentials
    user = session.get("user")
    if user and request.endpoint != "static" and not current_credentials(user):
        session.clear()
        g.pop("user", None)


@auth_bp.route("/recover", methods=["GET", "POST"])
def recover():
    return password_page(recovering=True)


def password_page(recovering=False):
    from app.services.auth.account_security import rotate_password
    identity = None if recovering else session.get("user")
    if not recovering and not (identity and identity.get("payroll_id")):
        return redirect(url_for("auth_bp.login"))
    code = error = None
    status = 200
    if request.method == "POST":
        try:
            code = rotate_password(identity, request.form.get("proof", ""),
                                   request.form.get("password", ""),
                                   request.form.get("confirm", ""))
        except (ValueError, PermissionError) as exc:
            error = str(exc)
            status = 429 if isinstance(exc, PermissionError) else 400
        else:
            session.clear()
    return render_template("settings/account_settings.html", recovering=recovering,
                           code=code, error=error), status, {"Cache-Control": "no-store"}

@auth_bp.route("/dashboard", methods=["GET"])
def dashboard():
    """Dashboard page after successful login"""
    if not (session.get("user") or getattr(g, "user", None)):
        return redirect(url_for("auth_bp.login"))

    user_data = session.get("user", {}) if "user" in session else getattr(g, "user", {})
    logger.debug(f"Dashboard user data: {json.dumps(user_data, default=str)}")

    venue_name = "Venue"
    display_name = "Colleague"
    now = datetime.now()
    current_time = now.strftime("%I:%M %p")

    # Calculate time-based greeting
    hour = now.hour
    minute = now.minute
    minutes_since_midnight = hour * 60 + minute

    if 240 <= minutes_since_midnight < 690:  # 4:00 AM - 11:30 AM
        time_based_greeting = "Good Morning"
    elif 690 <= minutes_since_midnight < 1020:  # 11:30 AM - 5:00 PM
        time_based_greeting = "Good Afternoon"
    else:  # 5:00 PM onwards or before 4:00 AM
        time_based_greeting = "Good Evening"

    try:
        venue_id = user_data.get("venue_id") or user_data.get("linked", {}).get("venue_id")
        if venue_id:
            venue = app.mongo.db[Config.COLLECTION_BUSINESS_VENUES].find_one({"venue_id": venue_id})
            if venue:
                venue_name = venue.get("venue_name", venue.get("name", "Venue"))
                logger.debug(f"Found venue: {venue_name}")

        payroll_id = user_data.get("payroll_id") or user_data.get("pay_details", {}).get("payroll_id")
        if payroll_id:
            if user_data.get("preferred_name") or user_data.get("first_name"):
                display_name = user_data.get("preferred_name") or user_data["first_name"]
            elif user_data.get("name_preferred"):
                display_name = user_data["name_preferred"]
            elif user_data.get("name_first"):
                display_name = user_data["name_first"]
            else:
                user = app.mongo.db[Config.COLLECTION_BUSINESS_USERS].find_one(
                    {"pay_details.payroll_id": payroll_id}
                )
                if user:
                    display_name = (
                        user.get("name_preferred")
                        or user.get("personal_details", {}).get("preferred_name")
                        or user.get("personal_details", {}).get("first_name")
                        or user.get("name_first")
                        or "Colleague"
                    )
    except Exception as e:
        logger.error(f"Dashboard data error: {str(e)}")
        logger.debug(traceback.format_exc())

    return render_template(
        "home.html",
        employee_venue_id=venue_name,
        display_name=display_name,
        current_time=current_time,
        time_based_greeting=time_based_greeting,
    )


@auth_bp.route("/logout", methods=["GET"])
def logout():
    """Terminate session and redirect safely"""
    try:
        if "user" in session:
            AuthUtils.end_session()
        next_page = request.args.get("next")
        if not next_page or next_page == url_for("auth_bp.login") or "login.html" in (next_page or ""):
            next_page = url_for("auth_bp.index")
        return safe_redirect(next_page)
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        return safe_redirect(url_for("auth_bp.index"))


@auth_bp.route("/login/authorized", methods=["GET"])
def authorized():
    """
    Server-side OAuth callback (optional).
    Keep only if you also support the redirect-based flow via a provider client.
    """
    if hasattr(app, "google"):
        try:
            token = app.google.authorize_access_token()
            resp = app.google.get("userinfo")
            user_info = resp.json()

            staff = (
                find_active_user_by_work_email(user_info.get("email"))
                if user_info.get("email_verified") is True else None
            )
            if not staff:
                logger.warning("Google login refused: no single active staff record matches the email")
                flash(NO_STAFF_MATCH_MESSAGE)
                return safe_redirect(url_for("auth_bp.login"))

            sanitized_user = sanitize_for_json(staff)
            sanitized_token = sanitize_for_json(token)

            try:
                AuthUtils.initialize_session(sanitized_user, sanitized_token)
            except AuthError as e:
                logger.error(f"Session init error: {e.message}")
                return safe_redirect(url_for("auth_bp.login"))

            next_page = request.args.get("next") or session.get("next")
            if not next_page or next_page == url_for("auth_bp.login") or "login.html" in (next_page or ""):
                next_page = url_for("auth_bp.dashboard")

            session.pop("next", None)
            return safe_redirect(next_page)
        except Exception as e:
            logger.error(f"OAuth error: {str(e)}")
            return safe_redirect(url_for("auth_bp.login"))

    return jsonify({"error": "OAuth not configured"}), 500


@auth_bp.route("/login/google", methods=["POST"])
def login_google():
    """
    Client-side Google Sign-In: exchange ID token for an app session.
    Expects JSON: { "id_token": "...", "next": "/some/path" }
    """
    data = request.get_json(silent=True) or {}
    token = data.get("id_token")
    redirect_url = data.get("next")

    if not token:
        return jsonify({"success": False, "message": "Missing Google ID token."}), 400

    try:
        if not HAS_GOOGLE_OAUTH:
            return jsonify({"success": False, "message": "Google OAuth not available."}), 503

        # Validate token and extract profile
        user_info = validate_google_token(token)
        if not user_info:
            return jsonify({"success": False, "message": "Invalid Google token."}), 401

        # The Google profile only proves the email. Role, venue and payroll_id
        # come from the matching staff record.
        staff = find_active_user_by_work_email(user_info.get("email"))
        if not staff:
            logger.warning("Google login refused: no single active staff record matches the email")
            return jsonify({"success": False, "message": NO_STAFF_MATCH_MESSAGE}), 403

        sanitized_user = sanitize_for_json(staff)
        sanitized_token = {"token": token}

        AuthUtils.initialize_session(sanitized_user, sanitized_token)
        api_token = AuthUtils.create_session_token(sanitized_user)

        # normalize redirect
        if not redirect_url or redirect_url == url_for("auth_bp.login") or "login.html" in redirect_url:
            redirect_url = url_for("auth_bp.dashboard")
        if not is_safe_url(redirect_url):
            redirect_url = url_for("auth_bp.dashboard")

        return jsonify({
            "success": True,
            "token": api_token,
            "redirect_url": redirect_url,
        })

    except AuthError as e:
        logger.error(f"Google login error: {e.message}")
        return jsonify({"success": False, "message": e.message}), 401
    except Exception as e:
        logger.error(f"Google login error: {str(e)}")
        return jsonify({"success": False, "message": "Login failed."}), 500


@auth_bp.route("/token/refresh", methods=["POST"])
def refresh_token():
    """Refresh authentication token"""
    if not hasattr(g, "user") and "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401

    try:
        user_data = sanitize_for_json(g.user if hasattr(g, "user") else session["user"])
        new_token = AuthUtils.create_session_token(user_data)
        return jsonify({"token": new_token})
    except AuthError as e:
        return jsonify({"error": e.message}), 401
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        return jsonify({"error": "Failed to refresh token"}), 500


# -------------------------------------------------------------------
# Blueprint metadata for auto-registration
# -------------------------------------------------------------------
__bpname__ = "auth_bp"
__bpprefix__ = "/auth"
__bptag__ = "auth"
__bpdescription__ = "Authentication and login routes for user sessions"


def get_blueprint():
    """Expose blueprint object for auto-registration"""
    return auth_bp
