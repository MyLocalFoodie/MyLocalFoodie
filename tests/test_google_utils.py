# -*- coding: utf-8 -*-
"""
Tests for app.utils.google_utils.validate_google_token.

All tests use mocks — no external Google network calls.
"""
import pytest
from unittest.mock import patch, MagicMock
from flask import Flask


def _make_app():
    app = Flask(__name__)
    app.config["GOOGLE_CLIENT_ID"] = "test-client-id.apps.googleusercontent.com"
    app.secret_key = "test-secret"
    return app


class TestValidateGoogleToken:
    """Tests for validate_google_token function."""

    def test_empty_token_returns_none(self):
        app = _make_app()
        with app.app_context():
            from app.utils.google_utils import validate_google_token
            assert validate_google_token("") is None
            assert validate_google_token(None) is None

    def test_no_client_id_returns_none(self):
        app = Flask(__name__)
        app.secret_key = "test-secret"
        # No GOOGLE_CLIENT_ID configured
        with app.app_context():
            from app.utils.google_utils import validate_google_token
            result = validate_google_token("some-token")
            assert result is None

    @patch("app.utils.google_utils.google_id_token")
    @patch("app.utils.google_utils.google_requests")
    def test_valid_token_returns_user_info(self, mock_requests, mock_id_token):
        mock_id_token.verify_oauth2_token.return_value = {
            "iss": "accounts.google.com",
            "sub": "12345",
            "email": "user@example.com",
            "email_verified": True,
            "name": "Test User",
            "given_name": "Test",
            "family_name": "User",
            "picture": "https://example.com/photo.jpg",
            "aud": "test-client-id.apps.googleusercontent.com",
        }

        app = _make_app()
        with app.app_context():
            from app.utils.google_utils import validate_google_token
            result = validate_google_token("valid-token")

        assert result is not None
        assert result["sub"] == "12345"
        assert result["email"] == "user@example.com"
        assert result["work_email"] == "user@example.com"
        assert result["first_name"] == "Test"
        assert result["role_name"] == "employee"

    @patch("app.utils.google_utils.google_id_token")
    @patch("app.utils.google_utils.google_requests")
    def test_invalid_token_returns_none(self, mock_requests, mock_id_token):
        mock_id_token.verify_oauth2_token.side_effect = ValueError("Invalid token")

        app = _make_app()
        with app.app_context():
            from app.utils.google_utils import validate_google_token
            result = validate_google_token("invalid-token")

        assert result is None

    @patch("app.utils.google_utils.google_id_token")
    @patch("app.utils.google_utils.google_requests")
    def test_wrong_issuer_returns_none(self, mock_requests, mock_id_token):
        mock_id_token.verify_oauth2_token.return_value = {
            "iss": "evil.example.com",
            "sub": "12345",
            "email": "user@example.com",
            "email_verified": True,
        }

        app = _make_app()
        with app.app_context():
            from app.utils.google_utils import validate_google_token
            result = validate_google_token("wrong-issuer-token")

        assert result is None

    @patch("app.utils.google_utils.google_id_token")
    @patch("app.utils.google_utils.google_requests")
    def test_unverified_email_returns_none(self, mock_requests, mock_id_token):
        mock_id_token.verify_oauth2_token.return_value = {
            "iss": "accounts.google.com",
            "sub": "12345",
            "email": "user@example.com",
            "email_verified": False,
        }

        app = _make_app()
        with app.app_context():
            from app.utils.google_utils import validate_google_token
            result = validate_google_token("unverified-email-token")

        assert result is None

    @patch("app.utils.google_utils.google_id_token")
    @patch("app.utils.google_utils.google_requests")
    def test_missing_email_returns_none(self, mock_requests, mock_id_token):
        mock_id_token.verify_oauth2_token.return_value = {
            "iss": "accounts.google.com",
            "sub": "12345",
            "email_verified": True,
        }

        app = _make_app()
        with app.app_context():
            from app.utils.google_utils import validate_google_token
            result = validate_google_token("no-email-token")

        assert result is None
