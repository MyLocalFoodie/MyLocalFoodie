"""Costs against target: who sees them, entering and importing them, and comparing them with takings."""
import io
from datetime import UTC, date, datetime, timedelta

import pytest
from mongoengine import disconnect
from openpyxl import Workbook

from app import create_app
from app.models.costs.costs_models import Cost, CostTargets
from app.models.takings.takings_models import Takings
from tests.support.database import connect_mock
from tests.test_takings import STAFF, person

TODAY = "2026-03-04"  # a Wednesday
MONDAY = datetime(2026, 2, 23)  # the last finished week


# "manager" and "other" run their whole venues here, and the rest look after one part
LEADERS = {"manager": "FOH-EXE-307", "other": "FOH-EXE-307"}
STAFF = [{**p, "role_id": LEADERS.get(p["payroll_id"], p["role_id"])} for p in STAFF]
KITCHEN = [person("headchef", "BOH-EXE-207"), person("seniorsous", "BOH-SRM-201"), person("sous", "BOH-SRM-202"),
           person("juniorsous", "BOH-MGT-201"), person("chefdepartie", "BOH-DPM-201"),
           person("groupchef", "BOH-EXE-201"), person("restaurantmanager", "FOH-SRM-303")]


@pytest.fixture(scope="module")
def app():
    return create_app("testing")


@pytest.fixture
def call(app, monkeypatch):
    disconnect()
    db = connect_mock("costs_test")["costs_test"]
    db.business_users.insert_many([dict(p) for p in STAFF + KITCHEN])
    for name in ("takings", "rostering", "notes", "job_descriptions"):
        monkeypatch.setattr(f"app.services.{name}.{name}_services._get_db", lambda: db)

    def request(who, method="GET", path="", base="/api/v1/costs", **kwargs):
        client = app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(f"{base}{path}", method=method, **kwargs)

    yield request
    disconnect()


def enter(call, amount="100", who="manager", **changes):
    return call(who, "POST", "/entries", json={"type": "food", "area": "BOH", "date": "2026-02-25", "amount": amount, **changes})


def see(call, who="manager", **query):
    return call(who, query_string={"date": TODAY, **query}).get_json()


def upload(call, content, name="costs.csv", who="manager", **form):
    return call(who, "POST", "/spreadsheet", data={"file": (io.BytesIO(content), name), **form},
                content_type="multipart/form-data")


def take(dollars=1100, days=7, start=MONDAY, venue="V1", company="C1", split=True, **extra):
    """Each day sells this much food, half as much in drinks, and room hire besides."""
    if split:
        extra.update(food_cents=dollars * 100, drinks_cents=dollars * 50)
    for n in range(days):
        Takings(company_id=company, venue_id=venue, date=start + timedelta(days=n), cents=dollars * 200, source="hand", **extra).save()


def set_targets(call, who="manager", venue_id=None, **targets):
    return call(who, "PUT", "/targets", json={"targets": targets, "venue_id": venue_id})


def latest(call, type_="food", **query):
    return next(c for c in see(call, **query)["latest"]["costs"] if c["type"] == type_)


# ----- Who can see and change them -----
@pytest.mark.parametrize("who, status", [
    (None, 401), ("exec", 200), ("finance", 200), ("manager", 200), ("barmanager", 200),
    ("supervisor", 403), ("cook", 403), ("placeless", 403), ("gone", 403)])
def test_only_managers_and_finance_see_and_enter_costs(call, who, status):
    assert call(who, query_string={"date": TODAY}).status_code == status
    assert enter(call, who=who, type="drinks").status_code == (400 if who == "finance" else status)  # finance picks a venue


def test_costs_stay_at_their_venue_and_company(call):
    mine = enter(call).get_json()["id"]
    for who in ("other", "rival"):
        assert see(call, who)["costs"] == []
        assert call(who, query_string={"date": TODAY, "venue_id": "V1"}).status_code == 403
        assert enter(call, who=who, venue_id="V1").status_code == 403
        assert call(who, "PUT", f"/entries/{mine}", json={"type": "food", "date": TODAY, "amount": 1}).status_code == 404
        assert call(who, "DELETE", f"/entries/{mine}").status_code == 404
        assert set_targets(call, who, venue_id="V1", food=1).status_code == 403
        assert upload(call, LIST, who=who, venue_id="V1", save="1").status_code == 403
    assert enter(call, who="exec", venue_id="V2").status_code == 200
    assert len(see(call)["costs"]) == 1 and Cost.objects.get(id=mine).cents == 10000


