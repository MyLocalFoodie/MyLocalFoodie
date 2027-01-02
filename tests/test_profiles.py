"""Staff profiles: who can see and change whose details, and photos."""
from datetime import datetime

import mongomock
import pytest

from app import create_app

API = "/api/v1/profiles"
JPEG = b"\xff\xd8\xff\xe0 picture"
KIN = {"name": "Kim", "relationship": "Friend", "contact": "0412 345 678"}


def person(payroll_id, level, company="C1", **extra):
    return {
        "payroll_id": payroll_id, "first_name": payroll_id, "last_name": "Test", "preferred_name": None,
        "role_id": f"BOH-{level}-201", "role_name": level, "company_id": company, "venue_id": "V0", "venue_name": "Venue",
        "work_area_name": "Kitchen", "work_email": f"{payroll_id}@example.com", "address": "1 Test Street",
        "suburb": "Sydney", "state": "NSW", "post_code": "2000", "personal_contact": "+61412345678",
        "date_of_birth": datetime(1990, 1, 2), "next_of_kin": None, "password": "SECRET",
        "employment_details": {"hired_date": datetime(2024, 3, 4), "employment_type": "casual",
                               "pay_rate": {"hourly_rate": 30}}, **extra,
    }


STAFF = [
    person("exec", "EXE"), person("exec2", "EXE"), person("senior", "SRM"), person("senior2", "SRM"),
    person("manager", "MGT"), person("cook", "EMP"), person("rival", "EXE", company="C2"),
    person("gone", "EXE", status="inactive"), person("bare", "EMP", employment_details=None),
]


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture
def db(monkeypatch):
    db = mongomock.MongoClient().test
    db.business_users.insert_many([dict(p) for p in STAFF])
    db.employee.insert_many([dict(p) for p in STAFF])
    monkeypatch.setattr("app.services.profiles.profiles_services._get_db", lambda: db)
    monkeypatch.setattr("app.services.staff_directory.directory_services._get_db", lambda: db)
    return db


@pytest.fixture
def api(flask_app, db):
    def call(who, method="GET", path="/me", base=API, **kwargs):
        client = flask_app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(f"{base}{path}", method=method, **kwargs)
    return call


def test_own_profile(api):
    response = api("cook")
    profile = response.get_json()
    assert (profile["first_name"], profile["date_of_birth"], profile["hired_date"]) == ("cook", "1990-01-02", "2024-03-04")
    assert (profile["can_edit_contact"], profile["can_edit_record"]) == (True, False)
    assert "SECRET" not in response.text and "pay_rate" not in response.text
    assert response.headers["Cache-Control"] == "private, no-store"


@pytest.mark.parametrize("who, target, status", [
    (None, "cook", 401), ("gone", "cook", 403), ("cook", "manager", 403), ("manager", "cook", 403),
    ("cook", "nobody", 403), ("senior", "cook", 200), ("senior", "exec", 200), ("exec", "nobody", 404),
    ("rival", "cook", 404),
])
def test_who_can_see(api, who, target, status):
    assert api(who, path=f"/{target}").status_code == status


@pytest.mark.parametrize("who, target, contact, record", [
    ("cook", "cook", 200, 403), ("senior", "senior", 200, 403), ("exec", "exec", 200, 200),
    ("exec", "senior", 200, 200), ("senior", "cook", 200, 200), ("senior", "manager", 200, 200),
    ("exec", "exec2", 403, 403), ("senior", "senior2", 403, 403), ("senior", "exec", 403, 403),
    ("manager", "cook", 403, 403), ("rival", "cook", 404, 404),
])
def test_who_can_change(api, db, who, target, contact, record):
    assert api(who, "PATCH", f"/{target}", json={"suburb": "Perth"}).status_code == contact
    assert api(who, "PATCH", f"/{target}", json={"last_name": "New"}).status_code == record
    assert api(who, "PUT", f"/{target}/photo", data=JPEG).status_code == contact
    saved = db.business_users.find_one({"payroll_id": target})
    assert (saved["suburb"], saved["last_name"]) == (
        "Perth" if contact == 200 else "Sydney", "New" if record == 200 else "Test")
    assert db.staff_photos.count_documents({}) == (contact == 200)


def test_one_refused_field_stops_the_rest(api, db):
    assert api("cook", "PATCH", "/cook", json={"suburb": "Perth", "last_name": "New"}).status_code == 403
    assert db.business_users.find_one({"payroll_id": "cook"})["suburb"] == "Sydney"


def test_changes_reach_both_staff_records(api, db):
    changes = {"preferred_name": " Cookie ", "personal_contact": "0498 765 432", "next_of_kin": KIN,
               "hired_date": "2025-05-06", "employment_type": "part time"}
    assert api("senior", "PATCH", "/cook", json=changes).status_code == 200
    for records in (db.business_users, db.employee):
        saved = records.find_one({"payroll_id": "cook"})
        assert (saved["preferred_name"], saved["personal_contact"]) == ("Cookie", "+61498765432")
        assert saved["next_of_kin"] == {**KIN, "contact": "+61412345678"}
        assert saved["employment_details"] == {
            "hired_date": datetime(2025, 5, 6), "employment_type": "part time", "pay_rate": {"hourly_rate": 30}}
        assert (saved["updated_by"], saved["password"]) == ("senior", "SECRET")


