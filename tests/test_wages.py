"""Kitchen and front of house wages worked out from approved timesheets and salaries."""
from datetime import datetime, timedelta

import pytest

from app.models.costs.costs_models import Cost
from app.models.roster.roster_models import Shift
from app.models.roster.timesheet_models import Timesheet
from tests.test_costs import MONDAY, app, call, enter, latest, see, set_targets, take  # noqa: F401  (fixtures)
from tests.test_takings import person

SUPER = 1.12


def staff(name, role_id, *, hourly=None, salary=None, venue="V1", company="C1", **extra):
    job = {"pay_type": "salary" if salary else "hourly", "hired_date": datetime(2020, 1, 1),
           "pay_rate": {"hourly_rate": hourly, "per_annum_rate": salary}}
    return {**person(name, role_id, venue=venue, company=company), "employment_details": {**job, **extra}}


PAID = [
    staff("ana", "BOH-EMP-201", hourly=30), staff("ben", "BOH-EMP-201", hourly=25.5), staff("bea", "FOH-EMP-304", hourly=28),
    staff("bo", "FOH-EMP-304", hourly=28), staff("chef", "BOH-MGT-201", salary=78000), staff("maid", "GSH-EMP-401", hourly=27),
    staff("boss", "ADM-EXE-101", salary=260000), staff("norate", "BOH-EMP-201"),
]


@pytest.fixture
def people(call, monkeypatch):  # noqa: F811
    from app.services.takings import takings_services
    people = takings_services._get_db().business_users
    people.update_many({}, {"$set": {"employment_details": {"pay_type": "hourly"}}})
    people.insert_many([dict(p) for p in PAID])
    return people


def add(kind, who, day=0, start="09:00", end="17:00", **extra):
    return kind(**{"company_id": "C1", "venue_id": "V1", "work_area_id": "W1", "linking_id": f"L-{who}",
                   "date": MONDAY + timedelta(days=day), "start_time": start, "end_time": end, **extra}).save()


def sheet(who, day=0, *times, status="approved", **extra):
    return add(Timesheet, who, day, *times, status=status, **extra)


def shift(who, day=0, *times, **extra):
    return add(Shift, who, day, *times, **{"status": "published", **extra})


def wages(call, area="BOH", week=1, who="manager", **query):  # noqa: F811
    return next(c for c in see(call, who, **query)["weeks"][week]["costs"] if c["key"] == f"wages_{area}")


def amount(call, *args, **kwargs):  # noqa: F811
    found = wages(call, *args, **kwargs)["amount"]
    return None if found is None else float(found)


def test_approved_hours_at_each_persons_rate_plus_salaries_and_super(call, people):  # noqa: F811
    sheet("ana", 0, "09:00", "17:30", break_minutes=30)  # 8 hours
    sheet("ben", 1, "18:00", "02:00")  # 8 hours, past midnight
    sheet("bea", 2)
    assert amount(call) == pytest.approx((240 + 204 + 1500) * SUPER, abs=.01)  # and a week of the chef's salary
    assert amount(call, "FOH") == pytest.approx(224 * SUPER, abs=.01)
    assert wages(call)["source"] == "timesheets"


def test_wages_are_compared_with_what_each_side_sells(call, people):  # noqa: F811
    take(1100)  # 7,000 of food without tax
    set_targets(call, wages_BOH=25)
    sheet("ana"), sheet("ben")
    found = latest(call, "wages")
    assert (found["percent"], found["over"]) == (31.1, 6.1)


def test_only_approved_hours_at_this_venue_and_company_count(call, people):  # noqa: F811
    people.insert_one(staff("spy", "BOH-EMP-201", hourly=99, company="C2", venue="V1"))
    sheet("ana")
    before = amount(call)
    sheet("ana", 1, status="submitted"), sheet("ben", 1, status="returned")
    sheet("ana", 2, venue_id="V2"), sheet("spy", 2, company_id="C2"), sheet("spy", 3), sheet("maid", 2)
    sheet("ana", 7), sheet("ana", -1)  # the weeks either side
    found = wages(call)
    assert float(found["amount"]) == before
    assert found["left_out"] == {"waiting": 2, "missing": 0, "no_rate": 0}


def test_what_is_left_out_is_counted(call, people):  # noqa: F811
    sheet("ana", 0, shift_id=str(shift("ana").id))
    shift("ana", 1), shift("ben", 2)
    shift("chef", 1)  # salaries don't need timesheets
    shift("ana", 3, status="draft"), shift("ana", 4, None, None, is_rdo=True), shift(None, 1), shift("bea", 1)
    sheet("norate", 1)
    assert wages(call)["left_out"] == {"waiting": 0, "missing": 2, "no_rate": 1}
    assert wages(call, "FOH")["left_out"] == {"waiting": 0, "missing": 1, "no_rate": 0}


def test_a_staff_record_that_does_not_say_how_someone_is_paid_is_counted(call, people):  # noqa: F811
    people.insert_many([person("blank", "BOH-MGT-201"), person("blankleft", "BOH-MGT-201", status="inactive")])
    assert wages(call)["left_out"]["no_rate"] == 1


