"""Working out tax, leave and hours for payslips."""
from datetime import datetime
from decimal import Decimal

import pytest

from app.models.roster.roster_models import Shift
from app.models.roster.timesheet_models import Timesheet
from app.services.payslips.au_tax import withholding
from tests.support.payroll import api, db, flask_app, issue, person  # noqa: F401  (fixtures)

PAID = datetime(2026, 12, 22)
SCALES = ("not_claimed", "claimed", "foreign", "medicare_full", "medicare_half")

# From "Sample data" in Schedule 1 of the instrument named in au_tax.py
OFFICIAL_SAMPLES = [
    ("weekly", "116", 17, 0, 35, 0, 0),
    ("weekly", "249", 41, 0, 75, 0, 0),
    ("weekly", "370", 66, 1, 111, 1, 1),
    ("weekly", "537", 99, 26, 161, 26, 26),
    ("weekly", "720", 158, 68, 216, 54, 54),
    ("weekly", "907", 219, 108, 272, 90, 90),
    ("weekly", "1134", 292, 181, 340, 158, 170),
    ("weekly", "1844", 519, 409, 553, 372, 390),
    ("weekly", "2245", 647, 537, 673, 492, 515),
    ("weekly", "2595", 784, 649, 778, 597, 623),
    ("weekly", "2736", 839, 704, 831, 649, 677),
    ("weekly", "3302", 1059, 925, 1040, 859, 892),
    ("weekly", "3652", 1224, 1061, 1170, 988, 1025),
    ("fortnightly", "232", 34, 0, 70, 0, 0),
    ("fortnightly", "722", 128, 0, 216, 0, 0),
    ("fortnightly", "1074", 198, 52, 322, 52, 52),
    ("fortnightly", "1728", 410, 188, 518, 154, 154),
    ("fortnightly", "2268", 584, 362, 680, 316, 340),
    ("fortnightly", "4238", 1214, 994, 1272, 908, 950),
    ("fortnightly", "5190", 1568, 1298, 1556, 1194, 1246),
    ("fortnightly", "5796", 1804, 1534, 1782, 1418, 1476),
    ("fortnightly", "7306", 2448, 2124, 2340, 1978, 2050),
    ("monthly", "502.67", 74, 0, 152, 0, 0),
    ("monthly", "1564.33", 277, 0, 468, 0, 0),
    ("monthly", "2327.00", 429, 113, 698, 113, 113),
    ("monthly", "3744.00", 888, 407, 1122, 334, 334),
    ("monthly", "4914.00", 1265, 784, 1473, 685, 737),
    ("monthly", "9182.33", 2630, 2154, 2756, 1967, 2058),
    ("monthly", "11245.00", 3397, 2812, 3371, 2587, 2700),
    ("monthly", "12558.00", 3909, 3324, 3861, 3072, 3198),
    ("monthly", "15829.67", 5304, 4602, 5070, 4286, 4442),
]


@pytest.mark.parametrize("frequency, earnings, expected", [(f, e, list(tax)) for f, e, *tax in OFFICIAL_SAMPLES])
def test_tax_matches_the_official_samples(frequency, earnings, expected):
    assert [withholding(Decimal(earnings), frequency, scale, False, PAID) for scale in SCALES] == expected


@pytest.mark.parametrize("earnings, frequency, category, loan", [
    ("2608.36", "weekly", "claimed", 193), ("4409.75", "fortnightly", "claimed", 260),
    ("10627.88", "monthly", "not_claimed", 979),
])
def test_study_loan_matches_the_official_examples(earnings, frequency, category, loan):
    without, with_loan = (withholding(Decimal(earnings), frequency, category, has_loan, PAID) for has_loan in (False, True))
    assert with_loan - without == loan


def test_no_tax_file_number_ignores_cents():
    assert withholding(Decimal("1000.99"), "weekly", "no_tfn", True, PAID) == 470
    assert withholding(Decimal("101.50"), "weekly", "no_tfn", False, PAID) == 47  # 47.47
    assert withholding(Decimal("1000"), "weekly", "foreign_no_tfn", False, PAID) == 450


def test_years_without_tables_get_no_figure():
    for paid, known in [((2026, 6, 30), False), ((2026, 7, 1), True), ((2027, 6, 30), True), ((2027, 7, 1), False)]:
        assert (withholding(Decimal("1000"), "weekly", "claimed", False, datetime(*paid)) is not None) is known


