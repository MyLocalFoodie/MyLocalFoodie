# -*- coding: utf-8 -*-
"""
Tests for Google Sign-In authentication flow.

Covers:
- POST /auth/login/google (token exchange)
- GET  /auth/google-config (client configuration)
- GET  /auth/logout (session teardown)
- POST /auth/token/refresh (JWT refresh)

All tests use mocks — no external Google network calls.
"""
import importlib

import pytest
from flask import Flask


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _build_app(monkeypatch):
    """Create a minimal Flask app with the auth blueprint wired up."""
    from app.api.v1.features.auth.bp import auth_bp

    app = Flask(__name__, template_folder="templates")
    app.secret_key = "test-secret"
    app.config["GOOGLE_CLIENT_ID"] = "test-client-id.apps.googleusercontent.com"
    app.config["EXTERNAL_BASE_URL"] = "http://localhost"
    app.register_blueprint(auth_bp)

    auth_bp_module = importlib.import_module("app.api.v1.features.auth.bp")
    monkeypatch.setattr(auth_bp_module, "render_template", lambda *a, **kw: "ok")

    return app, auth_bp_module


# ---------------------------------------------------------------------------
# /auth/google-config
# ---------------------------------------------------------------------------

class TestGoogleConfig:
    """Tests for GET /auth/google-config endpoint."""

    def test_google_config_returns_client_id(self, monkeypatch):
        app, _ = _build_app(monkeypatch)
        with app.test_client() as client:
            resp = client.get("/auth/google-config")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "client_id" in data
        assert "scopes" in data
        assert isinstance(data["scopes"], list)

    def test_google_config_returns_auth_scopes_only(self, monkeypatch):
        app, _ = _build_app(monkeypatch)
        with app.test_client() as client:
            resp = client.get("/auth/google-config")
        data = resp.get_json()
        scopes = data["scopes"]
        # Auth scopes should be minimal (openid, email, profile)
        # Should NOT include calendar/gmail/tasks for sign-in
        for s in scopes:
            assert "calendar" not in s, "Sign-in config should not include calendar scope"
            assert "gmail" not in s, "Sign-in config should not include gmail scope"
            assert "tasks" not in s, "Sign-in config should not include tasks scope"


# ---------------------------------------------------------------------------
# POST /auth/login/google
# ---------------------------------------------------------------------------

class TestLoginGoogle:
    """Tests for POST /auth/login/google endpoint."""

    def test_missing_token_returns_400(self, monkeypatch):
        app, _ = _build_app(monkeypatch)
        with app.test_client() as client:
            resp = client.post("/auth/login/google", json={})
        assert resp.status_code == 400
        data = resp.get_json()
        assert data["success"] is False
        assert "missing" in data["message"].lower() or "token" in data["message"].lower()

    def test_google_oauth_unavailable_returns_503(self, monkeypatch):
        app, bp_mod = _build_app(monkeypatch)
        monkeypatch.setattr(bp_mod, "HAS_GOOGLE_OAUTH", False)
        with app.test_client() as client:
            resp = client.post("/auth/login/google", json={"id_token": "fake"})
        assert resp.status_code == 503
        data = resp.get_json()
        assert data["success"] is False

    def test_invalid_token_returns_401(self, monkeypatch):
        app, bp_mod = _build_app(monkeypatch)
        monkeypatch.setattr(bp_mod, "HAS_GOOGLE_OAUTH", True)
        monkeypatch.setattr(bp_mod, "validate_google_token", lambda t: None)
        with app.test_client() as client:
            resp = client.post("/auth/login/google", json={"id_token": "bad-token"})
        assert resp.status_code == 401
        data = resp.get_json()
        assert data["success"] is False

    def test_valid_token_returns_200_with_jwt(self, monkeypatch):
        from app.utils.auth.auth_utils import AuthUtils

        app, bp_mod = _build_app(monkeypatch)

        fake_user = {
            "sub": "google-user-123",
            "email": "test@example.com",
            "email_verified": True,
            "name": "Test User",
            "work_email": "test@example.com",
            "first_name": "Test",
            "role_name": "employee",
        }

        monkeypatch.setattr(bp_mod, "HAS_GOOGLE_OAUTH", True)
        monkeypatch.setattr(bp_mod, "validate_google_token", lambda t: fake_user)
        monkeypatch.setattr(bp_mod, "find_active_user_by_work_email",
                            lambda email: {"payroll_id": "DK-123456", "work_email": email})

        session_initialized = {"called": False}

        def fake_init_session(user_data, google_credentials=None):
            session_initialized["called"] = True

        monkeypatch.setattr(AuthUtils, "initialize_session", staticmethod(fake_init_session))
        monkeypatch.setattr(AuthUtils, "create_session_token", staticmethod(lambda ud: "test-jwt"))

        with app.test_client() as client:
            resp = client.post("/auth/login/google", json={
                "id_token": "valid-google-token",
                "next": "/auth/dashboard",
            })

        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert data["token"] == "test-jwt"
        assert "redirect_url" in data
        assert session_initialized["called"] is True


# ---------------------------------------------------------------------------
# GET /auth/logout
# ---------------------------------------------------------------------------

class TestLogout:
    """Tests for GET /auth/logout endpoint."""

    def test_logout_redirects(self, monkeypatch):
        app, _ = _build_app(monkeypatch)
        with app.test_client() as client:
            resp = client.get("/auth/logout")
        # Should redirect (302) to the login page
        assert resp.status_code == 302

    def test_logout_clears_session(self, monkeypatch):
        from app.utils.auth.auth_utils import AuthUtils

        app, _ = _build_app(monkeypatch)

        end_session_called = {"called": False}
        original_end = AuthUtils.end_session

        def fake_end_session():
            end_session_called["called"] = True

        monkeypatch.setattr(AuthUtils, "end_session", staticmethod(fake_end_session))

        with app.test_client() as client:
            # Set up a session first
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-123456"}
            resp = client.get("/auth/logout")

        assert resp.status_code == 302
        assert end_session_called["called"] is True


# ---------------------------------------------------------------------------
# POST /auth/token/refresh
# ---------------------------------------------------------------------------

class TestTokenRefresh:
    """Tests for POST /auth/token/refresh endpoint."""

    def test_refresh_without_session_returns_401(self, monkeypatch):
        app, _ = _build_app(monkeypatch)
        with app.test_client() as client:
            resp = client.post("/auth/token/refresh")
        assert resp.status_code == 401

    def test_refresh_with_session_returns_new_token(self, monkeypatch):
        from app.utils.auth.auth_utils import AuthUtils

        app, bp_mod = _build_app(monkeypatch)

        monkeypatch.setattr(AuthUtils, "create_session_token", staticmethod(lambda ud: "refreshed-jwt"))

        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {
                    "payroll_id": "DK-123456",
                    "email_work": "test@example.com",
                    "role": "employee",
                }
            resp = client.post("/auth/token/refresh")

        assert resp.status_code == 200
        data = resp.get_json()
        assert data["token"] == "refreshed-jwt"
