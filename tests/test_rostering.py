"""Rosters: who can see and change shifts, and which shifts are accepted."""
import pytest
from tests.support.database import connect_mock
from mongoengine import disconnect

from app import create_app
from app.models.business_entities.venues_models import Venue
from app.models.business_entities.workAreas_models import WorkArea
from app.models.roster.roster_models import Shift

API = "/api/v1/rostering"
WEEK = "2026-03-02"  # a Monday


def person(payroll_id, role, venue="V1", area="KITCHEN", company="C1", **extra):
    return {
        "payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id,
        "last_name": "Test", "role_id": f"BOH-{role}-201", "role_name": role, "company_id": company,
        "venue_id": venue, "venue_name": f"Venue {venue}", "work_area_id": area,
        "work_area_name": area.title(), "password": "SECRET", **extra,
    }


STAFF = [
    person("exec", "EXE"), person("senior", "SRM"), person("manager", "MGT"), person("head", "DPM"),
    person("cook", "EMP"), person("sous", "SDM"), person("barback", "EMP", area="BAR"),
    person("other", "EMP", venue="V2"), person("rival", "EXE", venue="V9", company="C2"),
    person("gone", "EXE", status="inactive"),
]


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture
def api(flask_app, monkeypatch):
    disconnect()
    db = connect_mock("roster_test")["roster_test"]
    db.business_users.insert_many([dict(p) for p in STAFF])
    monkeypatch.setattr("app.services.rostering.rostering_services._get_db", lambda: db)

    def call(who, method, path, **kwargs):
        client = flask_app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(f"{API}/{path}", method=method, **kwargs)

    yield call
    disconnect()


def shift(who="cook", **changes):
    return {"linking_id": f"L-{who}" if who else None, "date": "2026-03-03", "start_time": "09:00",
            "end_time": "17:00", "break_minutes": 30, "status": "published", **changes}


def week(api, who, extra=""):
    return api(who, "GET", f"week?start={WEEK}{extra}")


@pytest.mark.parametrize("who, staff, venues", [
    ("exec", {"exec", "senior", "manager", "head", "cook", "sous", "barback"}, 2),
    ("senior", {"exec", "senior", "manager", "head", "cook", "sous", "barback"}, 1),
    ("manager", {"exec", "senior", "manager", "head", "cook", "sous", "barback"}, 1),
    ("cook", {"exec", "senior", "manager", "head", "cook", "sous"}, 1),
    ("sous", {"exec", "senior", "manager", "head", "cook", "sous"}, 1),
    ("barback", {"barback"}, 1),
])
def test_who_sees_whom(api, who, staff, venues):
    data = week(api, who).json
    assert {p["name"].split()[0] for p in data["staff"]} == staff
    assert len(data["venues"]) == venues
    assert "SECRET" not in str(data)


@pytest.mark.parametrize("who, target, allowed", [
    ("exec", "other", True), ("exec", "barback", True), ("exec", "rival", False),
    ("senior", "barback", True), ("senior", "other", False),
    ("manager", "cook", True), ("manager", "barback", False), ("manager", "other", False),
    ("head", "cook", True), ("head", "barback", False),
    ("sous", "cook", False), ("cook", "cook", False), ("exec", "gone", False),
])
def test_who_can_roster_whom(api, who, target, allowed):
    response = api(who, "POST", "shifts", json=shift(target))
    assert response.status_code == (200 if allowed else 403)
    assert Shift.objects.count() == (1 if allowed else 0)


def test_changing_and_deleting_need_permission_too(api):
    path = "shifts/" + api("exec", "POST", "shifts", json=shift("barback")).json["id"]
    for who in ("manager", "cook", "barback"):
        assert api(who, "PUT", path, json=shift("cook")).status_code == 403
        assert api(who, "DELETE", path).status_code == 403
    assert api("rival", "PUT", path, json=shift("rival")).status_code == 404
    assert api("rival", "DELETE", path).status_code == 404

    # A manager can't hand their own area's shift to another area either
    mine = "shifts/" + api("manager", "POST", "shifts", json=shift("cook")).json["id"]
    assert api("manager", "PUT", mine, json=shift("barback")).status_code == 403

    changed = api("exec", "PUT", path, json=shift("barback", end_time="18:00"))
    assert changed.json["hours"] == 8.5
    assert api("exec", "DELETE", path).status_code == 200
    assert api("exec", "DELETE", path).status_code == 404
    assert api("exec", "DELETE", "shifts/nonsense").status_code == 404


