"""Takings: who sees them, entering them by hand or from a spreadsheet, and linking a till."""
import io
import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from mongoengine import disconnect
from openpyxl import Workbook

from app import create_app
from app.models.takings.takings_models import Takings, TillLink
from app.services.takings import square
from tests.support.database import connect_mock

ROOT = Path(__file__).parents[1]
TODAY = "2026-03-04"  # a Wednesday


def person(payroll_id, role_id, venue="V1", company="C1", **extra):
    return {
        "payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id.title(), "last_name": "Test",
        "role_id": role_id, "company_id": company, "venue_id": venue, "venue_name": venue and f"Venue {venue}", **extra}


STAFF = [
    person("exec", "ADM-EXE-101"), person("finance", "ADM-MGT-101", venue=None), person("manager", "FOH-SRM-303"),
    person("barmanager", "FOH-MGT-303"), person("cook", "BOH-EMP-201"), person("supervisor", "FOH-DPM-301"),
    person("other", "FOH-SRM-303", venue="V2"), person("rival", "ADM-EXE-101", venue="V9", company="C2"),
    person("placeless", "FOH-SRM-303", venue=None), person("gone", "FOH-SRM-303", status="inactive"),
]


@pytest.fixture(scope="module")
def app():
    return create_app("testing")


@pytest.fixture
def call(app, monkeypatch):
    disconnect()
    db = connect_mock("takings_test")["takings_test"]
    db.business_users.insert_many([dict(p) for p in STAFF])
    for name in ("takings", "rostering", "notes", "job_descriptions"):
        monkeypatch.setattr(f"app.services.{name}.{name}_services._get_db", lambda: db)
    for name in square.SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("SQUARE_ENVIRONMENT", raising=False)

    def request(who, method="GET", path="", **kwargs):
        client = app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(f"/api/v1/takings{path}", method=method, **kwargs)

    yield request
    disconnect()


def enter(call, day, amount, who="manager", **extra):
    return call(who, "PUT", f"/days/{day}", json={"amount": amount, **extra})


def see(call, who="manager", today=TODAY, **query):
    return call(who, query_string={"date": today, **query}).get_json()


def upload(call, content, name="takings.csv", who="manager", **form):
    return call(who, "POST", "/spreadsheet", data={"file": (io.BytesIO(content), name), **form},
                content_type="multipart/form-data")


# ----- Who can see and enter -----
@pytest.mark.parametrize("who, status", [
    (None, 401), ("exec", 200), ("finance", 200), ("manager", 200), ("barmanager", 200),
    ("supervisor", 403), ("cook", 403), ("placeless", 403), ("gone", 403)])
def test_only_managers_and_finance_see_takings(call, who, status):
    assert call(who, query_string={"date": TODAY}).status_code == status
    assert enter(call, TODAY, "10", who).status_code == (400 if who == "finance" else status)  # finance picks a venue


def test_managers_stay_at_their_venue_and_executives_cover_the_company(call):
    assert enter(call, TODAY, "100").status_code == 200
    assert enter(call, TODAY, "100", venue_id="V2").status_code == 403
    assert enter(call, TODAY, "250", "exec", venue_id="V2").status_code == 200
    assert see(call, "other")["days"][0]["amount"] == "250.00"
    assert [v["id"] for v in see(call, "exec")["venues"]] == ["V1", "V2"]
    assert [v["id"] for v in see(call, "manager")["venues"]] == ["V1"]


def test_who_leads_one_venue_several_or_all(app, call):
    from app.utils.auth.auth_utils import USERS_COLLECTION
    from app.services.takings import takings_services
    people = takings_services._get_db()[USERS_COLLECTION]
    for role_id in ("BOH-EXE-206", "BOH-EXE-207", "FOH-EXE-307"):
        people.update_one({"payroll_id": "manager"}, {"$set": {"role_id": role_id}})
        seen = see(call, "manager")
        assert [v["id"] for v in seen["venues"]] == ["V1"] and seen["can_link"] is True
        assert call("manager", query_string={"date": TODAY, "venue_id": "V2"}).status_code == 403
    for role_id in ("BOH-EXE-201", "BOH-EXE-202", "BOH-EXE-203"):
        people.update_one({"payroll_id": "manager"}, {"$set": {"role_id": role_id}})
        assert [v["id"] for v in see(call, "manager")["venues"]] == ["V1", "V2"]


