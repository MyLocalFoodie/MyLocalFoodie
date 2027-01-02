"""Timesheets: whose hours someone can send, see and approve, and when they're locked."""
from datetime import datetime

import pytest
from mongoengine import disconnect

from app import create_app
from app.models.roster.roster_models import Shift
from app.models.roster.timesheet_models import Timesheet
from tests.support.database import connect_mock

API = "/api/v1/rostering/timesheets"
WEEK = "2026-03-02"  # a Monday
DAY = "2026-03-03"


def person(payroll_id, role_id, venue="V1", area="KITCHEN", company="C1", **extra):
    return {"payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id.title(),
            "last_name": "Test", "role_id": role_id, "role_name": "Role", "company_id": company, "venue_id": venue,
            "work_area_id": area, "work_area_name": area and area.title(), "password": "SECRET", **extra}


STAFF = [
    person("headchef", "BOH-EXE-207"), person("manager", "BOH-MGT-201"), person("cook", "BOH-EMP-201"),
    person("kitchenhand", "BOH-EMP-202"), person("barback", "FOH-EMP-301", area="BAR"),
    person("barmanager", "FOH-MGT-303", area="BAR"), person("other", "BOH-EMP-201", venue="V2"),
    person("otherchef", "BOH-EXE-207", venue="V2"), person("director", "FOH-EXE-303"),
    person("rival", "ADM-EXE-101", company="C2"), person("placeless", "BOH-EMP-201", venue=None, area=None),
    person("gone", "BOH-EMP-201", status="inactive"),
]


@pytest.fixture(scope="module")
def app():
    return create_app("testing")


@pytest.fixture
def api(app, monkeypatch):
    disconnect()
    db = connect_mock("timesheets_test")["timesheets_test"]
    db.business_users.insert_many([dict(p) for p in STAFF])
    monkeypatch.setattr("app.services.rostering.rostering_services._get_db", lambda: db)

    def call(who, method="GET", path=f"?start={WEEK}", body=None):
        client = app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(API + path, method=method, json=body)

    yield call
    disconnect()


def rostered(who="cook", date=DAY, **changes):
    staff = next(p for p in STAFF if p["payroll_id"] == who)
    place = {key: staff[key] for key in ("company_id", "venue_id", "work_area_id", "linking_id")}
    return str(Shift(**{**place, "date": datetime.fromisoformat(date), "start_time": "09:00", "end_time": "17:00",
                        "break_minutes": 30, "status": "published", **changes}).save().id)


def hours(**changes):
    return {"date": DAY, "start_time": "09:00", "end_time": "17:30", "break_minutes": 30, "notes": "", **changes}


def send(api, who="cook", **changes):
    response = api(who, "POST", "", hours(**changes))
    assert response.status_code == 200, response.json
    return response.json


def approve(api, who, *sheets):
    return api(who, "POST", "/approve", {"timesheets": [{"id": s["id"], "version": s["version"]} for s in sheets]})


def send_back(api, who, sheet, reason="Check your finish time"):
    return api(who, "POST", f"/{sheet['id']}/send-back", {"version": sheet["version"], "reason": reason})


def test_only_active_staff_have_timesheets(api):
    assert [api(who).status_code for who in (None, "gone", "nobody", "cook")] == [401, 403, 403, 200]


def test_sending_hours_for_a_shift(api):
    shift_id = rostered()
    sheet = send(api, shift_id=shift_id, date="2026-01-01", notes=" Late table ")
    assert (sheet["date"], sheet["hours"], sheet["status"], sheet["notes"]) == (DAY, 8, "submitted", "Late table")
    mine = api("cook").json
    assert [s["id"] for s in mine["shifts"]] == [shift_id] and [t["id"] for t in mine["timesheets"]] == [sheet["id"]]
    assert mine["can_approve"] is False and mine["team"] == mine["waiting"] == []
    again = api("cook", "POST", "", hours(shift_id=shift_id, start_time="18:00", end_time="19:00", break_minutes=0))
    assert again.status_code == 400 and "already sent" in again.json["error"]