def test_only_senior_management_and_finance_set_targets(call):
    assert set_targets(call, "barmanager", food=30).status_code == 403
    assert see(call, "barmanager")["target_lines"] == []
    assert set_targets(call, "exec", venue_id="V2", food=28).status_code == 200
    assert see(call)["targets"] == {} and see(call, "other")["targets"] == {"food": 28.0}


def test_wages_are_only_for_senior_management_and_finance(call):
    take()
    set_targets(call, food=30, wages_BOH=32)
    enter(call)
    wages = enter(call, "900", type="wages", days=7, date="2026-03-01").get_json()["id"]
    assert latest(call, "wages")["amount"] == "900.00"
    assert {c["type"] for c in see(call, "finance", venue_id="V1")["costs"]} == {"food", "wages"}

    seen = see(call, "juniorsous")
    assert "wages" not in str(seen).lower() and seen["costs_count"] == 1 and seen["targets"] == {"food": 30.0}
    assert "wages" not in str(call("juniorsous", base="/api/v1/dashboard", query_string={"date": TODAY}).get_json()["costs"]).lower()
    change = {"type": "food", "date": "2026-02-25", "amount": "1"}
    assert call("juniorsous", "PUT", f"/entries/{wages}", json=change).status_code == 404
    assert call("juniorsous", "DELETE", f"/entries/{wages}").status_code == 404
    assert enter(call, who="juniorsous", type="wages").status_code == 403
    assert Cost.objects.get(id=wages).cents == 90000


@pytest.mark.parametrize("who, status", [
    ("headchef", 200), ("seniorsous", 200), ("sous", 200), ("juniorsous", 403), ("chefdepartie", 403)])
def test_in_a_kitchen_wages_start_at_sous_chef(call, who, status):
    assert enter(call, who=who, type="wages").status_code == status
    if status == 200:
        assert [c["type"] for c in see(call, who)["costs"]] == ["wages"]
    else:
        enter(call, type="wages")
        assert "wages" not in str(call(who, query_string={"date": TODAY}).get_json()).lower()


def test_wages_in_a_spreadsheet_are_left_out_for_other_managers(call):
    content = b"Date,Type,Amount\n23/02/2026,Food,100\n24/02/2026,Kitchen wages,900\n"
    found = upload(call, content, who="juniorsous").get_json()
    assert (found["count"], found["left_out"], [t["key"] for t in found["totals"]]) == (1, 1, ["food"])
    assert upload(call, content, who="juniorsous", save="1").get_json()["count"] == 1
    assert [c.type for c in Cost.objects] == ["food"]
    assert upload(call, content, who="juniorsous", type="wages").status_code == 403

    saved = upload(call, content, save="1").get_json()  # the food is already there, so this adds the wages
    assert (saved["count"], saved["left_out"]) == (1, 0)
    assert call("juniorsous", "DELETE", f"/imports/{saved['import_id']}").status_code == 403
    assert Cost.objects(type="wages").count() == 1


# ----- Work areas -----
def test_food_is_the_kitchens_and_drinks_are_front_of_houses(call):
    assert enter(call, area="FOH").get_json()["area"] == "BOH"
    assert enter(call, type="drinks", area="BOH").get_json()["area"] == "FOH"
    assert enter(call, type="wages", area="").status_code == 400
    assert enter(call, type="wages", area="XYZ").status_code == 400