def test_a_head_chef_at_two_venues_sees_both_and_no_others(call):
    from app.services.takings import takings_services
    people = takings_services._get_db()["business_users"]
    people.insert_one(person("third", "FOH-SRM-303", venue="V3"))
    people.update_one({"payroll_id": "manager"}, {"$set": {"role_id": "BOH-EXE-207", "other_venue_ids": ["V2", "V9"]}})
    enter(call, TODAY, "250", "exec", venue_id="V2")
    seen = see(call, venue_id="V2")
    assert [v["id"] for v in seen["venues"]] == ["V1", "V2"] and seen["days"][0]["amount"] == "250.00"
    assert see(call)["venue_id"] == "V1"  # their own comes first
    for venue in ("V3", "V9"):  # V9 is another company's
        assert call("manager", query_string={"date": TODAY, "venue_id": venue}).status_code == 403


def test_another_company_never_sees_or_changes_them(call):
    enter(call, TODAY, "100")
    assert see(call, "rival")["days"] == []
    assert call("rival", query_string={"date": TODAY, "venue_id": "V1"}).status_code == 403
    assert enter(call, TODAY, "1", "rival", venue_id="V1").status_code == 403
    assert call("rival", "DELETE", f"/days/{TODAY}", query_string={"venue_id": "V1"}).status_code == 403
    assert see(call)["days"][0]["amount"] == "100.00"


# ----- By hand -----
def test_a_day_is_entered_corrected_and_removed(call):
    enter(call, TODAY, "$1,234.50")
    enter(call, TODAY, 1300.1, "barmanager")
    assert see(call)["days"] == [{"date": TODAY, "amount": "1300.10", "food": None, "drinks": None, "source": "hand", "by": "Barmanager Test", "complete": True}]
    assert Takings.objects.count() == 1
    assert call("manager", "DELETE", f"/days/{TODAY}").status_code == 200
    assert see(call)["days"] == []
    assert call("manager", "DELETE", f"/days/{TODAY}").status_code == 404


def test_a_day_can_be_split_into_food_and_drinks(call):
    day = lambda: {k: see(call)["days"][0][k] for k in ("amount", "food", "drinks")}  # noqa: E731
    assert enter(call, TODAY, "1000", food="600", drinks="250").status_code == 200  # and $150 of room hire
    assert day() == {"amount": "1000.00", "food": "600.00", "drinks": "250.00"}
    assert enter(call, TODAY, "", food="600", drinks="0").status_code == 200  # the total is worked out
    assert day() == {"amount": "600.00", "food": "600.00", "drinks": "0.00"}
    for food, drinks in (("600", ""), ("", "5"), ("600", "401"), ("lots", "1"), ("-1", "1")):
        assert enter(call, TODAY, "1000", food=food, drinks=drinks).status_code == 400
    enter(call, TODAY, "900")
    assert day() == {"amount": "900.00", "food": None, "drinks": None}


@pytest.mark.parametrize("amount", ["", None, "lots", "-5", "1.005", "NaN", "Infinity", "99999999999", [], True])
def test_amounts_have_to_be_money(call, amount):
    assert enter(call, TODAY, amount).status_code == 400


def test_days_have_to_be_real_and_not_in_the_future(call):
    for day in ("2026-02-30", "yesterday", "1999-01-01", (datetime.now(UTC) + timedelta(days=3)).strftime("%Y-%m-%d")):
        assert enter(call, day, "5").status_code == 400


# ----- Figures -----
def test_the_week_is_compared_only_with_the_same_days_last_week(call):
    for day, amount in (("2026-03-02", "100"), ("2026-03-03", "200"), ("2026-02-23", "80"), ("2026-02-24", "150"), ("2026-02-28", "999")):
        enter(call, day, amount)
    data = see(call)
    assert data["latest"] == {"date": "2026-03-03", "amount": "200.00", "week_before": "150.00"}
    assert data["week"] == {"total": "300.00", "days": 2, "week_before": "230.00"}


def test_there_is_no_comparison_when_last_week_has_a_gap(call):
    for day in ("2026-03-02", "2026-03-03", "2026-02-24"):
        enter(call, day, "100")
    assert see(call)["week"] == {"total": "200.00", "days": 2, "week_before": None}


def test_nothing_entered_is_empty_and_not_zero(call):
    data = see(call)
    assert (data["days"], data["latest"], data["week"]) == ([], None, None)


# ----- Spreadsheets -----
SHEET = b"Date,Covers,Takings,Notes\n01/03/2026,80,\"$1,200.50\",Busy\nMon 2/3/26,40,600,\n3 March 2026,45,,Shut\nTotal,165,1800.50,\n"


