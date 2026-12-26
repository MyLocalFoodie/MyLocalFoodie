"""Onboarding: register a company, add a venue and add staff, end to end."""
import re

import mongomock
import pytest
from mongoengine import connect, disconnect

from app import create_app
from app.models.business_entities.companies_models import BusinessEntity
from app.models.business_entities.employees_models import Employee
from app.models.business_entities.venues_models import Venue
from app.models.users.business_users_models import BusinessUser
from app.utils.auth.auth_utils import AuthUtils

API = "/api/v1/onboarding"
PASSWORD = "$Str0ng!Passw0rd"  # the leading "$" must survive input cleaning
ADDRESS = {"address": "1 Main Street", "suburb": "Melbourne", "state": "VIC", "post_code": "3000"}


@pytest.fixture
def app():
    app = create_app("testing")
    app.config["WTF_CSRF_ENABLED"] = False
    disconnect()
    client = connect(
        "onboarding_test", host="mongodb://localhost",
        mongo_client_class=mongomock.MongoClient, uuidRepresentation="standard",
    )
    app.mongo = type("Mongo", (), {"db": client["onboarding_test"]})
    yield app
    disconnect()


@pytest.fixture
def client(app):
    return app.test_client()


def company_payload(**changes):
    payload = {
        "company_name": "Test Co", "director_name": "Dee Rector", "acn": "004 085 616",
        "head_office": dict(ADDRESS),
        "admin_user": {
            "first_name": "Ann", "last_name": "Lee", "email": "Ann@Example.com",
            "phone": "0412 345 678", "password": PASSWORD,
        },
    }
    payload.update(changes)
    return payload


def employee_payload(company, venue, **changes):
    payload = {
        "company_id": company["company_id"], "venue_id": venue["venue_id"],
        "work_area_id": venue["work_area_ids"][0], "role_id": "BOH-EMP-201",
        "personal": {
            "first_name": "Sam", "last_name": "Cook", "date_of_birth": "1995-04-03",
            "personal_contact": "0498 765 432", **ADDRESS,
        },
        "employment": {
            "hired_date": "2026-01-05", "employment_type": "casual",
            "pay_type": "hourly", "hourly_rate": 31.5,
        },
        "next_of_kin": {"name": "Kim Cook", "relationship": "Partner", "contact": "0398765432"},
        "temporary_password": PASSWORD,
    }
    payload.update(changes)
    return payload


@pytest.fixture
def company(client):
    response = client.post(f"{API}/company", json=company_payload())
    assert response.status_code == 200, response.json
    return response.json


def auth(company):
    return {"Authorization": f"Bearer {company['jwt_token']}"}


@pytest.fixture
def venue(client, company):
    response = client.post(f"{API}/venue", headers=auth(company), json={
        "company_id": company["company_id"], "venue_name": "The Corner", "location": ADDRESS,
        "work_areas": [{"name": "Kitchen"}, {"name": "Restaurant"}],
        "venue_manager_id": company["admin_linking_id"],
    })
    assert response.status_code == 200, response.json
    return response.json


def sign_in_as(client, payroll_id):
    with client.session_transaction() as session:
        session["user"] = {"payroll_id": payroll_id}


def test_registered_admin_can_sign_in(app, client, company):
    assert re.fullmatch(r"DA-\d{6}", company["admin_payroll_id"])
    with app.app_context():
        for user_id in (company["admin_payroll_id"], "ann@example.com"):
            assert AuthUtils.authenticate_user(user_id, PASSWORD)
        assert not AuthUtils.authenticate_user("ann@example.com", PASSWORD.lstrip("$"))
    saved = BusinessEntity.objects.get(company_id=company["company_id"])
    assert saved.head_office.contact.phone == "+61412345678"
    assert [v.venue_id for v in saved.venues] == [company["venue_id"]]