ASK = {"taxable": 1235, "ordinary_hours": 38, "payment_date": "2026-12-22", "frequency": "weekly",
       "tax_category": "claimed", "study_loan": False}


def estimate(api, who="exec", **changes):
    return api(who, "POST", "/estimate", json={**ASK, **changes})


def test_estimate(api):
    assert estimate(api).json == {"tax": "214.00", "leave": {"annual": "2.92", "personal": "1.46"}}
    assert estimate(api, payment_date="2025-12-22").json["tax"] is None
    assert estimate(api, payment_date="").json["tax"] is None
    assert estimate(api, taxable=0, ordinary_hours=0).json["tax"] == "0.00"


def test_a_year_of_full_time_hours_earns_four_weeks_and_ten_days(api):
    assert estimate(api, ordinary_hours=38 * 52).json["leave"] == {"annual": "152.00", "personal": "76.00"}


@pytest.mark.parametrize("changes", [
    {"taxable": "x"}, {"taxable": -1}, {"frequency": "daily"}, {"tax_category": {"$gt": ""}},
    {"payment_date": "soon"}, {"ordinary_hours": "NaN"},
])
def test_estimate_refuses_bad_input(api, changes):
    assert estimate(api, **changes).status_code == 400


def test_only_issuers_can_estimate_or_read_hours(api):
    path = "/employees/L-cook/hours?start=2026-12-14&end=2026-12-20"
    for who in ("senior", "manager", "cook"):
        assert estimate(api, who).status_code == api(who, path=path).status_code == 403
    assert estimate(api, None).status_code == api(None, path=path).status_code == 401
    assert api("rival", path=path).status_code == 404


def add_shift(date, start, end, **extra):
    return add(Shift, date, start, end, **{"status": "published", **extra})


def add_timesheet(date, start, end, **extra):
    return add(Timesheet, date, start, end, **{"status": "approved", **extra})


def add(kind, date, start, end, **extra):
    return kind(**{"company_id": "C1", "venue_id": "V1", "work_area_id": "W1", "linking_id": "L-cook",
                   "date": datetime.fromisoformat(date), "start_time": start, "end_time": end, **extra}).save()


def hours(api, start="2026-12-14", end="2026-12-20"):
    return api("exec", path=f"/employees/L-cook/hours?start={start}&end={end}")


def split(api):
    return [hours(api).json[day] for day in ("weekday", "saturday", "sunday")]


def counts(api):
    return [hours(api).json[name] for name in ("approved", "rostered", "waiting")]


def test_rostered_hours_are_used_without_timesheets(api):
    add_shift("2026-12-14", "09:00", "17:30", break_minutes=30)  # Monday, 8 hours
    add_shift("2026-12-19", "10:00", "15:00")  # Saturday, 5 hours
    add_shift("2026-12-20", "10:00", "13:15")  # Sunday, 3.25 hours
    # None of these count
    add_shift("2026-12-15", "09:00", "17:00", status="draft")
    add_shift("2026-12-21", "09:00", "17:00")
    add_shift("2026-12-16", "09:00", "17:00", linking_id="L-manager")
    add_shift("2026-12-17", "09:00", "17:00", company_id="C2")
    assert hours(api).json == {
        "weekday": "8.00", "saturday": "5.00", "sunday": "3.25", "approved": 0, "rostered": 3, "waiting": 0}


def test_hours_after_midnight_belong_to_the_next_day(api):
    add_shift("2026-12-18", "18:00", "02:00", break_minutes=30)  # Friday night
    assert split(api) == ["5.50", "2.00", "0.00"]
    add_shift("2026-12-20", "22:00", "04:00", break_minutes=30)  # Sunday night, paid in the week it starts
    assert split(api) == ["9.00", "2.00", "2.00"]


def test_approved_timesheets_replace_the_roster(api):
    monday = add_shift("2026-12-14", "09:00", "17:00")
    add_shift("2026-12-15", "09:00", "17:00")  # no timesheet, so 8 rostered hours
    add_timesheet("2026-12-14", "09:00", "19:30", break_minutes=30, shift_id=str(monday.id))  # stayed late, 10 hours
    add_timesheet("2026-12-19", "10:00", "14:00")  # not rostered
    # None of these count
    add_timesheet("2026-12-16", "09:00", "17:00", linking_id="L-manager")
    add_timesheet("2026-12-17", "09:00", "17:00", company_id="C2")
    add_timesheet("2026-12-21", "09:00", "17:00")
    assert split(api) == ["18.00", "4.00", "0.00"]
    assert counts(api) == [2, 1, 0]


