"""Payslips: who can see and issue them, the totals, and cancelling."""
import pytest
from pymongo.errors import DuplicateKeyError

from app.api.v1.features.onboarding.services.employee_onboarding_service import get_role_name_by_id
from app.models.business_entities.companies_models import BusinessEntity
from app.models.payslips.payslips_models import Payslip
from app.services.payslips import pay_countries

from tests.support.payroll import SLIP, api, db, flask_app, issue, person


def test_totals(api):
    slip = issue(api).json
    assert [e["amount"] for e in slip["earnings"]] == ["1235.00", "6.25"]
    assert (slip["gross"], slip["tax"], slip["net"], slip["pension"]) == ("1241.25", "210.00", "1021.15", "148.20")
    assert (slip["currency"], slip["business_number"]) == ("AUD", "51824753556")
    assert api("cook", path=f"/{slip['id']}").json["net"] == "1021.15"  # the same once read back


def test_money_is_exact_and_half_cents_round_up(api, db):
    slip = issue(api, earnings=[{"description": "A", "hours": "0.5", "rate": "0.01"},
                                {"description": "B", "amount": "0.1"}, {"description": "C", "amount": "0.2"}],
                 tax="0", deductions=[], pension="0").json
    assert [e["amount"] for e in slip["earnings"]] == ["0.01", "0.10", "0.20"]
    assert slip["gross"] == slip["net"] == "0.31"
    assert db.payslips.find_one()["gross"] == "0.31"


def test_an_amount_sent_with_hours_is_ignored(api):
    slip = issue(api, earnings=[{"description": "A", "hours": "10", "rate": "30", "amount": "9999"}]).json
    assert slip["gross"] == "300.00"


def test_only_the_employee_and_their_executives_can_see_a_payslip(api):
    slip = issue(api).json
    for who, status in [("cook", 200), ("exec", 200), ("senior", 404), ("manager", 404), ("rival", 404), ("gone", 403)]:
        assert api(who, path=f"/{slip['id']}").status_code == status, who
    assert api(None, path=f"/{slip['id']}").status_code == 401
    assert [p["id"] for p in api("cook").json["mine"]] == [slip["id"]]
    for who in ("senior", "manager", "rival"):
        assert api(who).json["mine"] == []


def test_managers_and_staff_cannot_issue_or_cancel(api):
    slip = issue(api).json
    for who in ("senior", "manager", "cook"):
        overview = api(who).json
        assert overview["can_issue"] is False and "staff" not in overview
        assert issue(api, who).status_code == 403
        assert api(who, path="/employees/L-cook").status_code == 403
        assert api(who, "POST", f"/{slip['id']}/cancel", json={"reason": "x"}).status_code == 403
    assert api("cook", path=f"/{slip['id']}").json["can_cancel"] is False
    assert Payslip.objects.get().status == "issued"


@pytest.mark.parametrize("role_id, role", [
    ("ADM-SRM-101", "Finance Director"), ("ADM-MGT-101", "Finance Manager"), ("ADM-DPM-101", "Finance Supervisor"),
    ("ADM-DPM-108", "Payroll Supervisor"), ("ADM-EMP-104", "Payroll Administrator"),
])
def test_payroll_and_finance_can_issue_for_anyone_in_their_company(api, db, role_id, role):
    assert get_role_name_by_id(role_id) == role
    db.business_users.insert_one(person("payroll", "EMP", role_id=role_id))
    assert "L-exec" in [p["id"] for p in api("payroll").json["staff"]]
    slip = issue(api, "payroll", employee_id="L-exec").json
    assert slip["issued_by"] == "Payroll Test"
    assert api("payroll", "POST", f"/{slip['id']}/cancel", json={"reason": "x"}).json["status"] == "cancelled"
    assert issue(api, "payroll", employee_id="L-rival").status_code == 404


@pytest.mark.parametrize("role_id", ["ADM-SRM-104", "ADM-MGT-102", "ADM-SDM-101", "ADM-EMP-101", "BOH-EMP-104", "", None])
def test_other_roles_cannot_issue(api, db, role_id):
    db.business_users.insert_one(person("other", "EMP", role_id=role_id))
    assert api("other").json["can_issue"] is False
    assert issue(api, "other").status_code == 403