def test_each_side_only_sees_enters_and_imports_its_own(call):
    take()
    for type_, area in (("food", ""), ("drinks", ""), ("wages", "BOH"), ("wages", "FOH"), ("other", "BOH"), ("other", "FOH")):
        assert enter(call, type=type_, area=area).status_code == 200
    lines = lambda who: {c["key"] for c in see(call, who)["latest"]["costs"]}  # noqa: E731
    assert lines("sous") == lines("headchef") == {"food", "wages_BOH", "other_BOH"}
    assert lines("juniorsous") == {"food", "other_BOH"}
    assert lines("restaurantmanager") == {"drinks", "wages_FOH", "other_FOH"}
    assert lines("barmanager") == {"drinks", "other_FOH"}
    assert lines("manager") == lines("sous") | lines("restaurantmanager")
    assert {c["area"] for c in see(call, "sous")["costs"]} == {"BOH"} and see(call, "sous")["costs_count"] == 3

    assert enter(call, who="restaurantmanager").status_code == 403
    assert enter(call, who="sous", type="wages", area="FOH").status_code == 400
    assert enter(call, who="sous", type="wages", area="").get_json()["area"] == "BOH"
    drinks = Cost.objects.get(type="drinks")
    assert call("sous", "DELETE", f"/entries/{drinks.id}").status_code == 404

    found = upload(call, LIST, who="restaurantmanager").get_json()
    assert ([t["key"] for t in found["totals"]], found["left_out"]) == (["drinks"], 3)
    whole = upload(call, LIST, save="1").get_json()["import_id"]
    assert call("sous", "DELETE", f"/imports/{whole}").status_code == 403


def test_a_group_chef_sees_the_kitchen_at_every_venue(call):
    enter(call, who="other")
    enter(call, who="other", type="drinks")
    assert [c["type"] for c in see(call, "groupchef", venue_id="V2")["costs"]] == ["food"]
    assert call("headchef", query_string={"date": TODAY, "venue_id": "V2"}).status_code == 403


def test_each_side_sets_its_own_targets_without_touching_the_others(call):
    assert set_targets(call, "sous", food=30, wages_BOH=15).status_code == 200
    assert set_targets(call, "restaurantmanager", drinks=8).status_code == 200
    assert set_targets(call, "restaurantmanager", food=1).status_code == 403
    assert set_targets(call, "sous", wages_FOH=1).status_code == 403
    assert set_targets(call, "manager", **{"food.x": 1}).status_code == 403
    assert see(call)["targets"] == {"food": 30.0, "wages_BOH": 15.0, "drinks": 8.0}
    assert see(call, "restaurantmanager")["targets"] == {"drinks": 8.0}


def test_guest_services_and_administration_show_once_used(call):
    take()
    enter(call)
    assert {c["area"] for c in see(call)["latest"]["costs"]} == {"BOH", "FOH"}
    enter(call, type="wages", area="ADM")
    assert {c["area"] for c in see(call)["latest"]["costs"]} == {"BOH", "FOH", "ADM"}


def test_costs_from_before_the_split_are_kept_for_whoever_runs_the_venue(call):
    take()
    Cost.objects.insert([Cost(company_id="C1", venue_id="V1", type=t, date=MONDAY, cents=5000, source="hand") for t in ("food", "wages")])
    Cost.objects.update(__raw__={"$unset": {"area": ""}})
    assert {c["key"] for c in see(call)["latest"]["costs"] if c["amount"]} == {"food", "wages_"}
    old = next(c for c in see(call)["costs"] if c["type"] == "wages")
    assert old["name"] == "Wages with no work area"
    assert {c["type"] for c in see(call, "sous")["costs"]} == {"food"}
    fixed = call("manager", "PUT", f"/entries/{old['id']}", json={"type": "wages", "area": "FOH", "date": "2026-02-23", "amount": "50"})
    assert fixed.get_json()["name"] == "Front of house wages"


