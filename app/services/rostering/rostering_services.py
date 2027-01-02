"""
Roster rules: who can see and change which shifts.

These come from app/modules/auth/permissions_system_module.py, and everyone sees their own work area:

| Role level                  | Can see           | Can change        |
|-----------------------------|-------------------|-------------------|
| Executive (EXE)             | the whole company | the whole company |
| Head Chef, Chef de Cuisine, |                   |                   |
| Sous Chef, Venue Manager    |                   |                   |
| and Restaurant Manager      | venues they lead  | venues they lead  |
| Other senior mgmt. (SRM)    | the whole company | venues they lead  |
| Management, dept. (MGT/DPM) | venues they lead  | their work area   |
| Everyone else               | their work area   | nothing           |

Draft shifts are only visible to people who can change them.
"""
from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any, Dict, List, Optional

from bson import ObjectId
from bson.errors import InvalidId

from app.models.roster.roster_models import DRAFT, PUBLISHED, TIME_PATTERN, Shift
from app.modules.auth import COMPANY, VENUE, WORK_AREA, Access
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db

SERVICE_NAMESPACE = "rostering"
SERVICE_PRIORITY = 100

PLACE = ("company_id", "venue_id", "work_area_id")
REACH = {COMPANY: PLACE[:1], VENUE: PLACE[:2], WORK_AREA: PLACE}

STAFF_FIELDS = (
    "linking_id", "first_name", "last_name", "preferred_name", "role_id", "role_name",
    "company_id", "venue_id", "venue_name", "other_venue_ids", "work_area_id", "work_area_name", "status",
)
ACTIVE = {"status": {"$ne": "inactive"}}
MAX_NOTES = 500


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


def _scope(viewer: Dict[str, Any], fields: Optional[tuple]) -> Optional[Dict[str, Any]]:
    """The viewer's own values for these fields, or None if any is missing."""
    scope = {field: viewer.get(field) for field in fields or ()}
    return scope if scope and all(scope.values()) else None


def _within(scope: Optional[Dict[str, Any]], record: Dict[str, Any]) -> bool:
    return scope is not None and all(
        record.get(k) in v["$in"] if isinstance(v, dict) else record.get(k) == v for k, v in scope.items())


def _parse_date(value: Any) -> datetime:
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        raise ValueError("Choose a valid date") from None


def _parse_text(value: Any, label: str) -> str:
    value = value or ""
    if not isinstance(value, str) or len(value) > MAX_NOTES:
        raise ValueError(f"{label} can be up to {MAX_NOTES} characters")
    return value.strip()


