import pytest
from flask import Flask
import importlib
import json

def build_test_app(monkeypatch):
    from app.api.v1.features.auth.bp import auth_bp
    
    app = Flask(__name__, template_folder="templates")
    app.secret_key = "test-secret"
    app.config["WTF_CSRF_ENABLED"] = False  # Disable CSRF for testing
    app.register_blueprint(auth_bp)
    
    # Mock render_template
    auth_bp_module = importlib.import_module("app.api.v1.features.auth.bp")
    monkeypatch.setattr(auth_bp_module, "render_template", lambda *args, **kwargs: "ok")
    
    return app

def test_google_config_returns_correct_data(monkeypatch):
    app = build_test_app(monkeypatch)
    
    with app.test_client() as client:
        response = client.get("/auth/google-config")
        
    assert response.status_code == 200
    data = response.get_json()
    assert "client_id" in data
    assert "scopes" in data
    assert isinstance(data["scopes"], list)

def test_login_google_missing_token_returns_400(monkeypatch):
    app = build_test_app(monkeypatch)
    
    with app.test_client() as client:
        response = client.post("/auth/login/google", json={})
        
    assert response.status_code == 400
    data = response.get_json()
    assert data["success"] is False
    assert "missing" in data["message"].lower()

def test_login_google_invalid_token_returns_401(monkeypatch):
    auth_bp_module = importlib.import_module("app.api.v1.features.auth.bp")
    app = build_test_app(monkeypatch)
    
    # Mock validate_google_token to return None (invalid)
    # Since it's imported into the module, we need to mock it there
    monkeypatch.setattr(auth_bp_module, "validate_google_token", lambda token: None, raising=False)
    monkeypatch.setattr(auth_bp_module, "HAS_GOOGLE_OAUTH", True)
    
    with app.test_client() as client:
        response = client.post("/auth/login/google", json={"id_token": "invalid-token"})
        
    assert response.status_code == 401
    data = response.get_json()
    assert data["success"] is False
    assert "invalid" in data["message"].lower()

def test_login_google_success(monkeypatch):
    auth_bp_module = importlib.import_module("app.api.v1.features.auth.bp")
    from app.utils.auth.auth_utils import AuthUtils
    app = build_test_app(monkeypatch)
    
    user_info = {
        "sub": "google-id-123",
        "email": "test@example.com",
        "name": "Test User",
        "openId": "google-id-123",
        "loginMethod": "google"
    }
    
    # Mock dependencies
    monkeypatch.setattr(auth_bp_module, "validate_google_token", lambda token: user_info, raising=False)
    monkeypatch.setattr(auth_bp_module, "HAS_GOOGLE_OAUTH", True)
    monkeypatch.setattr(AuthUtils, "initialize_session", lambda user, token: None)
    monkeypatch.setattr(AuthUtils, "create_session_token", lambda user: "mock-jwt-token")
    
    with app.test_client() as client:
        response = client.post("/auth/login/google", json={"id_token": "valid-token"})
        
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["token"] == "mock-jwt-token"
    assert "/auth/dashboard" in data["redirect_url"]