def test_companies_are_separate(api):
    slip = issue(api).json
    assert issue(api, "rival").status_code == 404
    assert api("rival", path="/employees/L-cook").status_code == 404
    assert api("rival", "POST", f"/{slip['id']}/cancel", json={"reason": "x"}).status_code == 404
    assert [p["id"] for p in api("rival").json["staff"]] == ["L-rival"]


def test_staff_list_includes_people_who_left_and_nothing_private(api):
    response = api("exec")
    assert {p["id"]: p["left"] for p in response.json["staff"]} == {
        "L-exec": False, "L-senior": False, "L-manager": False, "L-cook": False, "L-gone": True}
    assert issue(api, employee_id="L-gone").status_code == 200
    everything = response.get_data(as_text=True) + api("exec", path="/employees/L-cook").get_data(as_text=True)
    assert "SECRET" not in everything


def test_next_payslip_starts_with_the_last_details(api):
    before = api("exec", path="/employees/L-cook").json["defaults"]
    assert (before["pay_type"], before["hourly_rate"], before["pension_fund"]) == ("hourly", 32.5, "")
    issue(api)
    assert api("exec", path="/employees/L-cook").json["defaults"]["pension_fund"] == "Hostplus"
    other = api("exec", path="/employees/L-manager").json["defaults"]
    assert (other["business_number"], other["pension_fund"]) == ("51824753556", "")


def test_salary_needs_an_annual_rate(api):
    salary = {"pay_type": "salary", "earnings": [{"description": "Salary", "amount": "3000"}]}
    assert "annual salary" in issue(api, **salary).json["error"]
    assert issue(api, **salary, annual_rate="78000").json["annual_rate"] == "78000.00"


def test_year_to_date_covers_the_tax_year_up_to_that_payslip(api):
    def pay(date, amount, **extra):
        return issue(api, payment_date=date, earnings=[{"description": "A", "hours": "1", "rate": amount}],
                     tax="1", deductions=[], pension="2", **extra).json["id"]

    def ytd(payslip_id):
        return api("cook", path=f"/{payslip_id}").json["year_to_date"]

    pay("2026-06-30", "1000")  # last day of the tax year before
    first, second, third = pay("2026-07-01", "100"), pay("2026-08-01", "200"), pay("2027-06-30", "400")
    pay("2026-08-01", "5000", employee_id="L-manager")
    pay("2027-07-01", "9000")  # first day of the next
    assert ytd(first) == {"from": "2026-07-01", "gross": "100.00", "tax": "1.00", "net": "99.00", "pension": "2.00"}
    assert ytd(third)["gross"] == "700.00"
    api("exec", "POST", f"/{second}/cancel", json={"reason": "Wrong"})
    assert ytd(third)["gross"] == "500.00"
    assert ytd(second) is None


def test_cancelled_payslip_stays_visible_and_can_be_replaced(api):
    slip = issue(api).json
    assert "already have a payslip" in issue(api).json["error"]
    assert api("exec", "POST", f"/{slip['id']}/cancel", json={"reason": " "}).status_code == 400
    cancelled = api("exec", "POST", f"/{slip['id']}/cancel", json={"reason": "Wrong hours"}).json
    assert (cancelled["status"], cancelled["cancelled_by"], cancelled["can_cancel"]) == ("cancelled", "Exec Test", False)
    assert api("exec", "POST", f"/{slip['id']}/cancel", json={"reason": "x"}).status_code == 400
    assert issue(api).status_code == 200
    assert sorted(p["status"] for p in api("cook").json["mine"]) == ["cancelled", "issued"]
    assert api("cook", path=f"/{slip['id']}").json["cancel_reason"] == "Wrong hours"


def test_the_database_refuses_a_second_issued_payslip_for_the_same_pay(api, db):
    issue(api)
    index = [i for i in db.payslips.index_information().values() if i.get("unique") and len(i["key"]) == 5]
    assert index[0]["partialFilterExpression"] == {"status": "issued"}
    copy = db.payslips.find_one({}, {"_id": 0})
    with pytest.raises(DuplicateKeyError):
        db.payslips.insert_one(dict(copy))
    db.payslips.insert_one({**copy, "status": "cancelled"})


