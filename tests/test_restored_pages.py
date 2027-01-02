"""Resource and staff directory pages: they render, and staff data stays scoped."""
from datetime import datetime

import mongomock
import pytest

from app import create_app


@pytest.fixture(scope="module")
def app():
    return create_app("testing")


@pytest.fixture
def client(app, monkeypatch):
    users = mongomock.MongoClient().db.business_users
    users.insert_many([
        _user("DK-000001", "Exec", "BOH-EXE-202"),
        _user("DK-000002", "Senior", "BOH-SRM-202"),
        _user("DK-000003", "Cook", "BOH-EMP-201"),
        _user("DB-000004", "Barback", "FOH-EMP-301", work_area_id="WAI-0001-0002"),
        _user("DK-000005", "Rival", "BOH-EXE-207", company_id="CNY-0002"),
    ])
    for service in ("staff_directory.directory_services", "profiles.profiles_services"):
        monkeypatch.setattr(f"app.services.{service}._get_db", lambda: users.database)
    return app.test_client()


def _user(payroll_id, last_name, role_id, company_id="CNY-0001", work_area_id="WAI-0001-0001"):
    return {
        "payroll_id": payroll_id, "first_name": "Test", "last_name": last_name,
        "role_id": role_id, "role_name": "Role", "company_id": company_id,
        "venue_id": "VEN-0001-01", "work_area_id": work_area_id, "work_email": f"{payroll_id}@example.com",
        "password": "SECRET-HASH", "tax_file_number": "SECRET-TFN",
        "date_of_birth": datetime(1990, 1, 2), "status": "active",
        "employment_details": {"pay_type": "hourly", "pay_rate": {"hourly_rate": 41.5}},
        "leave_entitlements": {"annual_leave": 12.5},
    }


def _login(client, payroll_id):
    with client.session_transaction() as session:
        session["user"] = {"payroll_id": payroll_id}


def test_every_resource_route_renders(app):
    client = app.test_client()
    paths = [
        rule.rule for rule in app.url_map.iter_rules()
        if rule.endpoint.startswith("resources.") and not rule.arguments
    ]
    assert len(paths) > 50
    failed = {p: r.status_code for p in paths if (r := client.get(p)).status_code != 200}
    assert not failed


@pytest.mark.parametrize("path, text", [
    ("/resources/compliance/", "Responsible Service of Alcohol"),
    ("/resources/government", "Licensing Requirements"),
    ("/resources/kitchen/butchery/", "Beef Catalogue"),
    ("/resources/kitchen/butchery/beef", "catalogue-grid"),
    ("/resources/restaurant/wines_dashboard.html", "Sparkling Wines"),
    ("/resources/kitchen/", "/resources/kitchen/cooking_methods"),
    ("/resources/kitchen/cooking_methods", "80 to 120°C"),
    ("/resources/employment/fair_work", "Casual Employment Information Statement"),
    ("/resources/compliance/rsa", "Nobody has written this page yet."),
])
def test_resource_page_content(app, path, text):
    assert text in app.test_client().get(path).get_data(as_text=True)


@pytest.mark.parametrize("path", ["/people", "/employee/DK-000003"])
def test_staff_pages_require_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert "login" in response.headers["Location"]


@pytest.mark.parametrize("viewer, visible, hidden", [
    ("DK-000001", ["Senior", "Cook", "Barback", "$41.50/hr"], ["Rival"]),
    ("DK-000002", ["Exec", "Cook", "Barback"], ["Rival", "$41.50"]),
    ("DK-000003", ["Exec", "Senior"], ["Barback", "Rival", "$41.50", "/employee/"]),
])
def test_directory_is_scoped_to_viewer(client, viewer, visible, hidden):
    _login(client, viewer)
    html = client.get("/people").get_data(as_text=True)
    assert all(text in html for text in visible)
    assert not any(text in html for text in hidden + ["SECRET"])


@pytest.mark.parametrize("viewer, target, status", [
    ("DK-000001", "DK-000003", 200),
    ("DK-000002", "DK-000003", 200),
    ("DK-000003", "DK-000001", 403),
    ("DK-000001", "DK-000005", 404),
    ("DK-999999", "DK-000003", 403),
])
def test_profile_access(client, viewer, target, status):
    _login(client, viewer)
    assert client.get(f"/employee/{target}").status_code == status


def test_profile_shows_pay_to_executives_only(client):
    _login(client, "DK-000001")
    html = client.get("/employee/DK-000003").get_data(as_text=True)
    assert "$41.50" in html and "02/01/1990" in html and "Annual leave" in html
    assert "SECRET" not in html
    _login(client, "DK-000002")
    assert "$41.50" not in client.get("/employee/DK-000003").get_data(as_text=True)
