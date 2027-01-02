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


def test_cost_per_hour(call, people):  # noqa: F811
    """What an approved hour costs on average, super included. Salaries aren't paid by the hour."""
    sheet("ana"), sheet("ben", 1, "09:00", "13:00"), sheet("norate", 1)
    assert wages(call)["per_hour"] == wages(call, who="sous")["per_hour"] == f"{(240 + 102) / 12 * SUPER:.2f}"
    sheet("bea")
    assert wages(call, "FOH", who="restaurantmanager")["per_hour"] == "31.36"  # even for one person
    assert amount(call, "FOH", who="restaurantmanager") == pytest.approx(224 * SUPER, abs=.01)
    assert wages(call, week=2)["per_hour"] is None
    enter(call, "500", type="wages", days=7, date="2026-03-01")
    assert wages(call)["per_hour"] is None  # entered wages don't come with hours


def test_salaries_are_only_for_people_who_see_pay(call, people):  # noqa: F811
    sheet("ana")
    set_targets(call, wages_BOH=25), take(1100)
    everything, mine = wages(call), wages(call, who="sous")
    assert float(everything["amount"]) == pytest.approx(1740 * SUPER, abs=.01) and everything["private"] is False
    assert float(mine["amount"]) == pytest.approx(240 * SUPER, abs=.01) and mine["private"] is True
    assert mine["target"] == 25 and mine["over"] is mine["over_amount"] is None  # the target is for all wages
    assert everything["over"] is not None
    assert amount(call, who="finance", venue_id="V1") == float(everything["amount"])  # payroll sees pay too
    enter(call, "700", type="wages", days=7, date="2026-02-26")  # Friday to Thursday, so ana's Monday was entered
    assert float(wages(call, who="sous")["amount"]) == pytest.approx(400, abs=.01)
    Cost.drop_collection()
    people.insert_one(staff("chef2", "BOH-MGT-201", salary=52000))
    people.insert_one(staff("chef3", "BOH-MGT-201", salary=104000))
    assert amount(call) == pytest.approx((1740 + 1000 + 2000) * SUPER, abs=.01)
    before = wages(call, who="sous")  # however many there are, as changing one's start date would show what they're paid
    assert float(before["amount"]) == pytest.approx(240 * SUPER, abs=.01) and before["private"] is True
    people.update_one({"payroll_id": "chef3"}, {"$set": {"employment_details.hired_date": MONDAY + timedelta(days=1)}})
    assert amount(call) == pytest.approx((1740 + 1000 + 2000 * 6 / 7) * SUPER, abs=.01)
    assert wages(call, who="sous") == before


def test_a_kitchen_with_only_salaries_shows_nothing(call, people):  # noqa: F811
    people.update_many({"role_id": {"$regex": "^BOH"}, "payroll_id": {"$nin": ["chef", "sous"]}}, {"$set": {"venue_id": "V9"}})
    people.update_one({"payroll_id": "sous"}, {"$set": {"employment_details": {"pay_type": "salary"}}})
    mine = wages(call, who="sous")
    assert mine["amount"] is None and mine["private"] is True
    assert amount(call) == pytest.approx(1500 * SUPER, abs=.01)


def test_other_managers_never_see_them(call, people):  # noqa: F811
    sheet("ana"), sheet("ben")
    assert "wages" not in str(see(call, "juniorsous")).lower()
    assert "wages_FOH" not in str(see(call, "sous")) and amount(call, who="sous")
    sheet("bea")
    for who, theirs in (("sous", "BOH"), ("restaurantmanager", "FOH")):  # only what their own work area costs an hour
        assert {c["area"] for week in see(call, who)["weeks"] for c in week["costs"] if c.get("per_hour")} == {theirs}