def test_a_spreadsheet_is_checked_before_anything_is_saved(call):
    enter(call, "2026-03-01", "1000")
    data = upload(call, SHEET).get_json()
    assert (data["columns"], data["date_column"], data["amount_column"]) == (["Date", "Covers", "Takings", "Notes"], 0, 2)
    assert data["days"] == [{"date": "2026-03-01", "amount": "1200.50", "food": None, "drinks": None, "was": "1000.00", "lines": 1},
                            {"date": "2026-03-02", "amount": "600.00", "food": None, "drinks": None, "was": None, "lines": 1}]
    assert [s["row"] for s in data["skipped"]] == [4, 5] and data["saved"] is False
    assert len(see(call)["days"]) == 1

    assert upload(call, SHEET, save="1").get_json()["saved"] is True
    assert [(d["date"], d["amount"], d["source"]) for d in see(call)["days"]] == [
        ("2026-03-02", "600.00", "spreadsheet"), ("2026-03-01", "1200.50", "spreadsheet")]
    assert Takings.objects.count() == 2


def test_excel_files_work_and_lines_for_one_day_are_added_up(call):
    book = Workbook()
    for row in (["The Anchor takings"], [], ["Day", "Card", "Cash"], [date(2026, 3, 1), 100.10, 50],
                [datetime(2026, 3, 1), 200.2, 25], [date(2026, 3, 2), 300.0000000001, 10]):
        book.active.append(row)
    out = io.BytesIO()
    book.save(out)
    data = upload(call, out.getvalue(), "t.xlsx").get_json()
    assert data["amount_column"] is None and data["days"] == []  # two money columns, so it asks
    data = upload(call, out.getvalue(), "t.xlsx", amount_column="1").get_json()
    assert [(d["amount"], d["lines"]) for d in data["days"]] == [("300.30", 2), ("300.00", 1)]


SPLIT = (b"Date,Food,Beer,Wine,Coffee,Food cost %,Total sales\n01/03/2026,500,100,50,50,30,800\n"
         b"02/03/2026,400,100,,,31,500\n03/03/2026,,,,,,300\n04/03/2026,400,200,0,0,30,500\n")


def test_a_spreadsheet_can_split_each_day(call):
    data = upload(call, SPLIT, save="1").get_json()
    assert (data["amount_column"], data["food_columns"], data["drinks_columns"]) == (6, [1], [2, 3, 4])
    split = {d["date"]: (d["amount"], d["food"], d["drinks"]) for d in see(call)["days"]}
    assert split == {"2026-03-01": ("800.00", "500.00", "200.00"), "2026-03-02": ("500.00", "400.00", "100.00"),
                     "2026-03-03": ("300.00", None, None)}
    assert [s["row"] for s in data["skipped"]] == [5]  # more food and drinks than takings

    data = upload(call, SPLIT, drinks_columns="2").get_json()
    assert data["days"][0]["drinks"] == "100.00"
    data = upload(call, SPLIT, food_columns="none").get_json()
    assert {d["food"] for d in data["days"]} == {None}
    for wrong in ({"food_columns": "2"}, {"food_columns": "99"}, {"food_columns": "x"}, {"date_column": "split"}):
        assert upload(call, SPLIT, **wrong).status_code == 400, wrong


def test_food_and_drinks_are_added_up_when_there_is_no_total(call):
    data = upload(call, b"Date,Food,Drinks\n01/03/2026,500,100\n01/03/2026,10,5\n02/03/2026,,\n").get_json()
    assert data["amount_column"] == "split"
    assert [(d["amount"], d["food"], d["drinks"]) for d in data["days"]] == [("615.00", "510.00", "105.00")]


@pytest.mark.parametrize("content, name", [
    (b"", "a.csv"), (b"hello", "a.csv"), (b"PK\x03\x04junk", "a.xlsx"), (b"\xd0\xcf\x11\xe0", "a.xls"),
    (b"Date,Takings\n03/25/2026,5\n03/02/2026,6\n", "us.csv")])
def test_files_that_cannot_be_read_say_so(call, content, name):
    response = upload(call, content, name)
    assert response.status_code == 400 and response.get_json()["error"]


def test_a_small_file_that_unpacks_to_a_huge_one_is_refused(call):
    import zipfile
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as bomb:
        bomb.writestr("xl/workbook.xml", b"0" * 60_000_000)
    assert upload(call, out.getvalue(), "bomb.xlsx").status_code == 400


