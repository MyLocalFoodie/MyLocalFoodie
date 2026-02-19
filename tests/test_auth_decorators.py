# -*- coding: utf-8 -*-
"""
Tests for authentication decorators (require_auth, optional_auth, etc.)

All tests are deterministic with no external dependencies.
"""
import pytest
from flask import Flask, g, jsonify


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _build_decorated_app():
    """
    Create a Flask app with test routes using each decorator.
    """
    from app.utils.auth.decorators import (
        require_auth,
        optional_auth,
        require_permission,
        require_role,
        require_any_role,
    )
    from app.utils.auth.auth_utils import AuthUtils

    app = Flask(__name__)
    app.secret_key = "test-secret"
    app.config["TESTING"] = True

    @app.route("/protected")
    @require_auth
    def protected():
        return jsonify({"user": g.user.get("payroll_id", "unknown")})

    @app.route("/optional")
    @optional_auth
    def optional():
        if hasattr(g, "user") and g.user:
            return jsonify({"user": g.user.get("payroll_id", "unknown")})
        return jsonify({"user": "anonymous"})

    @app.route("/perm-admin")
    @require_permission("admin")
    def perm_admin():
        return jsonify({"access": "granted"})

    @app.route("/role-manager")
    @require_role("manager")
    def role_manager():
        return jsonify({"access": "granted"})

    @app.route("/any-role")
    @require_any_role("manager", "admin", "supervisor")
    def any_role():
        return jsonify({"access": "granted"})

    return app


# ---------------------------------------------------------------------------
# require_auth
# ---------------------------------------------------------------------------

class TestRequireAuth:
    """Tests for @require_auth decorator."""

    def test_unauthenticated_returns_401(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            resp = client.get("/protected")
        assert resp.status_code == 401

    def test_session_auth_succeeds(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-111111", "role": "employee", "permissions": []}
            resp = client.get("/protected")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["user"] == "DK-111111"

    def test_bearer_token_auth_succeeds(self, monkeypatch):
        from app.utils.auth import auth_utils
        app = _build_decorated_app()

        fake_payload = {"payroll_id": "DK-222222", "role": "employee", "permissions": []}
        monkeypatch.setattr(auth_utils, "verify_token", lambda t: fake_payload)

        # Also patch the module-level import in decorators
        from app.utils.auth import decorators
        monkeypatch.setattr(decorators, "verify_token", lambda t: fake_payload)

        with app.test_client() as client:
            resp = client.get("/protected", headers={"Authorization": "Bearer valid-token"})
        assert resp.status_code == 200

    def test_invalid_bearer_token_returns_401(self, monkeypatch):
        from app.utils.auth import decorators
        monkeypatch.setattr(decorators, "verify_token", lambda t: None)

        app = _build_decorated_app()
        with app.test_client() as client:
            resp = client.get("/protected", headers={"Authorization": "Bearer bad-token"})
        assert resp.status_code == 401

    def test_query_param_token_not_accepted_by_default(self, monkeypatch):
        """Token in URL query params should NOT be accepted by default (security fix F04)."""
        from app.utils.auth import decorators
        monkeypatch.setattr(decorators, "verify_token", lambda t: {"payroll_id": "DK-333333"})

        app = _build_decorated_app()
        with app.test_client() as client:
            resp = client.get("/protected?token=valid-token")
        # Default behavior: query param is rejected
        assert resp.status_code == 401

    def test_query_param_token_accepted_when_toggle_enabled(self, monkeypatch):
        """Token in query param should work when ALLOW_TOKEN_QUERY_PARAM=true (legacy compat)."""
        import warnings
        from app.utils.auth import decorators
        fake_payload = {"payroll_id": "DK-333333", "role": "employee", "permissions": []}
        monkeypatch.setattr(decorators, "verify_token", lambda t: fake_payload)

        app = _build_decorated_app()
        app.config["ALLOW_TOKEN_QUERY_PARAM"] = True
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            with app.test_client() as client:
                resp = client.get("/protected?token=valid-token")
            assert resp.status_code == 200
            # Verify a DeprecationWarning was emitted
            deprecation_warnings = [x for x in w if issubclass(x.category, DeprecationWarning)]
            assert len(deprecation_warnings) >= 1
            assert "query parameter" in str(deprecation_warnings[0].message).lower()

    def test_query_param_token_rejected_when_toggle_disabled(self, monkeypatch):
        """Explicitly setting ALLOW_TOKEN_QUERY_PARAM=False should reject query tokens."""
        from app.utils.auth import decorators
        monkeypatch.setattr(decorators, "verify_token", lambda t: {"payroll_id": "DK-333333"})

        app = _build_decorated_app()
        app.config["ALLOW_TOKEN_QUERY_PARAM"] = False
        with app.test_client() as client:
            resp = client.get("/protected?token=valid-token")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# optional_auth
# ---------------------------------------------------------------------------

class TestOptionalAuth:
    """Tests for @optional_auth decorator."""

    def test_unauthenticated_still_succeeds(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            resp = client.get("/optional")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["user"] == "anonymous"

    def test_authenticated_injects_user(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-444444", "role": "employee", "permissions": []}
            resp = client.get("/optional")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["user"] == "DK-444444"


# ---------------------------------------------------------------------------
# require_permission
# ---------------------------------------------------------------------------

class TestRequirePermission:
    """Tests for @require_permission decorator."""

    def test_missing_permission_returns_403(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-555555", "role": "employee", "permissions": ["read"]}
            resp = client.get("/perm-admin")
        assert resp.status_code == 403

    def test_has_permission_succeeds(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-666666", "role": "admin", "permissions": ["admin"]}
            resp = client.get("/perm-admin")
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# require_role
# ---------------------------------------------------------------------------

class TestRequireRole:
    """Tests for @require_role decorator."""

    def test_wrong_role_returns_403(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-777777", "role": "employee", "permissions": []}
            resp = client.get("/role-manager")
        assert resp.status_code == 403

    def test_correct_role_succeeds(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-888888", "role": "manager", "permissions": []}
            resp = client.get("/role-manager")
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# require_any_role
# ---------------------------------------------------------------------------

class TestRequireAnyRole:
    """Tests for @require_any_role decorator."""

    def test_no_matching_role_returns_403(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-999999", "role": "intern", "permissions": []}
            resp = client.get("/any-role")
        assert resp.status_code == 403

    def test_one_matching_role_succeeds(self):
        app = _build_decorated_app()
        with app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {"payroll_id": "DK-101010", "role": "supervisor", "permissions": []}
            resp = client.get("/any-role")
        assert resp.status_code == 200