@pytest.mark.parametrize("changes, message", [
    ({"acn": "004 085 617"}, "ACN"),
    ({"company_name": " "}, "company_name"),
    ({"head_office": "x"}, "head office"),
    ({"head_office": {**ADDRESS, "post_code": "30"}}, "post code"),
])
def test_bad_company_details_are_explained_and_save_nothing(client, changes, message):
    response = client.post(f"{API}/company", json=company_payload(**changes))
    assert response.status_code == 400
    assert message in response.json["error"]
    assert not BusinessEntity.objects and not Venue.objects and not BusinessUser.objects


def test_failed_registration_can_be_retried(client):
    bad = company_payload()
    bad["admin_user"]["first_name"] = "A" * 101  # only the last record rejects this
    assert client.post(f"{API}/company", json=bad).status_code == 400
    assert not BusinessEntity.objects and not Venue.objects
    assert client.post(f"{API}/company", json=company_payload()).status_code == 200


def test_duplicate_company_or_admin_email_is_refused(client, company):
    assert client.post(f"{API}/company", json=company_payload()).status_code == 400
    other = client.post(f"{API}/company", json=company_payload(acn="000 000 019"))
    assert other.status_code == 400 and "email" in other.json["error"]


def test_ids_already_in_use_are_skipped(client, app):
    first = client.post(f"{API}/company", json=company_payload()).json
    app.mongo.db["counters"].delete_many({})
    payload = company_payload(acn="000 000 019")
    payload["admin_user"]["email"] = "bob@example.com"
    second = client.post(f"{API}/company", json=payload)
    assert second.status_code == 200, second.json
    assert second.json["company_id"] != first["company_id"]
    assert second.json["admin_payroll_id"] != first["admin_payroll_id"]


def test_second_venue_gets_its_own_work_area_ids(client, company, venue):
    saved = Venue.objects.get(venue_id=venue["venue_id"])
    assert saved.venue_manager_name == "Ann Lee"
    head_office = Venue.objects.get(venue_id=company["venue_id"])
    ids = [wa.work_area_id for v in (saved, head_office) for wa in v.workareas]
    assert len(ids) == len(set(ids)) == 3
    listed = client.get(f"{API}/venues?company_id={company['company_id']}", headers=auth(company))
    assert [v["venue_name"] for v in listed.json] == ["Test Co - Head Office", "The Corner"]
    areas = client.get(f"{API}/work-areas?venue_id={venue['venue_id']}", headers=auth(company))
    assert [a["work_area_name"] for a in areas.json] == ["Kitchen", "Restaurant"]


def test_new_employee_can_sign_in(app, client, company, venue):
    response = client.post(
        f"{API}/employee", headers=auth(company), json=employee_payload(company, venue))
    assert response.status_code == 200, response.json
    payroll_id = response.json["payroll_id"]
    with app.app_context():
        user = AuthUtils.authenticate_user(payroll_id, PASSWORD)
    assert user["role_name"] == "Commis Chef"
    assert user["work_area_name"] == "Kitchen"
    assert user["personal_contact"] == "+61498765432"
    assert Employee.objects.get(payroll_id=payroll_id).linking_id == user["linking_id"]


def test_salary_and_existing_balances_are_kept(client, company, venue):
    response = client.post(f"{API}/employee", headers=auth(company), json=employee_payload(
        company, venue,
        employment={"hired_date": "2024-01-05", "employment_type": "full time",
                    "pay_type": "salary", "annual_salary": 98800},
        leave_balances={"holiday_accrued": 40}, employment_to_date={"days_employed": 300},
    ))
    assert response.status_code == 200, response.json
    user = BusinessUser.objects.get(payroll_id=response.json["payroll_id"])
    assert user.employment_details.pay_rate.hourly_rate == 50
    assert user.employment_details.pay_rate.per_annum_rate == 98800
    assert user.leave_entitlements["holiday_accrued"] == 40
    assert user.accrued_employment["days_employed"] == 300