def test_columns_must_exist_and_the_venue_must_be_yours(call):
    assert upload(call, SHEET, amount_column="9").status_code == 400
    assert upload(call, SHEET, amount_column="x").status_code == 400
    assert upload(call, SHEET, save="1", venue_id="V2").status_code == 403
    assert upload(call, SHEET, save="1", who="cook").status_code == 403
    assert Takings.objects.count() == 0


# ----- Linking a till -----
def order(closed, total, tip=0, **extra):
    money = lambda cents: {"amount": cents, "currency": "AUD"}  # noqa: E731
    return {"closed_at": closed, "state": "COMPLETED", "total_money": money(total), "total_tip_money": money(tip),
            "net_amounts": {"total_money": money(total), "tip_money": money(tip)}, **extra}


class FakeSquare:
    """Stands in for Square's servers."""

    def __init__(self):
        self.sent, self.orders, self.status = [], [], 200
        self.locations = [{"id": "LOC1", "name": "The Anchor", "timezone": "Australia/Sydney", "currency": "AUD", "status": "ACTIVE"}]

    def __call__(self, method, url, headers=None, json=None, **kwargs):
        assert kwargs["timeout"]
        path = url.split(".com", 1)[1]
        self.sent.append((path, json, headers))
        answer = {
            "/oauth2/token": {"access_token": "ACCESS", "refresh_token": "REFRESH", "merchant_id": "M1",
                              "expires_at": (datetime.now(UTC) + timedelta(days=30)).isoformat()},
            "/v2/locations": {"locations": self.locations}, "/oauth2/revoke": {"success": True},
        }.get(path)
        if answer is None:
            cursor = (json or {}).get("cursor")
            half = len(self.orders) // 2
            answer = {"orders": self.orders[half:]} if cursor else {"orders": self.orders[:half], "cursor": "NEXT"}

        class Response:
            status_code = self.status
            ok = self.status < 400
            json = staticmethod(lambda: answer)
        return Response