@pytest.mark.parametrize("changes", [
    {"who": "kitchenhand"}, {"status": "draft"}, {"is_rdo": True}, {"company_id": "C2"}])
def test_a_shift_has_to_be_on_their_own_published_roster(api, changes):
    assert api("cook", "POST", "", hours(shift_id=rostered(**changes))).status_code == 404
    assert Timesheet.objects.count() == 0


@pytest.mark.parametrize("changes, error", [
    ({"start_time": "9"}, "start and finish"), ({"end_time": "09:00"}, "the same"), ({"break_minutes": 510}, "break is longer"),
    ({"break_minutes": -1}, "minutes"), ({"date": "2026-02-31"}, "valid date"), ({"notes": "x" * 501}, "500"),
    ({"date": "2099-01-01"}, "once you've worked"),
])
def test_hours_have_to_make_sense(api, changes, error):
    response = api("cook", "POST", "", hours(**changes))
    assert response.status_code == 400 and error in response.json["error"]
    assert Timesheet.objects.count() == 0


def test_overnight_work_and_overlaps(api):
    assert send(api, start_time="18:00", end_time="02:00", break_minutes=0)["hours"] == 8
    clash = api("cook", "POST", "", hours(date="2026-03-04", start_time="01:00", end_time="05:00"))
    assert clash.status_code == 400 and "already have a timesheet" in clash.json["error"]
    send(api, date="2026-03-04", start_time="02:00", end_time="05:00")
    send(api, "kitchenhand", start_time="18:00", end_time="02:00")  # someone else's don't count


def test_unrostered_work_needs_a_place(api):
    assert api("placeless", "POST", "", hours()).status_code == 403


@pytest.mark.parametrize("who, kitchen, bar, other_venue", [
    ("cook", 403, 403, 403), ("manager", 200, 403, 403), ("barmanager", 403, 200, 403), ("headchef", 200, 200, 403),
    ("otherchef", 403, 403, 200), ("director", 200, 200, 200), ("rival", 404, 404, 404),
])
def test_approving_follows_who_can_change_the_roster(api, who, kitchen, bar, other_venue):
    sheets = [send(api, name) for name in ("kitchenhand", "barback", "other")]
    seen = {t["id"] for t in api(who).json["waiting"]}
    for sheet, status in zip(sheets, (kitchen, bar, other_venue)):
        assert (sheet["id"] in seen) is (status == 200)
        assert send_back(api, who, sheet).status_code == status
        approved = approve(api, who, sheet)
        # Another company's looks the same as one that's gone
        assert approved.status_code == (200 if status == 404 else status) and not (approved.json.get("approved"))
    assert Timesheet.objects(status="returned").count() == (kitchen, bar, other_venue).count(200)


def test_nobody_approves_their_own(api):
    sheet = send(api, "headchef")
    assert api("headchef").json["waiting"] == [] and api("headchef").json["team"] == []
    assert approve(api, "headchef", sheet).status_code == send_back(api, "headchef", sheet).status_code == 403
    assert approve(api, "manager", sheet).json == {"approved": 1, "changed": 0}


def test_approved_hours_are_locked_until_sent_back(api):
    sheet = send(api)
    path = f"/{sheet['id']}"
    assert approve(api, "manager", sheet).json["approved"] == 1
    record = Timesheet.objects.get()
    assert record.reviewed_by == "manager" and record.reviewed_at
    assert api("cook", "PUT", path, hours(end_time="20:00")).status_code == 400
    assert api("cook", "DELETE", path).status_code == 400
    assert Timesheet.objects.get().end_time == "17:30"

    sheet = api("cook").json["timesheets"][0]
    assert send_back(api, "manager", sheet, " ").status_code == 400
    assert send_back(api, "manager", sheet).json["reason"] == "Check your finish time"
    fixed = api("cook", "PUT", path, hours(end_time="17:00")).json
    assert (fixed["status"], fixed["reason"], fixed["hours"]) == ("submitted", "", 7.5)


