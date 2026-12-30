"""Shared payroll scenarios and isolated API fixtures."""
import pytest
from tests.support.database import connect_mock
from mongoengine import disconnect

from app import create_app

API = "/api/v1/payslips"


def person(payroll_id, level, company="C1", **extra):
    return {
        "payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id.title(),
        "last_name": "Test", "role_id": f"BOH-{level}-201", "role_name": "Cook", "company_id": company,
        "company_name": f"Company {company}", "venue_id": "V1", "venue_name": "Venue V1",
        "password": "SECRET", "bank": "SECRET",
        "employment_details": {"pay_type": "hourly", "pay_rate": {"hourly_rate": 32.5}}, **extra,
    }


STAFF = [
    person("exec", "EXE"), person("senior", "SRM"), person("manager", "MGT"), person("cook", "EMP"),
    person("rival", "EXE", company="C2"), person("gone", "EXE", status="inactive"),
]
SLIP = {
    "employee_id": "L-cook", "period_start": "2026-12-14", "period_end": "2026-12-20", "payment_date": "2026-12-22",
    "business_number": "51 824 753 556", "pay_type": "hourly",
    "earnings": [{"description": "Ordinary hours", "hours": "38", "rate": "32.5"},
                 {"description": "Laundry allowance", "amount": "6.25"}],
    "tax": "210", "deductions": [{"description": "Union fees", "paid_to": "Union", "amount": "10.10"}],
    "pension": "148.20", "pension_fund": "Hostplus",
}


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture
def db(monkeypatch):
    disconnect()
    db = connect_mock("payslips_test")["payslips_test"]
    db.business_users.insert_many([dict(p) for p in STAFF])
    monkeypatch.setattr("app.services.payslips.payslips_services._get_db", lambda: db)
    yield db
    disconnect()


@pytest.fixture
def api(flask_app, db):
    def call(who, method="GET", path="", **kwargs):
        client = flask_app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(f"{API}{path}", method=method, **kwargs)
    return call


def issue(api, who="exec", **changes):
    return api(who, "POST", json={**SLIP, **changes})