def test_a_spreadsheet_says_which_work_area_or_it_asks(call):
    plain = b"Date,Type,Amount\n24/02/2026,Wages,900\n"
    data = upload(call, plain).get_json()
    assert (data["count"], data["needs_area"]) == (0, 1)
    assert upload(call, plain, save="1").status_code == 400
    assert [line["name"] for line in upload(call, plain, area="FOH").get_json()["lines"]] == ["Front of house wages"]
    assert [line["name"] for line in upload(call, plain, who="sous").get_json()["lines"]] == ["Kitchen wages"]

    listed = b"Date,Type,Department,Amount\n24/02/2026,Wages,Bar,900\n24/02/2026,Wages,Kitchen,900\n24/02/2026,Food,Bar,5\n"
    data = upload(call, listed, save="1").get_json()
    assert data["area"] == "column:2" and {t["key"] for t in data["totals"]} == {"food", "wages_BOH", "wages_FOH"}
    assert upload(call, listed).get_json()["already_entered"] == 3

    columns = b"Date,Kitchen wages,Bar wages,Floor wages\n25/02/2026,100,20,30\n"
    assert {t["key"]: t["amount"] for t in upload(call, columns).get_json()["totals"]} == {"wages_BOH": "100.00", "wages_FOH": "50.00"}


# ----- By hand -----
def test_a_cost_is_entered_changed_and_removed(call):
    saved = enter(call, "$1,234.50", note="  Greengrocer ").get_json()
    assert (saved["amount"], saved["note"], saved["by"], saved["days"]) == ("1234.50", "Greengrocer", "Manager Test", 1)
    enter(call, "1234.50", note="Greengrocer")  # two alike by hand are two costs
    path = f"/entries/{saved['id']}"
    changed = {"type": "drinks", "date": "2026-02-26", "amount": "-20"}  # a credit
    assert call("manager", "PUT", path, json=changed).get_json()["amount"] == "-20.00"
    assert [(c["type"], c["amount"]) for c in see(call)["costs"]] == [("drinks", "-20.00"), ("food", "1234.50")]
    assert call("manager", "DELETE", path).status_code == 200
    assert call("manager", "DELETE", path).status_code == 404
    assert len(see(call)["costs"]) == 1


@pytest.mark.parametrize("bad", [
    {"amount": ""}, {"amount": None}, {"amount": "0"}, {"amount": "1.005"}, {"amount": "NaN"}, {"type": "rent"}, {"type": []},
    {"days": 3}, {"days": True}, {"days": []}, {"date": "2026-02-30"}, {"date": None}, {"note": "x" * 101}, {"note": 5},
    {"date": (datetime.now(UTC) + timedelta(days=3)).strftime("%Y-%m-%d")}])
def test_details_have_to_make_sense(call, bad):
    assert enter(call, **bad).status_code == 400
    assert Cost.objects.count() == 0


def test_an_id_that_is_not_real_is_not_found(call):
    assert call("manager", "DELETE", "/entries/nope").status_code == 404


# ----- Against takings -----
def test_costs_are_a_share_of_takings_without_gst(call):
    take(1100)  # $7,700 of food with GST, so $7,000 without
    enter(call, "2170")
    set_targets(call, food="30")
    week = see(call)["latest"]
    assert (week["start"], week["end"], week["takings"], week["takings_days"]) == ("2026-02-23", "2026-03-01", "14000.00", 7)
    assert latest(call) == {"key": "food", "type": "food", "area": "BOH", "area_name": "Kitchen", "name": "Food",
                            "amount": "2170.00", "percent": 31.0, "target": 30.0,
                            "over": 1.0, "over_amount": "70.00"}


def test_each_side_is_a_share_of_what_it_sells(call):
    take(1100)  # without GST: $7,000 of food, $3,500 of drinks and $14,000 in all
    for type_, area in (("food", "BOH"), ("wages", "BOH"), ("drinks", "FOH"), ("wages", "FOH"), ("wages", "ADM")):
        enter(call, "700", type=type_, area=area)
    shares = {c["key"]: c["percent"] for c in see(call)["latest"]["costs"] if c["amount"]}
    assert shares == {"food": 10.0, "wages_BOH": 10.0, "drinks": 20.0, "wages_FOH": 20.0, "wages_ADM": 5.0}
    sales = see(call)["latest"]["sales"]
    assert sales["BOH"] == {"name": "food sales", "days": 7, "unsplit": 0, "amount": "7000.00"}
    assert sales["FOH"]["amount"] == "3500.00"
    assert set(see(call, "sous")["latest"]["sales"]) == {"BOH", ""}