def test_payslips_cannot_be_edited_or_deleted(api):
    slip = issue(api).json
    for method in ("PUT", "PATCH", "DELETE"):
        assert api("exec", method, f"/{slip['id']}", json=SLIP).status_code == 405


def test_payslip_keeps_the_details_it_was_issued_with(api, db):
    slip = issue(api).json
    db.business_users.update_one({"payroll_id": "cook"}, {"$set": {"last_name": "New", "role_name": "Chef"}})
    after = api("cook", path=f"/{slip['id']}").json
    assert (after["employee_name"], after["role_name"]) == ("Cook Test", "Cook")


def test_country_comes_from_the_company(api, db, monkeypatch):
    company = db[BusinessEntity._get_collection_name()]
    company.insert_one({"company_id": "C1", "country": "NZ"})
    assert "NZ" in issue(api).json["error"]
    # Adding a country only takes an entry in the table
    monkeypatch.setitem(pay_countries.COUNTRIES, "NZ", {
        **pay_countries.COUNTRIES["AU"], "currency": "NZD", "tax_year_start": (4, 1), "tax_label": "PAYE",
        "is_business_number": lambda value: len(value) == 13, "business_number_label": "NZBN"})
    assert "NZBN" in issue(api).json["error"]
    slip = issue(api, business_number="9429000000000").json
    assert (slip["currency"], slip["country"]["tax_label"]) == ("NZD", "PAYE")
    assert slip["year_to_date"]["from"] == "2026-04-01"


@pytest.mark.parametrize("changes, message", [
    ({"business_number": "51824753557"}, "ABN"), ({"business_number": "123"}, "ABN"),
    ({"period_start": "2026-12-21"}, "ends before"), ({"payment_date": "2026-02-30"}, "payment date"),
    ({"payment_date": None}, "payment date"), ({"pay_type": "daily"}, "hourly or salary"),
    ({"earnings": []}, "at least one"), ({"earnings": "x"}, "earnings"), ({"earnings": ["x"]}, "earnings"),
    ({"earnings": [{"description": "Bonus", "amount": "5"}]}, "hours worked"),
    ({"earnings": [{"description": "", "hours": "1", "rate": "1"}]}, "what the earnings"),
    ({"earnings": [{"description": "A", "hours": "1"}]}, "hourly rate"),
    ({"earnings": [{"description": "A", "hours": "-1", "rate": "5"}]}, "hours"),
    ({"earnings": [{"description": "A", "hours": "1", "rate": "1"}] * 31}, "30"),
    ({"tax": ""}, "tax"), ({"tax": "NaN"}, "tax"), ({"tax": "Infinity"}, "tax"), ({"tax": "1.001"}, "decimal"),
    ({"tax": "1240"}, "more than the earnings"), ({"tax": {"$gt": ""}}, "tax"), ({"pension": None}, "superannuation"),
    ({"deductions": [{"description": "", "amount": "1"}]}, "deduction"), ({"pension_fund": "x" * 101}, "100"),
])
def test_bad_input_is_refused(api, changes, message):
    response = issue(api, **changes)
    assert response.status_code == 400 and message in response.json["error"], response.json
    assert Payslip.objects.count() == 0


def test_missing_things(api):
    assert api("exec", path="/nope").status_code == api("exec", path="/" + "0" * 24).status_code == 404
    for employee in (None, "nope", {"$gt": ""}, ["L-cook"]):
        assert issue(api, employee_id=employee).status_code == 404
    assert api("exec", "POST", data="x").status_code == 400
    assert api(None).status_code == api(None, "POST", json=SLIP).status_code == 401


def test_pay_details_are_not_cached(api):
    assert api("cook").headers["Cache-Control"] == "no-store"


def test_payslip_page_renders(flask_app):
    response = flask_app.test_client().get("/payslips/abc")
    assert response.status_code == 200 and 'data-payslip-id="abc"' in response.get_data(as_text=True)