def test_hours_changed_after_the_manager_looked_are_not_approved(api):
    seen, same = send(api), send(api, "kitchenhand")
    api("cook", "PUT", f"/{seen['id']}", hours(end_time="23:00"))
    assert approve(api, "manager", seen, same).json == {"approved": 1, "changed": 1}
    assert send_back(api, "manager", seen).status_code == 400
    assert Timesheet.objects.get(linking_id="L-cook").status == "submitted"


def test_a_removed_timesheet_does_not_stop_the_rest_being_approved(api):
    sheets = [send(api, date=f"2026-03-0{day}") for day in (2, 3, 4)]
    api("cook", "DELETE", f"/{sheets[1]['id']}")
    assert approve(api, "manager", *sheets).json == {"approved": 2, "changed": 1}


def test_nothing_is_approved_if_one_is_not_theirs_to_approve(api):
    assert approve(api, "manager", send(api), send(api, "barback")).status_code == 403
    assert Timesheet.objects(status="approved").count() == 0


def test_a_shift_moved_to_another_day_no_longer_matches(api):
    shift_id = rostered()
    send(api, shift_id=shift_id, end_time="17:00")
    assert api("manager").json["waiting"][0]["rostered"]["hours"] == 7.5
    Shift.objects(id=shift_id).update(date=datetime(2026, 3, 5))
    assert api("manager").json["waiting"][0]["rostered"] is None


def test_people_only_change_their_own(api):
    sheet = send(api)
    for who in ("kitchenhand", "manager", "rival"):
        assert api(who, "PUT", f"/{sheet['id']}", hours()).status_code == 404
        assert api(who, "DELETE", f"/{sheet['id']}").status_code == 404
    assert api("cook", "DELETE", f"/{sheet['id']}").status_code == 200
    assert Timesheet.objects.count() == 0


@pytest.mark.parametrize("path, body", [
    ("/approve", None), ("/approve", {}), ("/approve", {"timesheets": []}), ("/approve", {"timesheets": ["x"]}),
    ("/approve", {"timesheets": [{"id": "x", "version": {"$gt": 0}}]}), ("", None), ("", []),
])
def test_bad_requests_are_refused(api, path, body):
    assert api("manager", "POST", path, body).status_code == 400


def test_bad_ids_are_not_found(api):
    assert api("cook", "PUT", "/x", hours()).status_code == 404
    assert api("cook", "POST", "", hours(shift_id={"$ne": None})).status_code == 404
    assert approve(api, "manager", {"id": "x", "version": 1}).json == {"approved": 0, "changed": 1}


def test_the_team_week_shows_rostered_and_missing_hours(api):
    shift_id = rostered()
    rostered(date="2026-03-04")
    rostered("barback")
    rostered("other")
    rostered("manager")
    send(api, shift_id=shift_id)
    send(api, date="2026-02-20")  # an earlier week, still waiting
    data = api("manager").json
    assert [(p["name"], len(p["shifts"]), len(p["timesheets"])) for p in data["team"]] == [("Cook Test", 2, 1)]
    assert [(t["date"], t["rostered"] and t["rostered"]["hours"]) for t in data["waiting"]] == [
        ("2026-02-20", None), (DAY, 7.5)]
    assert data["waiting_count"] == 2
    assert "SECRET" not in str(data)


def test_dashboard_counts(api):
    from app.services.rostering.timesheets_services import TimesheetService

    def counts(who, today="2026-03-05"):
        return tuple(TimesheetService(who).get_to_do(today).values())

    shift_id = rostered()
    rostered(date="2026-03-05")  # today's isn't late yet
    assert counts("cook") == (0, 0, 1)
    sheet = send(api, shift_id=shift_id)
    assert counts("cook") == (0, 0, 0) and counts("manager") == (1, 0, 0) and counts("barmanager") == (0, 0, 0)
    send_back(api, "manager", sheet)
    assert counts("cook") == (0, 1, 0) and counts("manager") == (0, 0, 0)
    assert counts("rival") == (0, 0, 0)