@pytest.mark.parametrize("status", ["submitted", "returned"])
def test_hours_nobody_has_approved_are_not_paid(api, status):
    monday = add_shift("2026-12-14", "09:00", "17:00")
    add_timesheet("2026-12-14", "09:00", "20:00", shift_id=str(monday.id), status=status)
    add_timesheet("2026-12-15", "09:00", "17:00", status=status)  # not rostered
    assert split(api) == ["8.00", "0.00", "0.00"]
    assert counts(api) == [0, 1, 2]


def test_the_same_work_is_not_paid_twice(api):
    monday = add_shift("2026-12-14", "09:00", "12:00")
    add_timesheet("2026-12-14", "13:00", "16:00", shift_id=str(monday.id))  # worked later than rostered
    add_shift("2026-12-15", "09:00", "17:00")
    add_timesheet("2026-12-15", "08:00", "17:00")  # sent as other work, not for the shift
    add_shift("2026-12-16", "09:00", "12:00")
    add_timesheet("2026-12-16", "12:00", "15:00")  # straight after the shift, so both count
    add_shift("2026-12-14", "00:30", "04:00")
    add_timesheet("2026-12-13", "23:30", "04:00")  # paid in the week before
    assert split(api) == ["18.00", "0.00", "0.00"]
    assert counts(api) == [3, 1, 0]


def test_a_shift_moved_after_its_timesheet_still_counts(api):
    shift = add_shift("2026-12-15", "09:00", "17:00")
    add_timesheet("2026-12-14", "09:00", "17:00", shift_id=str(shift.id))
    assert counts(api) == [1, 1, 0]


def test_hours_need_a_sensible_period(api):
    for start, end in [("2026-12-20", "2026-12-14"), ("2020-01-01", "2026-12-14"), ("", "x")]:
        assert hours(api, start, end).status_code == 400


LEAVE = [{"kind": "annual", "opening": "10", "accrued": "2.92", "taken": "7.6"},
         {"kind": "personal", "opening": "-1", "accrued": "1.46", "taken": "0"}]


def test_leave_shows_on_the_payslip_and_carries_forward(api):
    slip = issue(api, leave=LEAVE, frequency="fortnightly", tax_category="not_claimed", study_loan=True).json
    assert slip["leave"] == [
        {"label": "Annual leave", "accrued": "2.92", "taken": "7.60", "balance": "5.32"},
        {"label": "Personal and carer's leave", "accrued": "1.46", "taken": "0.00", "balance": "0.46"}]
    assert "tax_category" not in api("cook", path=f"/{slip['id']}").json
    defaults = api("exec", path="/employees/L-cook").json["defaults"]
    assert [entry["opening"] for entry in defaults["leave"]] == ["5.32", "0.46"]
    assert (defaults["frequency"], defaults["tax_category"], defaults["study_loan"]) == ("fortnightly", "not_claimed", True)


def test_payslips_from_before_leave_was_added_still_open(api, db):
    slip = issue(api).json
    db.payslips.update_one({}, {"$unset": {"leave": 1, "frequency": 1, "tax_category": 1, "study_loan": 1}})
    assert api("cook", path=f"/{slip['id']}").json["leave"] == []
    assert api("exec", path="/employees/L-cook").json["defaults"]["frequency"] == "weekly"


def test_first_payslip_uses_the_onboarding_details(api, db):
    job = {"pay_type": "hourly", "employment_type": "casual", "pay_rate": {"hourly_rate": 30, "tax_threshold_claimed": False}}
    db.business_users.insert_one(person("casual", "EMP", employment_details=job))
    defaults = api("exec", path="/employees/L-casual").json["defaults"]
    assert (defaults["tax_category"], defaults["leave"]) == ("not_claimed", [])


@pytest.mark.parametrize("changes", [
    {"leave": [{**LEAVE[0], "kind": "nope"}]}, {"leave": [LEAVE[0], LEAVE[0]]}, {"leave": "x"},
    {"leave": [{**LEAVE[0], "accrued": "-1"}]}, {"frequency": "daily"}, {"tax_category": "x"},
])
def test_bad_leave_and_tax_details_are_refused(api, changes):
    assert issue(api, **changes).status_code == 400