@pytest.fixture
def till(call, monkeypatch):
    fake = FakeSquare()
    monkeypatch.setenv("SQUARE_APPLICATION_ID", "APP")
    monkeypatch.setenv("SQUARE_APPLICATION_SECRET", "APPSECRET")
    monkeypatch.setenv("TILL_TOKEN_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(square.requests, "request", fake)
    monkeypatch.setattr(square, "_now", lambda: datetime(2026, 3, 4, 2, tzinfo=UTC))  # 1 pm on the 4th in Sydney
    return fake


def link(call, who="manager"):
    url = call(who, "POST", "/till/start", json={"till": "square"}).get_json()["url"]
    return call(who, "POST", "/till/finish", json={"code": "CODE", "state": re.search(r"state=([^&]+)", url)[1]})


def update(call, who="manager"):
    for _ in range(10):
        data = call(who, "POST", "/till/update", json={}).get_json()
        if not data.get("more"):
            return data
    raise AssertionError("never finished")


def test_square_is_only_offered_once_it_is_set_up(call):
    assert see(call)["tills"] == [{"id": "square", "name": "Square", "ready": False}]
    assert call("manager", "POST", "/till/start", json={"till": "square"}).status_code == 503


def test_linking_keeps_the_keys_encrypted_and_never_shows_them(call, till):
    response = link(call)
    assert response.status_code == 200
    stored = str(TillLink._get_collection().find_one())
    for secret in ("ACCESS", "REFRESH", "APPSECRET"):
        assert secret not in stored and secret not in response.get_data(as_text=True) + str(see(call))
    linked = see(call)["till"]
    assert (linked["name"], linked["location_id"], linked["location_name"]) == ("Square", "LOC1", "The Anchor")


def test_only_the_person_who_started_can_finish_linking(call, till):
    url = call("manager", "POST", "/till/start", json={"till": "square"}).get_json()["url"]
    state = re.search(r"state=([^&]+)", url)[1]
    assert "scope=ORDERS_READ+MERCHANT_PROFILE_READ" in url and "APPSECRET" not in url
    assert call("other", "POST", "/till/finish", json={"code": "CODE", "state": state}).status_code == 400
    assert call("manager", "POST", "/till/finish", json={"code": "CODE", "state": "made-up"}).status_code == 400
    assert TillLink.objects.count() == 0


def test_linking_needs_senior_management(call, till):
    assert call("barmanager", "POST", "/till/start", json={"till": "square"}).status_code == 403
    link(call)
    assert call("barmanager", "DELETE", "/till").status_code == 403
    assert see(call, "barmanager")["can_link"] is False and see(call)["can_link"] is True


def test_till_days_follow_the_venues_clock_and_leave_out_tips_and_refunds(call, till):
    link(call)
    till.orders = [
        order("2026-03-02T12:59:59Z", 5000, 500),  # 11:59 pm on the 2nd in Sydney
        order("2026-03-02T13:00:00Z", 2000),       # midnight, so the 3rd
        {"closed_at": "2026-03-03T01:00:00Z", "state": "COMPLETED",
         "return_amounts": {"total_money": {"amount": 300}, "tip_money": {"amount": 0}}},
        order("2026-03-04T01:00:00Z", 900),
    ]
    assert update(call)["more"] is False
    data = see(call)
    assert [(d["date"], d["amount"], d["source"], d["complete"]) for d in data["days"]] == [
        ("2026-03-04", "9.00", "square", False), ("2026-03-03", "17.00", "square", True), ("2026-03-02", "45.00", "square", True)]
    # Today isn't over, so it isn't compared with a whole day
    assert data["latest"]["date"] == "2026-03-03" and data["week"]["total"] == "62.00" and data["so_far"] == "9.00"
    searches = [body for path, body, _ in till.sent if path == "/v2/orders/search"]
    assert searches[0]["location_ids"] == ["LOC1"] and any("cursor" in s for s in searches)


def test_the_till_never_replaces_a_day_someone_entered(call, till):
    enter(call, "2026-03-03", "777")
    link(call)
    till.orders = [order("2026-03-03T01:00:00Z", 2000), order("2026-03-03T02:00:00Z", 2000)]
    update(call)
    assert see(call)["days"][0]["amount"] == "777.00"
    call("manager", "DELETE", "/days/2026-03-03")
    update(call)
    assert see(call)["days"][0]["amount"] == "40.00"


def test_choosing_a_location_when_there_are_several(call, till):
    till.locations = till.locations + [{**till.locations[0], "id": "LOC2", "name": "The Wharf"}]
    link(call)
    assert see(call)["till"]["location_id"] == "" and len(see(call)["till"]["locations"]) == 2
    assert call("manager", "POST", "/till/update", json={}).status_code == 400
    assert call("manager", "PUT", "/till", json={"location_id": "NOPE"}).status_code == 400
    assert call("manager", "PUT", "/till", json={"location_id": "LOC2"}).status_code == 200
    assert see(call)["till"]["location_name"] == "The Wharf"


def test_when_square_says_no_the_page_says_why_and_keeps_the_figures(call, till):
    link(call)
    enter(call, "2026-03-03", "50")
    till.status = 401
    response = call("manager", "POST", "/till/update", json={})
    assert response.status_code == 502 and "link" in response.get_json()["error"].lower()
    data = see(call)
    assert data["till"]["problem"] and data["days"][0]["amount"] == "50.00"


def test_unlinking_ends_access_and_keeps_past_days(call, till):
    link(call)
    till.orders = [order("2026-03-03T01:00:00Z", 2000)]
    update(call)
    assert call("manager", "DELETE", "/till").status_code == 200
    assert till.sent[-1][0] == "/oauth2/revoke"
    data = see(call)
    assert data["till"] is None and len(data["days"]) == 1 and TillLink.objects.count() == 0


def test_coming_back_from_square_keeps_you_signed_in(app):
    """Sign-in cookies aren't sent on the way back from another site, so this page must work without them and not replace them."""
    response = app.test_client().get('/takings/linked?code=A"><script>&state=S')
    page = response.get_data(as_text=True)
    assert response.status_code == 200 and "Set-Cookie" not in response.headers
    assert 'http-equiv="refresh"' in page and "/takings?" in page and '"><script>' not in page


# ----- The page and the dashboard -----
def test_the_dashboard_shows_takings_only_to_people_allowed(app, call):
    enter(call, "2026-03-03", "100")

    def dashboard(who):
        client = app.test_client()
        with client.session_transaction() as session:
            session["user"] = {"payroll_id": who}
        response = client.get("/api/v1/dashboard", query_string={"date": TODAY})
        assert response.status_code == 200
        return response.get_json()["takings"]

    assert dashboard("manager")["latest"]["amount"] == "100.00"
    assert dashboard("manager")["venue_name"] == "Venue V1"
    assert dashboard("cook") is None and dashboard("other")["latest"] is None


def test_the_page_opens(app):
    assert app.test_client().get("/takings").status_code == 200
