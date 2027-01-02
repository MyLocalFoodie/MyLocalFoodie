"""The dashboard: real to-dos, shifts and notices, each only for people allowed to see them."""
from datetime import datetime
from pathlib import Path

import pytest
from mongoengine import disconnect

from app import create_app
from app.models.job_descriptions.job_descriptions_models import JobDescription
from app.models.notes.notes_models import Note
from app.models.roster.roster_models import Shift
from app.models.roster.timesheet_models import Timesheet
from tests.support.database import connect_mock

ROOT = Path(__file__).parents[1]
TODAY = "2026-03-03"


def person(payroll_id, role_id, venue="V1", area="KITCHEN", company="C1", **extra):
    return {
        "payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id.title(),
        "last_name": "Test", "role_id": role_id, "role_name": "Role", "company_id": company,
        "venue_id": venue, "venue_name": f"Venue {venue}", "work_area_id": area,
        "work_area_name": area and area.title(), "password": "SECRET", **extra,
    }


STAFF = [
    person("sous", "BOH-SRM-201"), person("cook", "BOH-EMP-201"), person("barback", "FOH-EMP-301", area="BAR"),
    person("other", "BOH-EMP-201", venue="V2"), person("rival", "BOH-EXE-202", company="C2"),
    person("placeless", "BOH-EMP-201", venue=None, area=None), person("gone", "BOH-EMP-201", status="inactive"),
]


@pytest.fixture(scope="module")
def app():
    return create_app("testing")


@pytest.fixture
def get(app, monkeypatch):
    disconnect()
    db = connect_mock("dashboard_test")["dashboard_test"]
    db.business_users.insert_many([dict(p) for p in STAFF])
    for name in ("rostering", "notes", "job_descriptions", "takings"):
        monkeypatch.setattr(f"app.services.{name}.{name}_services._get_db", lambda: db)

    def call(who, date=TODAY):
        client = app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.get("/api/v1/dashboard", query_string={"date": date} if date else {})

    yield call
    disconnect()


def shift(who="cook", date=TODAY, venue="V1", area="KITCHEN", company="C1", **changes):
    Shift(**{
        "linking_id": f"L-{who}" if who else None, "date": datetime.strptime(date, "%Y-%m-%d"),
        "company_id": company, "venue_id": venue, "work_area_id": area, "start_time": "09:00",
        "end_time": "17:00", "status": "published", **changes}).save()


def describe(role_id):
    JobDescription(company_id="C1", role_id=role_id, job_title="Cook", job_type="Full-time", job_description="Cooks.").save()


def to_do(response):
    return {item["kind"]: item["count"] for item in response.get_json()["to_do"]}


def test_sign_in_is_needed(get):
    assert get(None).status_code == 401


def test_only_active_staff_have_a_dashboard(get):
    assert get("gone").status_code == 403


@pytest.mark.parametrize("date", [None, "today", "2026-02-31"])
def test_a_real_date_is_needed(get, date):
    assert get("cook", date).status_code == 400


def test_nothing_to_show_is_empty_and_not_made_up(get):
    data = get("cook").get_json()
    assert (data["to_do"], data["working"], data["my_shifts"], data["notices"]) == ([], [], [], [])


def test_my_shifts_are_the_next_seven_days_and_published(get):
    for date in ("2026-03-02", "2026-03-03", "2026-03-09", "2026-03-10"):
        shift(date=date)
    shift(date="2026-03-05", status="draft")
    shift("barback", date="2026-03-04", area="BAR")
    assert [s["date"] for s in get("cook").get_json()["my_shifts"]] == ["2026-03-03", "2026-03-09"]


def test_working_today_follows_the_roster_rules(get):
    shift()
    shift("barback", area="BAR", start_time="16:00", end_time="23:00")
    shift("other", venue="V2")
    shift("sous", status="draft")
    shift("sous", date="2026-03-04")
    names = lambda who: [w["name"] for w in get(who).get_json()["working"]]  # noqa: E731
    assert names("sous") == ["Cook Test", "Barback Test"]  # the whole venue, earliest first
    assert names("cook") == ["Cook Test"]  # only their work area
    assert get("cook").get_json()["working"][0] == {
        "name": "Cook Test", "work_area": "Kitchen", "start_time": "09:00", "end_time": "17:00", "me": True}


def test_a_day_off_is_not_working(get):
    shift(is_rdo=True, start_time=None, end_time=None)
    data = get("cook").get_json()
    assert data["working"] == [] and data["my_shifts"][0]["is_rdo"] is True


def test_managers_are_told_about_shifts_they_can_fix(get):
    describe("BOH-EMP-201")
    shift(None)
    shift(None, date="2026-03-06", status="draft")  # no cover either way; counted once
    shift(status="draft")
    shift(None, date="2026-03-20")  # too far off
    shift(None, venue="V2")  # not theirs to roster
    assert to_do(get("sous")) == {"open_shifts": 2, "draft_shifts": 1}
    assert to_do(get("cook")) == {"confirm_job_description": 1}