@pytest.mark.parametrize("changes", [
    None, [], {}, {"role_id": "BOH-EXE-201"}, {"password": "x"}, {"employment_details.pay_rate": 1}, {"$set": 1},
    {"suburb": ""}, {"suburb": {"$gt": ""}}, {"address": "x"}, {"first_name": "x" * 51}, {"post_code": "20"},
    {"post_code": "²²²²"}, {"personal_contact": "123"}, {"personal_contact": 5}, {"next_of_kin": None},
    {"next_of_kin": {**KIN, "name": ""}}, {"date_of_birth": "2999-01-01"}, {"date_of_birth": "soon"},
    {"hired_date": None}, {"employment_type": "boss"}, {"employment_type": []},
])
def test_bad_changes(api, db, changes):
    assert api("exec", "PATCH", "/cook", json=changes).status_code == 400
    assert "updated_by" not in db.business_users.find_one({"payroll_id": "cook"})


def test_no_employment_record(api):
    assert api("exec", "PATCH", "/bare", json={"employment_type": "casual"}).status_code == 400
    assert api("exec", "PATCH", "/bare", json={"suburb": "Perth"}).status_code == 200


def test_photos(api):
    assert api("cook", path="/cook/photo").status_code == 404
    assert api("cook", "PUT", "/cook/photo", data=JPEG).get_json()["photo"]
    photo = api("senior", path="/cook/photo")
    assert (photo.data, photo.mimetype, photo.headers["X-Content-Type-Options"]) == (JPEG, "image/jpeg", "nosniff")
    assert api("manager", path="/cook/photo").status_code == 403
    assert api("rival", path="/cook/photo").status_code == 404
    assert api("exec2", "DELETE", "/exec/photo").status_code == 403
    assert api("cook", "DELETE", "/cook/photo").get_json()["photo"] is None
    assert api("cook", path="/cook/photo").status_code == 404


@pytest.mark.parametrize("data", [b"", b"<svg onload=alert(1)>", b"GIF89a", JPEG + b"0" * 2 * 1024 * 1024])
def test_bad_photos(api, db, data):
    assert api("cook", "PUT", "/cook/photo", data=data).status_code == 400
    assert db.staff_photos.count_documents({}) == 0


def test_own_new_name_shows_straight_away(flask_app, db):
    client = flask_app.test_client()
    with client.session_transaction() as session:
        session["user"] = {"payroll_id": "cook", "role": "Cook"}
    client.patch(f"{API}/cook", json={"preferred_name": "Cookie"})
    with client.session_transaction() as session:
        assert (session["user"]["preferred_name"], session["user"]["role"]) == ("Cookie", "Cook")


@pytest.mark.parametrize("who, target, link", [("senior", "cook", True), ("senior", "exec", False)])
def test_directory_profile_links_to_editing(api, who, target, link):
    page = api(who, path=f"/employee/{target}", base="")
    assert page.status_code == 200
    assert (f"/employee/{target}/edit" in page.text) is link


def test_pages(api):
    assert api("gone", path="/employee/cook", base="").status_code == 403
    assert 'data-payroll-id="me"' in api("cook", path="/settings/profile", base="").text
    assert 'data-payroll-id="cook"' in api("senior", path="/employee/cook/edit", base="").text
    assert api(None, path="/employee/cook/edit", base="").status_code == 302


def test_only_group_executives_choose_the_other_venues_someone_leads(api, db):
    places = {"headchef": ("BOH-EXE-207", "V1"), "execchef": ("BOH-EXE-202", "V1"), "ceo": ("ADM-EXE-101", "V1"),
              "waiter": ("FOH-EMP-304", "V2"), "third": ("FOH-EMP-304", "V3"), "elsewhere": ("FOH-EMP-304", "V9")}
    for who, (role_id, venue) in places.items():
        company = "C2" if who == "elsewhere" else "C1"
        record = person(who, "EXE", company=company, role_id=role_id, venue_id=venue)
        db.business_users.insert_one({**record, "venue_name": venue})
        db.employee.insert_one({**record, "venue_name": venue})

    save = lambda who, target, venues: api(who, "PATCH", f"/{target}", json={"other_venue_ids": venues})  # noqa: E731
    saved = save("ceo", "headchef", ["V2", "V1"])  # their main venue isn't another one
    assert saved.status_code == 200 and saved.get_json()["other_venues"] == [{"id": "V2", "name": "V2"}]
    assert [v["id"] for v in saved.get_json()["venue_choices"]] == ["V2", "V3", "V0"]
    assert db.business_users.find_one({"payroll_id": "headchef"})["other_venue_ids"] == ["V2"]

    assert save("headchef", "headchef", ["V3"]).status_code == 403
    assert save("execchef", "headchef", ["V3"]).status_code == 403
    assert save("ceo", "execchef", ["V2"]).status_code == 403  # already sees every venue
    assert save("ceo", "waiter", ["V1"]).status_code == 403  # doesn't lead one
    for wrong in (["V9"], ["nowhere"], "V2", [1], None):
        assert save("ceo", "headchef", wrong).status_code == 400
    seen = api("headchef").get_json()
    assert seen["can_set_venues"] is False and seen["venue_choices"] == [] and len(seen["other_venues"]) == 1
    assert save("ceo", "headchef", []).get_json()["other_venues"] == []
