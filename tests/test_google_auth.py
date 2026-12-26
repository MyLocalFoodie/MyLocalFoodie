import pytest
from flask import Flask
import importlib
from types import SimpleNamespace

import jwt
import mongomock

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

STAFF = {
    "payroll_id": "DK-123456", "work_email": "DK-123456@mylocalfoodie.com", "first_name": "Sam",
    "role_name": "Head Chef", "company_id": "COMP-1", "venue_id": "VEN-1", "venue_name": "Test Venue",
    "work_area_id": "WA-1", "password": "stored-hash",
}


def google_login(monkeypatch, staff, email="dk-123456@mylocalfoodie.com"):
    """Sign in with a token Google has verified for `email`. Returns (response, session user)."""
    auth_bp_module = importlib.import_module("app.api.v1.features.auth.bp")
    app = build_test_app(monkeypatch)
    app.config["MONGO_DB"] = mongomock.MongoClient().db
    if staff:
        app.config["MONGO_DB"]["business_users"].insert_many([dict(s) for s in staff])

    # What validate_google_token returns, including its placeholder role
    profile = {"email": email, "work_email": email, "email_verified": True, "role_name": "employee"}
    monkeypatch.setattr(auth_bp_module, "validate_google_token", lambda token: profile, raising=False)
    monkeypatch.setattr(auth_bp_module, "HAS_GOOGLE_OAUTH", True)

    with app.test_client() as client:
        response = client.post("/auth/login/google", json={"id_token": "valid-token"})
        with client.session_transaction() as sess:
            return response, sess.get("user")


def test_login_google_loads_the_staff_record(monkeypatch):
    # The emails differ only in case
    response, user = google_login(monkeypatch, [STAFF, {**STAFF, "payroll_id": "DK-1", "work_email": "b@x.com"}])

    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert "/auth/dashboard" in data["redirect_url"]
    assert user["payroll_id"] == "DK-123456"
    assert (user["role"], user["venue_id"], user["work_area_id"]) == ("Head Chef", "VEN-1", "WA-1")
    assert "password" not in user

    claims = jwt.decode(data["token"], options={"verify_signature": False})
    assert (claims["payroll_id"], claims["role"], claims["venue_id"]) == ("DK-123456", "Head Chef", "VEN-1")


def test_login_google_matches_older_nested_records(monkeypatch):
    nested = {"pay_details": {"payroll_id": "DK-123456", "email_work": "dk-123456@mylocalfoodie.com"},
              "linked": {"venue_id": "VEN-1"}, "role": "Head Chef"}
    response, user = google_login(monkeypatch, [nested])
    assert response.status_code == 200
    assert (user["payroll_id"], user["role"], user["venue_id"]) == ("DK-123456", "Head Chef", "VEN-1")


@pytest.mark.parametrize("staff, email", [
    ([], "someone@gmail.com"),
    ([STAFF], "someone@gmail.com"),
    ([STAFF], "DK-123456@mylocalfoodieXcom"),
    ([STAFF], "123456@mylocalfoodie.com"),
    ([STAFF], ".*"),
    ([STAFF], None),
    ([{**STAFF, "status": "inactive"}], STAFF["work_email"]),
    ([STAFF, {**STAFF, "payroll_id": "DK-999999"}], STAFF["work_email"]),
], ids=["no-staff", "unknown", "dot-is-literal", "partial", "pattern", "no-email", "inactive", "shared-email"])
def test_login_google_refuses_without_one_active_match(monkeypatch, staff, email):
    response, user = google_login(monkeypatch, staff, email)
    assert response.status_code == 403
    data = response.get_json()
    assert data["success"] is False
    assert "staff member" in data["message"]
    assert "token" not in data
    assert user is None


def test_login_google_database_error_is_not_reported_as_no_match(monkeypatch):
    auth_bp_module = importlib.import_module("app.api.v1.features.auth.bp")

    def fail(email):
        raise RuntimeError("database down")

    monkeypatch.setattr(auth_bp_module, "find_active_user_by_work_email", fail)
    response, user = google_login(monkeypatch, [STAFF])
    assert response.status_code == 500
    assert user is None


@pytest.mark.parametrize("email, verified, signed_in", [
    (STAFF["work_email"], True, True), (STAFF["work_email"], False, False), ("someone@gmail.com", True, False),
])
def test_google_redirect_login_also_needs_a_match(monkeypatch, email, verified, signed_in):
    app = build_test_app(monkeypatch)
    app.config["MONGO_DB"] = mongomock.MongoClient().db
    app.config["MONGO_DB"]["business_users"].insert_one(dict(STAFF))
    profile = {"email": email, "email_verified": verified}
    app.google = SimpleNamespace(authorize_access_token=lambda: {},
                                 get=lambda path: SimpleNamespace(json=lambda: profile))
    with app.test_client() as client:
        assert client.get("/auth/login/authorized").status_code == 302
        with client.session_transaction() as sess:
            assert (sess.get("user", {}).get("payroll_id") == "DK-123456") is signed_in
            assert ("user" in sess) is signed_in