@pytest.mark.parametrize("who, query", [
    ("manager", "&venue_id=V2"), ("cook", "&venue_id=V2"), ("cook", "&work_area_id=BAR"), ("rival", "&venue_id=V1"),
])
def test_other_places_are_refused(api, who, query):
    assert week(api, who, query).status_code == 403


def test_drafts_are_hidden_until_published(api):
    draft = api("exec", "POST", "shifts", json=shift("barback", status="draft")).json
    assert [s["id"] for s in week(api, "exec").json["shifts"]] == [draft["id"]]
    for who in ("manager", "barback"):
        assert week(api, who).json["shifts"] == []
    assert api("barback", "GET", f"my-week?start={WEEK}").json["shifts"] == []
    api("exec", "PUT", f"shifts/{draft['id']}", json=shift("barback"))
    assert len(week(api, "manager").json["shifts"]) == 1
    assert len(api("barback", "GET", f"my-week?start={WEEK}").json["shifts"]) == 1


def test_open_shifts(api):
    place = {"venue_id": "V1", "work_area_id": "KITCHEN"}
    made = api("manager", "POST", "shifts", json=shift(None, **place))
    assert made.status_code == 200 and made.json["linking_id"] is None
    assert api("manager", "POST", "shifts",
               json=shift(None, venue_id="V1", work_area_id="BAR")).status_code == 403
    assert len(api("cook", "GET", f"my-week?start={WEEK}").json["open_shifts"]) == 1
    assert api("barback", "GET", f"my-week?start={WEEK}").json["open_shifts"] == []
    assigned = api("manager", "PUT", f"shifts/{made.json['id']}", json=shift("cook"))
    assert assigned.json["linking_id"] == "L-cook"


@pytest.mark.parametrize("changes, hours", [
    ({}, 7.5), ({"start_time": "18:00", "end_time": "02:00"}, 7.5),
    ({"end_time": "00:00", "break_minutes": 0}, 15), ({"is_rdo": True}, 0),
])
def test_hours(api, changes, hours):
    assert api("exec", "POST", "shifts", json=shift(**changes)).json["hours"] == hours


@pytest.mark.parametrize("changes", [
    {"date": "03/03/2026"}, {"date": None}, {"start_time": "9am"}, {"end_time": "24:00"},
    {"end_time": None}, {"end_time": "09:00"}, {"break_minutes": 480}, {"break_minutes": -5},
    {"break_minutes": "30"}, {"notes": "x" * 501}, {"status": "done"}, {"linking_id": {"$ne": None}},
    {"linking_id": None}, {"linking_id": None, "venue_id": {"$ne": 1}, "work_area_id": "BAR"},
])
def test_bad_shifts_are_refused(api, changes):
    response = api("exec", "POST", "shifts", json=shift(**changes))
    assert response.status_code == 400 and response.json["error"]
    assert not Shift.objects


@pytest.mark.parametrize("second, clash", [
    ({}, True), ({"start_time": "17:00", "end_time": "20:00"}, False),
    ({"start_time": "16:30", "end_time": "20:00"}, True), ({"is_rdo": True}, True),
    ({"date": "2026-03-02", "start_time": "22:00", "end_time": "09:30"}, True),
    ({"date": "2026-03-02", "start_time": "22:00", "end_time": "09:00"}, False),
    ({"date": "2026-03-04", "is_rdo": True}, False), ({"linking_id": "L-sous"}, False),
])
def test_one_person_cannot_be_in_two_places(api, second, clash):
    first = api("exec", "POST", "shifts", json=shift()).json
    response = api("exec", "POST", "shifts", json=shift(**second))
    assert response.status_code == (400 if clash else 200)
    # Editing a shift doesn't clash with itself
    assert api("exec", "PUT", f"shifts/{first['id']}", json=shift(notes="x")).status_code == 200