def test_a_week_that_is_not_fully_split_is_never_judged(call):
    take(1100, 7, split=False)
    enter(call, "700")
    set_targets(call, food=30)
    data = see(call)
    assert (data["latest"], data["needs_split"]) == (None, True)
    Takings.objects(date__lt=MONDAY + timedelta(days=5)).update(food_cents=110000, drinks_cents=0)
    data = see(call)
    assert (data["latest"], data["needs_split"]) == (None, True)
    assert next(w for w in data["weeks"] if w["start"] == "2026-02-23")["sales"]["BOH"]["unsplit"] == 2
    Takings.objects.update(food_cents=110000, drinks_cents=0)
    assert latest(call)["percent"] == 10.0 and see(call)["needs_split"] is False
    enter(call, "50", type="drinks")
    assert latest(call, "drinks")["percent"] is None  # no drinks were sold, so there's no share


def test_under_target_is_below_zero(call):
    take(1100)
    enter(call, "1400")
    set_targets(call, food=30)
    assert (latest(call)["over"], latest(call)["over_amount"]) == (-10.0, "-700.00")


def test_what_is_not_known_is_empty_and_not_zero(call):
    assert see(call)["latest"] is None
    enter(call, "500")
    assert see(call)["latest"] is None  # nothing to compare it with
    take(1100)
    assert latest(call)["percent"] == 7.1 and latest(call)["over"] is None  # no target
    assert (latest(call, "wages")["amount"], latest(call, "wages")["percent"]) == (None, None)


def test_a_wage_run_is_spread_over_the_days_it_covers(call):
    take(1100, 14, MONDAY - timedelta(days=7))
    enter(call, "2800", type="wages", date="2026-03-01", days=14)
    enter(call, "700", type="wages", date="2026-03-02", days=7)  # six of its days were last week
    weeks = {w["start"]: next(c for c in w["costs"] if c["type"] == "wages") for w in see(call)["weeks"]}
    assert weeks["2026-02-16"]["amount"] == "1400.00"
    assert weeks["2026-02-23"]["amount"] == "2000.00"
    assert weeks["2026-03-02"]["amount"] == "100.00"


def test_this_week_is_shown_but_not_judged(call):
    take(1100, 2, datetime(2026, 3, 2))
    enter(call, "500", date="2026-03-03")
    data = see(call)
    assert data["latest"] is None
    assert (data["weeks"][0]["finished"], data["weeks"][0]["takings_days"]) == (False, 2)


def test_half_read_days_and_gaps_are_counted(call):
    take(1100, 5)
    take(50, 1, MONDAY + timedelta(days=5), complete=False)
    enter(call)
    assert see(call)["latest"]["takings_days"] == 5


def test_takings_from_elsewhere_are_never_used(call):
    take(9999, venue="V2")
    take(9999, company="C2")
    enter(call)
    assert see(call)["latest"] is None


@pytest.mark.parametrize("target", ["0", "-1", "100.1", "30.55", "lots", "NaN", True, []])
def test_targets_have_to_be_a_share(call, target):
    assert set_targets(call, food=target).status_code == 400


def test_targets_can_be_taken_away(call):
    set_targets(call, food="30.5%", wages_BOH=33)
    assert see(call)["targets"] == {"food": 30.5, "wages_BOH": 33.0}
    set_targets(call, food="", wages_BOH=32)
    assert see(call)["targets"] == {"wages_BOH": 32.0} and CostTargets.objects.count() == 1


# ----- Spreadsheets -----
LIST = (b"Date,Supplier,Category,Net,GST\n23/02/2026,Greens,Food,100.50,0\n24/02/2026,Cellar,Liquor,\"$1,200\",120\n"
        b"25/02/2026,Greens,Food,(20.00),0\n26/02/2026,Crew,Kitchen wages,900,0\n27/02/2026,Who,Mystery,5,0\n,Total,,2185.5,120\n")