class RosterService:
    """Roster actions for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        self.db = _get_db()
        self.users = self.db[USERS_COLLECTION]
        # Loaded each time, so a role change or deactivation applies straight away
        viewer = self._find_person({"payroll_id": payroll_id}) if payroll_id else None
        if not viewer:
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.viewer = viewer
        self.view_scope = self._reach("rosters.see", WORK_AREA)
        self.edit_scope = self._reach("rosters.change")

    def _reach(self, permission: str, default: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """The places the viewer has this permission for, as a query, or None."""
        access = Access(self.viewer)
        name = access.scope(permission) or default
        scope = _scope(self.viewer, REACH.get(name))
        if scope and name == VENUE:  # someone can lead several venues
            scope["venue_id"] = {"$in": access.venues}
        return scope

    # ----- Reading -----
    def get_week(
        self, start: Any, venue_id: Optional[str] = None, work_area_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """One venue's roster for the 7 days from `start`."""
        if not self.view_scope:
            raise NotAllowedError("Your staff record needs a venue and work area to see a roster")
        first_day = _parse_date(start)
        staff = self._find_people({**self.view_scope, **ACTIVE})

        places = staff + self._places_without_staff(staff)
        venues = {p["venue_id"]: p.get("venue_name") for p in places if p.get("venue_id")}
        if venue_id and venue_id not in venues:
            raise NotAllowedError("You can't see that venue's roster")
        if not venue_id:
            own = self.viewer.get("venue_id")
            venue_id = own if own in venues else next(iter(venues), None)
        areas = {
            p["work_area_id"]: p.get("work_area_name")
            for p in places if p.get("venue_id") == venue_id and p.get("work_area_id")
        }
        if work_area_id and work_area_id not in areas:
            raise NotAllowedError("You can't see that work area's roster")

        place = {**self.view_scope, "venue_id": venue_id}  # one of theirs, as checked above
        if work_area_id:
            place["work_area_id"] = work_area_id
        shifts = [
            s for s in self._shifts_between(first_day, first_day + timedelta(days=7), **place)
            if s.status == PUBLISHED or self._can_edit(s)
        ]

        # Include anyone who has moved or left but still has a shift here this week
        people = [p for p in staff if _within(place, p)]
        listed = {p["linking_id"] for p in people}
        others = {s.linking_id for s in shifts if s.linking_id} - listed
        if others:
            people += self._find_people({
                "company_id": self.viewer["company_id"], "linking_id": {"$in": sorted(others)}})

        return {
            "venue_id": venue_id,
            "venues": [{"id": k, "name": v or k} for k, v in venues.items()],
            "work_areas": [
                {"id": k, "name": v or k, "can_edit": _within(
                    self.edit_scope, {**self.viewer, "venue_id": venue_id, "work_area_id": k})}
                for k, v in areas.items()
            ],
            "staff": [
                {
                    "linking_id": p["linking_id"],
                    "name": self._name(p),
                    "role_name": p.get("role_name") or "",
                    "work_area_name": p.get("work_area_name") or "",
                    "can_edit": p.get("status") != "inactive" and self._can_roster(p),
                }
                for p in people
            ],
            "shifts": [{**s.to_dict(), "can_edit": self._can_edit(s)} for s in shifts],
        }

    def get_my_week(self, start: Any) -> Dict[str, Any]:
        """The viewer's own published shifts, and open shifts in their work area."""
        first_day = _parse_date(start)
        week = (first_day, first_day + timedelta(days=7))
        company = {"company_id": self.viewer["company_id"], "status": PUBLISHED}
        linking_id, area = self.viewer.get("linking_id"), _scope(self.viewer, PLACE)
        mine = self._shifts_between(*week, **company, linking_id=linking_id) if linking_id else []
        open_shifts = self._shifts_between(*week, **{**company, **area}, linking_id=None) if area else []
        return {
            "shifts": [s.to_dict() for s in mine],
            "open_shifts": [s.to_dict() for s in open_shifts],
        }

    # ----- Changing -----
    def create_shift(self, data: Any) -> Dict[str, Any]:
        return self._save(Shift(), data)

    def update_shift(self, shift_id: str, data: Any) -> Dict[str, Any]:
        return self._save(self._get_editable(shift_id), data)

    def delete_shift(self, shift_id: str) -> None:
        self._get_editable(shift_id).delete()

    def _get_editable(self, shift_id: str) -> Shift:
        try:
            shift = Shift.objects(
                id=ObjectId(shift_id), company_id=self.viewer["company_id"]).first()
        except InvalidId:
            shift = None
        if not shift:
            raise LookupError("This shift no longer exists. Reload the roster.")
        if not self._can_edit(shift):
            raise NotAllowedError("You can't change this shift")
        return shift

    def _save(self, shift: Shift, data: Any) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ValueError("Missing shift details")
        linking_id = data.get("linking_id") or None
        if linking_id is not None and not isinstance(linking_id, str):
            raise ValueError("Choose a staff member")

        # An assigned shift belongs to that person's own venue and work area. If they
        # have since moved or left, their existing shifts stay theirs and stay put.
        name = ""
        if linking_id and linking_id == shift.linking_id:
            place = {field: getattr(shift, field) for field in PLACE}
            name = next(map(self._name, self._find_people({
                "company_id": self.viewer["company_id"], "linking_id": linking_id})), "")
        elif linking_id:
            place = self._find_person({
                "company_id": self.viewer["company_id"], "linking_id": linking_id})
        else:
            wanted = {k: data.get(k) for k in ("venue_id", "work_area_id")}
            if not all(isinstance(v, str) and v for v in wanted.values()):
                raise ValueError("Choose a work area")
            place = {"company_id": self.viewer["company_id"], **wanted}
            # It must be a real place: one with staff, or with shifts from when it had some
            if not (self._find_person(place) or Shift.objects(**place).first()):
                place = None
        if not place or not self._can_roster(place):
            raise NotAllowedError("You can't roster shifts there")
        name = name or self._name(place)

        shift.linking_id = linking_id
        for field in PLACE:
            setattr(shift, field, place[field])
        shift.date = _parse_date(data.get("date"))
        shift.is_rdo = data.get("is_rdo") is True
        if shift.is_rdo and not linking_id:
            raise ValueError("Choose who has the day off")
        self._set_times(shift, data)

        shift.notes = _parse_text(data.get("notes"), "Notes")
        shift.status = data.get("status")
        if shift.status not in (DRAFT, PUBLISHED):
            raise ValueError("Save the shift as a draft or publish it")

        if linking_id:
            self._check_for_clash(shift, name or "This person")
        shift.updated_by = self.viewer["payroll_id"]
        shift.updated_at = datetime.now(UTC).replace(tzinfo=None)
        shift.save()
        return {**shift.to_dict(), "can_edit": True}

    @staticmethod
    def _set_times(shift: Shift, data: Dict[str, Any]) -> None:
        shift.start_time = shift.end_time = None
        shift.break_minutes = 0
        if shift.is_rdo:
            return
        start, end = data.get("start_time"), data.get("end_time")
        if not all(isinstance(t, str) and re.match(TIME_PATTERN, t) for t in (start, end)):
            raise ValueError("Enter a start and finish time")
        if start == end:
            raise ValueError("The start and finish times can't be the same")
        break_minutes = data.get("break_minutes") or 0
        if type(break_minutes) is not int or break_minutes < 0:
            raise ValueError("Enter the break in minutes")
        shift.start_time, shift.end_time, shift.break_minutes = start, end, break_minutes
        if shift.hours <= 0:
            raise ValueError("The break is longer than the shift")

    def _check_for_clash(self, shift: Shift, name: str) -> None:
        """Refuse overlapping shifts, including overnight ones from the day before."""
        nearby = self._shifts_between(
            shift.date - timedelta(days=1), shift.date + timedelta(days=2),
            company_id=shift.company_id, linking_id=shift.linking_id)
        for other in nearby:
            if other.id == shift.id:
                continue
            if shift.is_rdo or other.is_rdo:
                # A shift that runs past midnight doesn't use up the next day
                clash = other.date == shift.date
            else:
                clash = shift.starts_at < other.ends_at and other.starts_at < shift.ends_at
            if clash:
                what = "a day off" if other.is_rdo else f"{other.start_time} to {other.end_time}"
                raise ValueError(f"{name} already has {what} on {other.date.strftime('%d/%m/%Y')}")

    # ----- Helpers -----
    def _places_without_staff(self, staff: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Venues and work areas whose staff have all left, but that still have shifts."""
        staffed = {(p.get("venue_id"), p.get("work_area_id")) for p in staff}
        found = Shift.objects(__raw__=self.view_scope).aggregate([{"$group": {"_id": {
            "venue_id": "$venue_id", "work_area_id": "$work_area_id", "status": "$status"}}}])
        empty = {
            (g["_id"]["venue_id"], g["_id"]["work_area_id"]) for g in found
            if g["_id"]["status"] == PUBLISHED
            or _within(self.edit_scope, {**self.viewer, **g["_id"]})
        } - staffed
        if not empty:
            return []

        # Staff records normally give the names, so look these up on the venues themselves
        names: Dict[Any, Any] = {p.get("venue_id"): p.get("venue_name") for p in staff}
        for venue in self.db["venue"].find({"venue_id": {"$in": sorted({v for v, _ in empty})}}):
            names[venue["venue_id"]] = venue.get("venue_name")
            for area in venue.get("workareas") or []:
                names[venue["venue_id"], area.get("work_area_id")] = area.get("work_area_name")
        return [
            {"venue_id": v, "venue_name": names.get(v),
             "work_area_id": a, "work_area_name": names.get((v, a))}
            for v, a in sorted(empty)
        ]

    def _can_edit(self, shift: Shift) -> bool:
        return _within(self.edit_scope, {field: getattr(shift, field) for field in PLACE})

    def _can_roster(self, person: Dict[str, Any]) -> bool:
        return all(person.get(f) for f in PLACE) and _within(self.edit_scope, person)

    @staticmethod
    def _shifts_between(start: datetime, end: datetime, **filters: Any) -> List[Shift]:
        return list(Shift.objects(date__gte=start, date__lt=end, **filters)
                    .order_by("date", "start_time"))

    def _find_person(self, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        fields = {"_id": 0, "payroll_id": 1, **{f: 1 for f in STAFF_FIELDS}}
        person = self.users.find_one({**query, **ACTIVE}, fields)
        return person if person and person.get("company_id") else None

    def _find_people(self, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        people = self.users.find(query, {"_id": 0, **{f: 1 for f in STAFF_FIELDS}})
        return sorted((p for p in people if p.get("linking_id")), key=self._name)

    @staticmethod
    def _name(person: Dict[str, Any]) -> str:
        first = person.get("preferred_name") or person.get("first_name") or ""
        return f"{first} {person.get('last_name') or ''}".strip()


SERVICE_EXPORTS = {"RosterService": RosterService}