def test_a_week_with_no_approved_hours_is_not_just_salaries(call, people):  # noqa: F811
    assert amount(call) is None
    sheet("ana", status="submitted")
    assert amount(call) is None and wages(call)["left_out"]["waiting"] == 1
    people.delete_many({"role_id": {"$regex": "^BOH"}, "payroll_id": {"$ne": "chef"}})
    Timesheet.drop_collection()
    assert amount(call, who="exec", venue_id="V1") == pytest.approx(1500 * SUPER, abs=.01)  # everyone there is on a salary


def test_salaries_start_and_stop_with_the_job(call, people):  # noqa: F811
    people.insert_many([
        staff("new", "BOH-MGT-201", salary=36400, hired_date=MONDAY + timedelta(days=5)),  # two days of 100
        {**staff("left", "BOH-MGT-201", salary=36400, termination_date=MONDAY), "status": "inactive"},  # one day
        {**staff("unknown", "BOH-MGT-201", salary=36400), "status": "inactive"},
        staff("nosalary", "BOH-MGT-201", salary=1, pay_rate={"hourly_rate": 40}),
        staff("elsewhere", "BOH-MGT-201", salary=36400, venue="V2")])
    sheet("ana")
    assert amount(call) == pytest.approx((240 + 1500 + 200 + 100) * SUPER, abs=.01)
    assert wages(call)["left_out"]["no_rate"] == 1


def test_this_week_counts_salaries_up_to_yesterday(call, people):  # noqa: F811
    sheet("ana", 7)
    shift("ana", 9)  # today's, so its timesheet isn't late
    assert amount(call, week=0) == pytest.approx((240 + 1500 * 2 / 7) * SUPER, abs=.01)
    assert wages(call, week=0)["left_out"]["missing"] == 0


def test_wages_that_were_entered_replace_the_days_they_cover(call, people):  # noqa: F811
    for day in range(7):
        sheet("ana", day)
    shift("ben", 1)
    enter(call, "900", type="wages", days=7, date="2026-02-26")  # Friday to Thursday
    found = wages(call)  # four days of theirs, and three worked out
    assert float(found["amount"]) == pytest.approx(900 * 4 / 7 + (720 + 1500 * 3 / 7) * SUPER, abs=.01)
    assert found["source"] == "both" and found["left_out"]["missing"] == 0
    assert amount(call, "FOH") is None
    enter(call, "500", type="wages", days=1, date="2026-03-01")  # one day could be the whole week's pay run
    found = wages(call)
    assert float(found["amount"]) == pytest.approx(900 * 4 / 7 + 500, abs=.01) and found["source"] == "entered"
    people.delete_one({"payroll_id": "chef"}), people.insert_one(person("blank", "BOH-MGT-201"))
    assert wages(call)["left_out"] == {"waiting": 0, "missing": 0, "no_rate": 0}  # nothing is left to work out


def test_wages_from_before_the_split_are_not_counted_twice(call, people):  # noqa: F811
    sheet("ana")
    Cost(company_id="C1", venue_id="V1", type="wages", date=MONDAY, cents=5000, source="hand").save()
    assert amount(call) is None and wages(call, who="sous")["amount"] is None


def test_one_persons_pay_is_never_given_away(call, people):  # noqa: F811
    sheet("bea")
    mine = wages(call, "FOH", who="restaurantmanager")
    assert mine["amount"] is None and mine["private"] is True and "224" not in str(see(call, "restaurantmanager"))
    assert amount(call, "FOH") and wages(call, "FOH")["private"] is False  # a Venue Manager sees pay anyway
    assert amount(call, "FOH", who="finance", venue_id="V1")  # so does payroll
    sheet("bo")
    assert amount(call, "FOH", who="restaurantmanager") == pytest.approx(448 * SUPER, abs=.01)
    people.update_one({"payroll_id": "bo"}, {"$set": {"payroll_id": "x", "linking_id": "L-x"}})
    people.update_one({"payroll_id": "restaurantmanager"}, {"$set": {"linking_id": "L-bo", "employment_details": PAID[3]["employment_details"]}})
    assert wages(call, "FOH", who="restaurantmanager")["private"] is True  # they know their own half


def test_other_managers_never_see_them(call, people):  # noqa: F811
    sheet("ana"), sheet("ben")
    assert "wages" not in str(see(call, "juniorsous")).lower()
    assert "wages_FOH" not in str(see(call, "sous")) and amount(call, who="sous")


def test_totals_cannot_be_compared_to_find_one_persons_pay(call, people):  # noqa: F811
    """Two totals that share people give away whoever is only in one of them."""
    sheet("bea"), sheet("bo"), sheet("bea", 1)
    monday_and_tuesday = [f"{MONDAY + timedelta(days=day):%Y-%m-%d}" for day in (1, 2)]
    for date in monday_and_tuesday:
        part = wages(call, "FOH", week=0, who="restaurantmanager", date=date)
        assert part["amount"] is None and part["private"] is True
        assert amount(call, "FOH", week=0, date=date)  # a Venue Manager sees pay anyway
    assert amount(call, "FOH", who="restaurantmanager") == pytest.approx(224 * 3 * SUPER, abs=.01)  # the whole week
    enter(call, "100", type="wages", area="FOH", days=7, date=f"{MONDAY:%Y-%m-%d}")
    rest = wages(call, "FOH", who="restaurantmanager")  # without Monday, which was entered
    assert rest["amount"] is None and rest["private"] is True
    assert wages(call, "FOH")["source"] == "both"