def test_a_list_of_invoices_is_checked_before_anything_is_saved(call):
    data = upload(call, LIST).get_json()
    assert (data["date_column"], data["type"], data["amount_column"], data["note_column"]) == (0, "column:2", 3, 1)
    assert [(line["type"], line["amount"], line["note"]) for line in data["lines"]] == [
        ("food", "100.50", "Greens"), ("drinks", "1200.00", "Cellar"), ("food", "-20.00", "Greens"), ("wages", "900.00", "Crew")]
    assert [s["row"] for s in data["skipped"]] == [6, 7] and "Mystery" in data["skipped"][0]["why"]
    assert [(t["key"], t["amount"]) for t in data["totals"]] == [("food", "80.50"), ("wages_BOH", "900.00"), ("drinks", "1200.00")]
    assert Cost.objects.count() == 0
    assert upload(call, LIST, save="1").get_json()["count"] == 4
    assert Cost.objects.count() == 4


def test_the_same_lines_are_never_added_twice(call):
    twice = b"Date,Supplier,Food\n23/02/2026,Greens,50\n23/02/2026,Greens,50\n"
    assert upload(call, twice, save="1").get_json()["count"] == 2  # two alike in one file are two costs
    again = upload(call, twice + b"24/02/2026,Greens,70\n").get_json()
    assert (again["count"], again["already_entered"]) == (1, 2)
    assert upload(call, twice, save="1").status_code == 400
    assert Cost.objects.count() == 2


def test_an_import_can_be_undone_without_touching_anything_else(call):
    enter(call, "5")
    first = upload(call, LIST, save="1").get_json()["import_id"]
    assert call("rival", "DELETE", f"/imports/{first}").status_code == 404
    assert call("other", "DELETE", f"/imports/{first}").status_code == 404
    assert call("manager", "DELETE", f"/imports/{first}").get_json() == {"removed": 4}
    assert call("manager", "DELETE", f"/imports/{first}").status_code == 404
    assert call("manager", "DELETE", "/imports/").status_code in (404, 405)
    assert [c["amount"] for c in see(call)["costs"]] == ["5.00"]


def test_each_type_can_have_its_own_column(call):
    book = Workbook()
    for row in (["Week ending", "Food", "Beverage", "Kitchen wages"], [date(2026, 2, 22), 700, 300, 1400], [date(2026, 3, 1), 800, None, 1500]):
        book.active.append(row)
    out = io.BytesIO()
    book.save(out)
    data = upload(call, out.getvalue(), "c.xlsx", wage_days="7", save="1").get_json()
    assert data["type"] == "own" and data["count"] == 5
    assert {c["type"]: c["days"] for c in see(call)["costs"]} == {"food": 1, "drinks": 1, "wages": 7}


def test_it_asks_when_the_file_does_not_say_what_the_costs_are(call):
    plain = b"Date,Supplier,Amount\n23/02/2026,The Wine Company,50\n24/02/2026,Greens,60\n25/02/2026,Crew,70\n"
    data = upload(call, plain).get_json()
    assert data["type"] is None and data["count"] == 0 and data["amount_column"] == 2
    assert upload(call, plain, save="1").status_code == 400
    assert upload(call, plain, type="food").get_json()["totals"] == [{"key": "food", "name": "Food", "amount": "180.00"}]


@pytest.mark.parametrize("form", [
    {"type": "rent"}, {"type": "column:99"}, {"type": "column:x"}, {"amount_column": "99"}, {"note_column": "-1"}, {"wage_days": "3"},
    {"date_column": "x"}, {"area": "XYZ"}, {"area": "column:99"}, {"area": "column:x"}])
def test_choices_have_to_exist(call, form):
    assert upload(call, LIST, **form).status_code == 400


# ----- The dashboard and the page -----
def test_the_dashboard_shows_costs_only_to_people_allowed(call):
    take(1100)
    enter(call, "2100")
    dashboard = lambda who: call(who, base="/api/v1/dashboard", query_string={"date": TODAY}).get_json()["costs"]  # noqa: E731
    assert dashboard("manager")["latest"]["costs"][0]["percent"] == 30.0
    assert dashboard("cook") is None and dashboard("other")["latest"] is None


def test_the_page_opens(app):
    assert app.test_client().get("/costs").status_code == 200
