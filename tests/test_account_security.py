import re
import bcrypt
import pytest
from app import create_app
from app.utils.auth.auth_utils import verify_token

OLD, NEW, LAST = "Starting!Test123", "Updated!Test456", "Another!Test789"


@pytest.fixture
def account(mongo_database, monkeypatch):
    app = create_app("testing")
    monkeypatch.setattr(app.mongo, "db", mongo_database)
    mongo_database.business_users.insert_one(
        dict(
            payroll_id="DK-123456",
            company_id="company",
            preferred_name="Sam",
            password=bcrypt.hashpw(OLD.encode(), bcrypt.gensalt(4)).decode(),
        )
    )
    return app.test_client()


def login(client, password):
    return client.post(
        "/auth/login", json={"user_id": "DK123456", "password": password}
    )


def update(client, proof, password, path="/settings/security"):
    return client.post(
        path, data=dict(proof=proof, password=password, confirm=password)
    )


def test_dashboard_change_and_recovery(account):
    assert account.get("/settings/security").status_code == 302
    other_browser = account.application.test_client()
    assert login(other_browser, OLD).status_code == 200
    token = login(account, OLD).json["token"]
    dashboard = account.get("/auth/dashboard")
    assert b"/settings/security" in dashboard.data and b"Sam" in dashboard.data
    assert b"Current password" in account.get("/settings/security").data
    assert update(account, "wrong", NEW).status_code == 400
    assert update(account, OLD, "weak").status_code == 400
    result = update(account, OLD, NEW)
    assert result.status_code == 200 and "no-store" in result.cache_control.to_header()
    code = re.search(rb"<code>([^<]+)</code>", result.data)[1].decode()
    assert account.get("/auth/dashboard").status_code == 302
    assert other_browser.get("/settings/security").status_code == 302
    with account.application.app_context():
        assert verify_token(token) is None
    assert login(account, OLD).status_code == 401
    assert login(account, NEW).status_code == 200
    assert update(account, "wrong", LAST, "/auth/recover").status_code == 400
    assert update(account, code, LAST, "/auth/recover").status_code == 200
    assert update(account, code, OLD, "/auth/recover").status_code == 400
    assert login(account, LAST).status_code == 200


def test_other_company_cannot_change_password(account):
    login(account, OLD)
    with account.session_transaction() as s:
        s["user"] = dict(s["user"], business_id="another")
    assert update(account, OLD, NEW).status_code in (302, 400, 403)
    assert login(account, OLD).status_code == 200


def test_confirmation_and_lockout(account):
    login(account, OLD)
    assert (
        account.post(
            "/settings/security", data={"proof": OLD, "password": NEW, "confirm": OLD}
        ).status_code
        == 400
    )
    for _ in range(4):
        assert update(account, "wrong", NEW).status_code == 400
    assert update(account, OLD, NEW).status_code == 429
    assert login(account, OLD).status_code == 429


def test_require_csrf(account):
    login(account, OLD)
    account.application.config["WTF_CSRF_ENABLED"] = True
    for url in ("/settings/security", "/auth/recover"):
        assert b"CSRF" in update(account, OLD, NEW, url).data


def test_nested_staff_and_revoked_code(account, mongo_database):
    users = mongo_database.business_users
    users.update_one(
        {},
        {
            "$rename": {
                "password": "pay_details.password",
                "payroll_id": "pay_details.payroll_id",
            }
        },
    )
    assert login(account, OLD).status_code == 200
    response = update(account, OLD, NEW)
    code = re.search(rb"<code>([^<]+)</code>", response.data)[1].decode()
    assert code not in str(users.find_one())
    assert login(account, NEW).status_code == 200
    assert update(account, NEW, LAST).status_code == 200
    assert update(account, code, OLD, "/auth/recover").status_code == 400
    assert login(account, LAST).status_code == 200