def test_job_descriptions_to_confirm_and_to_write(get):
    assert to_do(get("sous")) == {"write_job_descriptions": 1}  # cooks; not the bar, or their own role
    describe("BOH-EMP-201")
    assert to_do(get("cook")) == {"confirm_job_description": 1}
    assert to_do(get("sous")) == {}


def test_notices_are_the_newest_from_boards_i_can_see(get):
    def note(title, day, **place):
        Note(**{"scope": "venue", "author_id": "L-sous", "author_name": "Sous Test", "company_id": "C1",
                "venue_id": "V1", "title": title, "text": "x" * 400, "created_at": datetime(2026, 3, day), **place}).save()
    for day in range(1, 6):
        note(f"Notice {day}", day)
    note("Bar only", 6, scope="work_area", work_area_id="BAR")
    note("Other venue", 7, venue_id="V2")
    note("Private", 8, scope="personal", author_id="L-sous", venue_id=None)
    notices = get("cook").get_json()["notices"]
    assert [n["title"] for n in notices] == ["Notice 5", "Notice 4", "Notice 3", "Notice 2"]
    assert set(notices[0]) == {"title", "text", "author", "board", "created_at"}
    assert len(notices[0]["text"]) <= 161 and notices[0]["board"] == "Venue V1"
    assert get("barback").get_json()["notices"][0]["title"] == "Bar only"


def test_another_company_with_the_same_venue_ids_shares_nothing(get):
    """Venue and work area ids can match across companies, so the company has to match too."""
    def note(company, title):
        Note(scope="venue", author_id="L-x", author_name="Someone", company_id=company, venue_id="V1", title=title,
             text="", created_at=datetime(2026, 3, 1)).save()
    note("C1", "Ours")
    shift()
    shift(None)
    shift("sous", status="draft")
    describe("BOH-EXE-202")  # the rival's role, described by our company and not by theirs
    rival = get("rival")
    data = rival.get_json()
    assert rival.status_code == 200
    assert to_do(rival) == {"write_job_descriptions": 1}
    assert (data["working"], data["my_shifts"], data["notices"]) == ([], [], [])

    note("C2", "Theirs")
    shift("rival", company="C2")
    shift(None, company="C2")
    shift(None, company="C2", status="draft", date="2026-03-05")
    data = get("rival").get_json()
    assert [n["title"] for n in data["notices"]] == ["Theirs"] and len(data["working"]) == 1
    ours = get("sous")
    assert to_do(ours) == {"open_shifts": 1, "draft_shifts": 1, "write_job_descriptions": 1}
    assert [w["name"] for w in ours.get_json()["working"]] == ["Cook Test"]
    assert [n["title"] for n in ours.get_json()["notices"]] == ["Ours"]


def test_someone_with_no_venue_still_gets_a_dashboard(get):
    data = get("placeless").get_json()
    assert data["working"] is None and data["my_shifts"] == []  # None: they have no roster to see


def test_passwords_and_pay_are_never_sent(get):
    shift()
    page = get("sous").get_data(as_text=True)
    assert "SECRET" not in page and "L-cook" not in page


# ----- The page -----
def test_the_page_has_no_made_up_figures(app):
    page = app.test_client().get("/home").get_data(as_text=True)
    main = page.split("<main")[1].split("</main>")[0]
    for invented in ("$", "%", "Revenue", "Invoice", "Wage", "Inbox"):
        assert invented not in main, invented
    assert "chart.js" not in page.lower() and "feather" not in page


def test_the_page_uses_the_shared_layout_and_is_the_same_at_both_addresses(app):
    source = (ROOT / "templates/home.html").read_text(encoding="utf-8")
    assert source.startswith('{% extends "base/main.html" %}')
    client = app.test_client()
    with client.session_transaction() as session:
        session["user"] = {"payroll_id": "cook", "first_name": "Cook"}
    for path in ("/home", "/auth/dashboard"):
        page = client.get(path).get_data(as_text=True)
        assert 'id="dashboard"' in page and "js/dashboard/dashboard.js" in page


def test_the_old_scripts_are_gone():
    assert not (ROOT / "static/js/home.js").exists() and not (ROOT / "static/js/charts/reporting_metrics.js").exists()


def test_timesheets_to_add_approve_and_correct(get):
    describe("BOH-EMP-201")
    shift(date="2026-03-02")
    assert to_do(get("cook"))["timesheets_to_add"] == 1
    sheet = Timesheet(linking_id="L-cook", company_id="C1", venue_id="V1", work_area_id="KITCHEN", date=datetime(2026, 3, 2),
                      shift_id=str(Shift.objects.get().id), start_time="09:00", end_time="17:00").save()
    assert "timesheets_to_add" not in to_do(get("cook"))
    assert to_do(get("sous"))["timesheets_to_approve"] == 1 and "timesheets_to_approve" not in to_do(get("other"))
    sheet.update(status="returned")
    assert to_do(get("cook"))["timesheets_returned"] == 1
