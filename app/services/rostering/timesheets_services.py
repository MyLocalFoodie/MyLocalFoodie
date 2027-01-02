"""
Timesheets: the hours people actually worked.

Staff send their own, for a shift they were rostered on or for other work. Whoever can change that
work area's roster approves them or sends them back with a reason (timesheets.approve in
app/modules/auth/permissions_system_module.py), but never their own. Approved hours are locked
until they're sent back.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any, Dict, List, Optional

from bson import ObjectId
from mongoengine.errors import NotUniqueError

from app.clock import utc_naive
from app.models.roster.roster_models import PUBLISHED, Shift
from app.models.roster.timesheet_models import APPROVED, RETURNED, SUBMITTED, Timesheet
from app.services.rostering.rostering_services import (
    PLACE, NotAllowedError, RosterService, _parse_date, _parse_text, _scope, _within)

SERVICE_NAMESPACE = "timesheets"
SERVICE_PRIORITY = 100

WEEK = timedelta(days=7)
AHEAD = timedelta(hours=14)  # the furthest any place is ahead of UTC
MAX_WAITING = 200
WORKED = {"status": PUBLISHED, "is_rdo__ne": True}  # shifts that should have a timesheet
CHANGED = "This timesheet has changed or been removed. Reload the page."


class TimesheetService(RosterService):
    """Timesheets for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        super().__init__(payroll_id)
        if not self.viewer.get("linking_id"):
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.approve_scope = self._reach("timesheets.approve")

    # ----- Reading -----
    def get_week(self, start: Any) -> Dict[str, Any]:  # type: ignore[override]
        """The viewer's shifts and timesheets for 7 days and, for managers, their team's."""
        first = _parse_date(start)
        days = {"date__gte": first, "date__lt": first + WEEK}
        me = self._mine()
        return {
            "shifts": [s.to_dict() for s in Shift.objects(**days, **me, **WORKED).order_by("date", "start_time")],
            "timesheets": [t.to_dict() for t in Timesheet.objects(**days, **me).order_by("date", "start_time")],
            "can_approve": bool(self.approve_scope),
            "waiting": self._waiting_list(),
            "waiting_count": self._waiting().count() if self.approve_scope else 0,
            "team": self._team(days),
        }

    def get_to_do(self, today: Any) -> Dict[str, int]:
        """What the dashboard counts. `today` is the viewer's own date."""
        day, me = _parse_date(today), self._mine()
        recent = {"date__gte": day - WEEK, "date__lt": day}
        sent = set(Timesheet.objects(**recent, **me).scalar("shift_id"))
        return {
            "timesheets_to_approve": self._waiting().count() if self.approve_scope else 0,
            "timesheets_returned": Timesheet.objects(**me, status=RETURNED).count(),
            "timesheets_to_add": sum(str(s.id) not in sent for s in Shift.objects(**recent, **me, **WORKED)),
        }

    def _mine(self) -> Dict[str, Any]:
        return {"company_id": self.viewer["company_id"], "linking_id": self.viewer["linking_id"]}

    def _team_query(self) -> Dict[str, Any]:
        return {**self.approve_scope, "linking_id": {"$nin": [None, "", self.viewer["linking_id"]]}}

    def _waiting(self) -> Any:
        return Timesheet.objects(__raw__={**self._team_query(), "status": SUBMITTED})

    def _waiting_list(self) -> List[Dict[str, Any]]:
        """Every week's, oldest first, each with what was rostered."""
        if not self.approve_scope:
            return []
        sheets = list(self._waiting().order_by("date", "start_time").limit(MAX_WAITING))
        people = self._names(sheets)
        shifts = {str(s.id): s for s in Shift.objects(
            company_id=self.viewer["company_id"], id__in=[ObjectId(t.shift_id) for t in sheets if t.shift_id])}
        result = []
        for sheet in sheets:
            shift = shifts.get(sheet.shift_id)
            if shift and ((shift.linking_id, shift.date) != (sheet.linking_id, sheet.date)
                          or shift.is_rdo or shift.status != PUBLISHED):
                shift = None  # the roster has changed since
            result.append({
                **sheet.to_dict(), **people[sheet.linking_id],
                "rostered": shift and {key: shift.to_dict()[key] for key in (
                    "start_time", "end_time", "break_minutes", "hours")},
            })
        return result

    def _team(self, days: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not self.approve_scope:
            return []
        query = self._team_query()
        shifts = list(Shift.objects(__raw__=query).filter(**days, **WORKED).order_by("date", "start_time"))
        sheets = list(Timesheet.objects(__raw__=query).filter(**days).order_by("date", "start_time"))
        people = self._names(shifts + sheets)
        return [
            {
                **person,
                "shifts": [s.to_dict() for s in shifts if s.linking_id == linking_id],
                "timesheets": [t.to_dict() for t in sheets if t.linking_id == linking_id],
            }
            for linking_id, person in sorted(people.items(), key=lambda item: item[1]["name"])
        ]

    def _names(self, records: List[Any]) -> Dict[str, Dict[str, str]]:
        """Names for whoever these belong to, including anyone who has left."""
        wanted = {r.linking_id for r in records}
        found = {p["linking_id"]: p for p in self._find_people({
            "company_id": self.viewer["company_id"], "linking_id": {"$in": sorted(wanted)}})} if wanted else {}
        return {
            linking_id: {
                "name": self._name(found.get(linking_id, {})) or "Name not found",
                "work_area_name": found.get(linking_id, {}).get("work_area_name") or "",
            }
            for linking_id in wanted
        }

    # ----- The viewer's own -----
    def send(self, data: Any) -> Dict[str, Any]:
        """Send a new timesheet, for a shift or for work that wasn't rostered."""
        data = self._details(data)
        sheet = Timesheet(**self._mine())
        shift_id = data.get("shift_id")
        if shift_id:
            shift = Shift.objects(id=shift_id, **self._mine(), **WORKED).first() if _is_id(shift_id) else None
            if not shift:
                raise LookupError("This shift is no longer on your roster. Reload the page.")
            if Timesheet.objects(**self._mine(), shift_id=shift_id).first():
                raise ValueError("You've already sent a timesheet for this shift")
            sheet.shift_id, sheet.date = shift_id, shift.date
            place = {field: getattr(shift, field) for field in PLACE}
        else:
            place = _scope(self.viewer, PLACE)
            if not place:
                raise NotAllowedError("Your staff record needs a venue and work area to send a timesheet")
        for field, value in place.items():
            setattr(sheet, field, value)
        self._fill(sheet, data)
        sheet.updated_at = utc_naive()
        try:
            sheet.save()
        except NotUniqueError:
            raise ValueError("You've already sent a timesheet for this time") from None
        return sheet.to_dict()

    def update(self, timesheet_id: str, data: Any) -> Dict[str, Any]:
        """Change the viewer's own timesheet and send it again."""
        data, sheet = self._details(data), self._get_own(timesheet_id)
        self._fill(sheet, data)
        values = {field: getattr(sheet, field) for field in (
            "date", "start_time", "end_time", "break_minutes", "notes")}
        try:
            self._change(sheet, [SUBMITTED, RETURNED], **values, status=SUBMITTED, reason="")
        except NotUniqueError:
            raise ValueError("You've already sent a timesheet for this time") from None
        return sheet.reload().to_dict()

    def delete(self, timesheet_id: str) -> None:
        sheet = self._get_own(timesheet_id)
        if not Timesheet.objects(id=sheet.id, version=sheet.version, status__ne=APPROVED).delete():
            raise ValueError(CHANGED)

    def _get_own(self, timesheet_id: str) -> Timesheet:
        sheet = Timesheet.objects(id=timesheet_id, **self._mine()).first() if _is_id(timesheet_id) else None
        if not sheet:
            raise LookupError(CHANGED)
        if sheet.status == APPROVED:
            raise ValueError("This timesheet is approved. Ask your manager to send it back if it's wrong.")
        return sheet

    @staticmethod
    def _details(data: Any) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ValueError("Missing timesheet details")
        return data

    def _fill(self, sheet: Timesheet, data: Dict[str, Any]) -> None:
        if not sheet.shift_id:  # a rostered shift keeps its own date
            sheet.date = _parse_date(data.get("date"))
        if sheet.date > utc_naive() + AHEAD:
            raise ValueError("You can send a timesheet once you've worked the shift")
        self._set_times(sheet, data)  # type: ignore[arg-type]
        sheet.notes = _parse_text(data.get("notes"), "Notes")
        nearby = Timesheet.objects(**self._mine(), id__ne=sheet.id, date__gte=sheet.date - timedelta(days=1),
                                   date__lte=sheet.date + timedelta(days=1))
        for other in nearby:
            if sheet.starts_at < other.ends_at and other.starts_at < sheet.ends_at:
                raise ValueError(f"You already have a timesheet for {other.start_time} to {other.end_time} "
                                 f"on {other.date.strftime('%d/%m/%Y')}")

    # ----- The team's -----
    def approve(self, data: Any) -> Dict[str, int]:
        """Approve timesheets, each as the viewer saw it. Any changed or removed since are left out."""
        wanted = self._details(data).get("timesheets")
        if not isinstance(wanted, list) or not 0 < len(wanted) <= MAX_WAITING:
            raise ValueError("Choose the timesheets to approve")
        found = [(self._find_team(item), item["version"]) for item in wanted]  # all checked before any is approved
        approved = sum(self._review(sheet, version, [SUBMITTED], status=APPROVED, reason="")
                       for sheet, version in found if sheet)
        return {"approved": approved, "changed": len(wanted) - approved}

    def send_back(self, timesheet_id: str, data: Any) -> Dict[str, Any]:
        """Send one back, approved or not, so its owner can correct it."""
        data = self._details(data)
        sheet = self._find_team({"id": timesheet_id, "version": data.get("version")})
        if not sheet:
            raise LookupError(CHANGED)
        reason = _parse_text(data.get("reason"), "The reason")
        if not reason:
            raise ValueError("Say what needs to change")
        if not self._review(sheet, data["version"], [SUBMITTED, APPROVED], status=RETURNED, reason=reason):
            raise ValueError(CHANGED)
        return sheet.reload().to_dict()

    def _find_team(self, item: Any) -> Optional[Timesheet]:
        """One the viewer may review, or None if it's gone."""
        if not isinstance(item, dict) or type(item.get("version")) is not int:
            raise ValueError("Choose the timesheets to approve")
        sheet = Timesheet.objects(
            id=item["id"], company_id=self.viewer["company_id"]).first() if _is_id(item.get("id")) else None
        if not sheet:
            return None
        if sheet.linking_id == self.viewer["linking_id"]:
            raise NotAllowedError("Someone else has to approve your own timesheet")
        if not _within(self.approve_scope, {field: getattr(sheet, field) for field in PLACE}):
            raise NotAllowedError("You can't approve this timesheet")
        return sheet

    def _review(self, sheet: Timesheet, version: int, statuses: List[str], **values: Any) -> int:
        """1 if it was still the version the viewer saw, otherwise 0 and nothing changes."""
        return Timesheet.objects(id=sheet.id, version=version, status__in=statuses).update_one(
            **values, reviewed_by=self.viewer["payroll_id"], reviewed_at=utc_naive(), inc__version=1)

    @staticmethod
    def _change(sheet: Timesheet, statuses: List[str], **values: Any) -> None:
        if not Timesheet.objects(id=sheet.id, version=sheet.version, status__in=statuses).update_one(
                **values, updated_at=utc_naive(), inc__version=1):
            raise ValueError(CHANGED)


def _is_id(value: Any) -> bool:
    return isinstance(value, str) and ObjectId.is_valid(value)


SERVICE_EXPORTS = {"TimesheetService": TimesheetService}
