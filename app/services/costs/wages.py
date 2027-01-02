"""
Kitchen and front of house wages, worked out from approved timesheets and staff records.

Hourly staff cost their approved hours at their own rate, at the venue and on the day they started
work. Anyone on a salary costs a 52nd of it a week at their own venue, without a timesheet. Super goes
on top. Weekend hours are at the ordinary rate, as staff records don't have any other.

Nothing is guessed. What can't be counted yet is reported, so nobody takes a low figure as final.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Any, Dict, NamedTuple, Optional, Set

from app.models.roster.roster_models import PUBLISHED, Shift
from app.models.roster.timesheet_models import APPROVED, Timesheet
from app.modules.auth import Access
from app.utils.auth.auth_utils import USERS_COLLECTION

DAY = timedelta(days=1)
DAYS_PAID = 52 * 7  # in a year, as payslips pay a 52nd of a salary a week
FIELDS = {"linking_id": 1, "role_id": 1, "venue_id": 1, "status": 1, **{f"employment_details.{field}": 1 for field in (
    "pay_type", "pay_rate.hourly_rate", "pay_rate.per_annum_rate", "hired_date", "termination_date")}}


class WorkedOut(NamedTuple):
    cents: Optional[Fraction]  # None if there's nothing to go on
    salaried: Set[str]  # whose salaries are in it
    hourly: Optional[Fraction]  # the rest of it
    hours: Fraction  # that the hourly part paid for
    left_out: Dict[str, int]
    private: bool = False  # salaries were taken out, as they'd show what one person is paid


def _rate(person: Dict[str, Any], name: str) -> Optional[Fraction]:
    """A pay rate in cents, or None if there isn't one."""
    try:
        rate = Decimal(str(((person.get("employment_details") or {}).get("pay_rate") or {}).get(name)))
    except InvalidOperation:
        return None
    return Fraction(rate) * 100 if rate.is_finite() and rate > 0 else None


def _job(person: Dict[str, Any], name: str) -> Any:
    return (person.get("employment_details") or {}).get(name)


class Wages:
    """One venue's wages, from its first day to its last."""

    def __init__(self, db: Any, place: Dict[str, str], first: datetime, last: datetime, super_rate: Decimal):
        self.venue_id, self.on_top = place["venue_id"], 1 + Fraction(super_rate)
        # A day either side too, as work can run past midnight
        self.sheets = list(Timesheet.objects(**place, date__gte=first - DAY, date__lte=last + DAY))
        self.shifts = list(Shift.objects(
            **place, status=PUBLISHED, is_rdo__ne=True, linking_id__nin=[None, ""], date__gte=first, date__lte=last))
        people = db[USERS_COLLECTION].find({"company_id": place["company_id"], "$or": [
            {"venue_id": self.venue_id},
            {"linking_id": {"$in": sorted({record.linking_id for record in self.sheets + self.shifts})}},
        ]}, FIELDS)
        self.people = {person["linking_id"]: person for person in people if person.get("linking_id")}
        self.areas = {linking_id: Access(person).department for linking_id, person in self.people.items()}

    def work_out(self, area: str, days: Set[datetime]) -> WorkedOut:
        """One work area's wages on these days."""
        if not days:
            return WorkedOut(None, set(), None, Fraction(0), {"waiting": 0, "missing": 0, "no_rate": 0})
        staff = {linking_id: person for linking_id, person in self.people.items() if self.areas[linking_id] == area}
        salaried = {linking_id for linking_id, person in staff.items() if _job(person, "pay_type") == "salary"}
        hourly = staff.keys() - salaried
        sheets = [sheet for sheet in self.sheets if sheet.linking_id in hourly and sheet.date in days]
        approved = [sheet for sheet in sheets if sheet.status == APPROVED]
        missing = [shift for shift in self.shifts if shift.linking_id in hourly and shift.date in days
                   and not any(sheet.is_for(shift) for sheet in self.sheets)]

        hourly_pay = hours = Fraction(0)
        salaries: Dict[str, Fraction] = {}
        no_rate = set()
        for sheet in approved:
            rate = _rate(staff[sheet.linking_id], "hourly_rate")
            if rate is None:
                no_rate.add(sheet.linking_id)
            else:
                worked = Fraction(str(sheet.hours))
                hours += worked
                hourly_pay += worked * rate * self.on_top
        here = {linking_id for linking_id, person in staff.items() if person.get("venue_id") == self.venue_id}
        for linking_id in here & salaried:
            paid_days = self._paid_days(staff[linking_id], days)
            rate = _rate(staff[linking_id], "per_annum_rate")
            if paid_days and rate is None:
                no_rate.add(linking_id)
            elif paid_days:
                salaries[linking_id] = rate * paid_days / DAYS_PAID * self.on_top
        working_here = {linking_id for linking_id in here if staff[linking_id].get("status") != "inactive"}
        # They may be on a salary, but their staff record doesn't say
        no_rate |= {linking_id for linking_id in working_here if not _job(staff[linking_id], "pay_type")}

        # Salaries alone would look like a very cheap week, unless nobody there is paid by the hour
        enough = (hours or salaries) and (approved or not (sheets or missing or working_here & hourly))
        return WorkedOut(
            hourly_pay + sum(salaries.values()) if enough else None, set(salaries) if enough else set(),
            hourly_pay if hours else None, hours,
            {"waiting": len(sheets) - len(approved), "missing": len(missing), "no_rate": len(no_rate)})

    @staticmethod
    def _paid_days(person: Dict[str, Any], days: Set[datetime]) -> int:
        start, end = _job(person, "hired_date"), _job(person, "termination_date")
        if person.get("status") == "inactive" and not isinstance(end, datetime):
            return 0  # we don't know when they left
        return sum((not isinstance(start, datetime) or start.date() <= day.date())
                   and (not isinstance(end, datetime) or day.date() <= end.date()) for day in days)
