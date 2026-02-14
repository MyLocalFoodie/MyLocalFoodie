from flask import Flask
import importlib


def build_test_app(monkeypatch):
    from app.api.v1.features.auth.bp import auth_bp

    app = Flask(__name__, template_folder="templates")
    app.secret_key = "test-secret"
    app.register_blueprint(auth_bp)

    # Avoid dependency on full app wiring in auth bp helper fallback
    app.config["EXTERNAL_BASE_URL"] = "http://localhost"

    auth_bp_module = importlib.import_module("app.api.v1.features.auth.bp")

    monkeypatch.setattr(auth_bp_module, "render_template", lambda *args, **kwargs: "ok")

    return app


def test_login_json_missing_credentials_returns_400(monkeypatch):
    app = build_test_app(monkeypatch)

    with app.test_client() as client:
        response = client.post("/auth/login", json={})

    assert response.status_code == 400
    payload = response.get_json()
    assert payload["success"] is False
    assert "required" in payload["message"].lower()


def test_login_json_rate_limited_returns_429(monkeypatch):
    from app.utils.auth.auth_utils import AuthUtils

    app = build_test_app(monkeypatch)

    monkeypatch.setattr(AuthUtils, "validate_login_attempt", staticmethod(lambda uid: (False, "Too many login attempts.")))

    with app.test_client() as client:
        response = client.post("/auth/login", json={"user_id": "user", "password": "pw"})

    assert response.status_code == 429
    payload = response.get_json()
    assert payload["success"] is False


def test_login_json_invalid_credentials_returns_401(monkeypatch):
    from app.utils.auth.auth_utils import AuthUtils

    app = build_test_app(monkeypatch)

    monkeypatch.setattr(AuthUtils, "validate_login_attempt", staticmethod(lambda uid: (True, None)))
    monkeypatch.setattr(AuthUtils, "authenticate_user", staticmethod(lambda user_id, password: None))

    with app.test_client() as client:
        response = client.post("/auth/login", json={"user_id": "user", "password": "bad"})

    assert response.status_code == 401
    payload = response.get_json()
    assert payload["success"] is False
    assert "invalid credentials" in payload["message"].lower()


def test_login_json_success_uses_initialize_session(monkeypatch):
    from app.utils.auth.auth_utils import AuthUtils

    app = build_test_app(monkeypatch)

    user_doc = {"payroll_id": "DK-123456", "work_email": "test@example.com", "role_name": "staff"}

    monkeypatch.setattr(AuthUtils, "validate_login_attempt", staticmethod(lambda uid: (True, None)))
    monkeypatch.setattr(AuthUtils, "authenticate_user", staticmethod(lambda user_id, password: user_doc))

    called = {"initialize": False, "clear_attempts": False}

    def fake_initialize_session(user_data, google_credentials=None):
        called["initialize"] = True

    def fake_clear_login_attempts(user_id):
        called["clear_attempts"] = True

    monkeypatch.setattr(AuthUtils, "initialize_session", staticmethod(fake_initialize_session))
    monkeypatch.setattr(AuthUtils, "clear_login_attempts", staticmethod(fake_clear_login_attempts))
    monkeypatch.setattr(AuthUtils, "create_session_token", staticmethod(lambda user_data: "jwt-token"))

    with app.test_client() as client:
        response = client.post("/auth/login", json={"user_id": "DK-123456", "password": "goodpw"})

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["success"] is True
    assert payload["token"] == "jwt-token"
    assert called["initialize"] is True
    assert called["clear_attempts"] is True