@pytest.mark.parametrize("changes, message", [
    ({"role_id": "BOH-EMP-999"}, "Unknown role"),
    ({"venue_id": "VEN-9999-01"}, "not found"),
    ({"temporary_password": "short"}, "Password"),
    ({"employment": {"hired_date": "soon", "employment_type": "casual",
                     "pay_type": "hourly", "hourly_rate": 30}}, "Hired date"),
    ({"employment": {"hired_date": "2026-01-05", "employment_type": "casual",
                     "pay_type": "hourly"}}, "Hourly rate"),
])
def test_bad_employee_details_are_explained(client, company, venue, changes, message):
    response = client.post(
        f"{API}/employee", headers=auth(company), json=employee_payload(company, venue, **changes))
    assert response.status_code == 400
    assert message in response.json["error"]
    assert not Employee.objects


def test_other_companies_are_off_limits(client, company, venue):
    payload = company_payload(acn="000 000 019")
    payload["admin_user"]["email"] = "bob@example.com"
    other = client.post(f"{API}/company", json=payload).json
    headers = auth(other)
    assert [c["company_id"] for c in client.get(f"{API}/companies", headers=headers).json] \
        == [other["company_id"]]
    assert client.get(
        f"{API}/venues?company_id={company['company_id']}", headers=headers).status_code == 403
    assert client.get(
        f"{API}/work-areas?venue_id={venue['venue_id']}", headers=headers).status_code == 404
    assert client.post(
        f"{API}/employee", headers=headers, json=employee_payload(company, venue)
    ).status_code == 403
    mixed = employee_payload(company, venue, company_id=other["company_id"])
    assert client.post(f"{API}/employee", headers=headers, json=mixed).status_code == 400


def test_only_senior_staff_can_onboard(client, company, venue):
    made = client.post(
        f"{API}/employee", headers=auth(company), json=employee_payload(company, venue)).json
    sign_in_as(client, made["payroll_id"])
    assert client.get(f"{API}/companies").status_code == 403
    assert client.post(f"{API}/employee", json=employee_payload(company, venue)).status_code == 403

    # Senior management can add staff, but not someone above themselves
    BusinessUser.objects(payroll_id=made["payroll_id"]).update(role_id="FOH-SRM-301")
    assert client.post(f"{API}/employee", json=employee_payload(company, venue)).status_code == 200
    above = employee_payload(company, venue, role_id="BOH-EXE-202")
    assert client.post(f"{API}/employee", json=above).status_code == 403

    managers = client.get(f"{API}/managers").json
    assert {m["name"] for m in managers} == {"Ann Lee", "Sam Cook"}

    BusinessUser.objects(payroll_id=made["payroll_id"]).update(status="inactive")
    assert client.get(f"{API}/companies").status_code == 403


def test_signed_out_users_only_get_registration(client):
    for path in ("companies", "venues", "work-areas", "managers"):
        assert client.get(f"{API}/{path}").status_code == 401
    assert client.post(f"{API}/employee", json={}).status_code == 401
    assert client.post(f"{API}/venue", json={}).status_code == 401


def test_new_admin_can_add_venues_while_someone_else_is_signed_in(client, company):
    other = client.post(f"{API}/company", json=company_payload(
        company_name="Second Co", acn="000 000 019",
        admin_user={**company_payload()["admin_user"], "email": "bea@example.com"}))
    assert other.status_code == 200, other.json
    other = other.json
    sign_in_as(client, company["admin_payroll_id"])

    def add_venue(headers):
        return client.post(f"{API}/venue", headers=headers, json={
            "company_id": other["company_id"], "venue_name": "Annexe", "location": ADDRESS,
            "work_areas": [{"name": "Kitchen"}], "venue_manager_id": other["admin_linking_id"]})

    assert add_venue({}).status_code == 403
    assert add_venue({"Authorization": "Bearer not-valid"}).status_code == 403
    response = add_venue(auth(other))
    assert response.status_code == 200, response.json