def test_shift_stays_visible_after_someone_leaves(api, flask_app):
    api("exec", "POST", "shifts", json=shift("cook"))
    from app.services.rostering import rostering_services
    rostering_services._get_db().business_users.update_one(
        {"payroll_id": "cook"}, {"$set": {"status": "inactive"}})
    cook = [p for p in week(api, "exec").json["staff"] if p["linking_id"] == "L-cook"]
    assert len(cook) == 1 and cook[0]["can_edit"] is False


def test_sign_in_is_required_and_deactivated_staff_are_refused(api):
    assert week(api, None).status_code == 401
    assert api(None, "POST", "shifts", json=shift()).status_code == 401
    assert week(api, "gone").status_code == 403


@pytest.mark.parametrize("change", [
    {"status": "inactive"}, {"work_area_id": "BAR"}, {"venue_id": "V2"}])
def test_editing_a_shift_keeps_someone_who_moved_or_left(api, change):
    saved = api("manager", "POST", "shifts", json=shift("cook")).json
    saved = saved.get("shift", saved)
    from app.services.rostering import rostering_services
    rostering_services._get_db().business_users.update_one({"payroll_id": "cook"}, {"$set": change})

    listed = week(api, "manager").json
    assert "L-cook" in {p["linking_id"] for p in listed["staff"]}
    reply = api("manager", "PUT", f"shifts/{saved['id']}", json=shift("cook", end_time="18:00"))
    assert reply.status_code == 200, reply.json
    record = Shift.objects.get()
    assert (record.linking_id, record.venue_id, record.work_area_id, record.end_time) == (
        "L-cook", "V1", "KITCHEN", "18:00")
    # They still can't be given anything new here
    new = api("manager", "POST", "shifts", json=shift("cook", date="2026-03-05"))
    assert new.status_code == 403


def test_roster_stays_open_after_the_last_person_leaves(api):
    from app.services.rostering import rostering_services
    db = rostering_services._get_db()
    # Built from the model, so the field names match what onboarding saves
    db[Venue._get_collection_name()].insert_one(Venue(venue_id="V2", venue_name="Venue V2", workareas=[
        WorkArea(work_area_id="KITCHEN", work_area_name="Kitchen")]).to_mongo())
    empty_place = {"linking_id": None, "venue_id": "V2", "work_area_id": "KITCHEN"}
    assert api("exec", "POST", "shifts", json=shift("other")).status_code == 200
    opened = api("exec", "POST", "shifts", json=shift(None, **empty_place))
    assert opened.status_code == 200, opened.json
    db.business_users.update_one({"payroll_id": "other"}, {"$set": {"status": "inactive"}})

    data = week(api, "exec", "&venue_id=V2").json
    assert {"id": "V2", "name": "Venue V2"} in data["venues"]
    assert data["work_areas"] == [{"id": "KITCHEN", "name": "Kitchen", "can_edit": True}]
    assert len(data["shifts"]) == 2
    edited = api("exec", "PUT", f"shifts/{opened.json['id']}", json=shift(None, **empty_place, notes="x"))
    assert edited.status_code == 200, edited.json

    # Nobody gains access to a venue they couldn't see before
    assert week(api, "manager", "&venue_id=V2").status_code == 403
    assert week(api, "rival", "&venue_id=V2").status_code == 403
    assert week(api, "exec", "&venue_id=V7").status_code == 403


def test_drafts_do_not_reveal_an_emptied_venue(api):
    from app.services.rostering import rostering_services
    api("exec", "POST", "shifts", json=shift("other", status="draft"))
    rostering_services._get_db().business_users.update_one(
        {"payroll_id": "other"}, {"$set": {"status": "inactive"}})
    # An Assistant General Manager sees every venue's roster, but can't change this one
    rostering_services._get_db().business_users.update_one(
        {"payroll_id": "senior"}, {"$set": {"role_id": "FOH-SRM-301"}})
    assert week(api, "exec", "&venue_id=V2").status_code == 200
    assert week(api, "senior", "&venue_id=V2").status_code == 403
