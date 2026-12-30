"""
Who may use Maestro chat, and how much may be spent on it each month.

- Chat starts on for management and above, and off for everyone else.
- Each person has a monthly allowance, and each venue has a budget. When either is
  used up, chat stops for the rest of the month. Amounts are in US dollars, as the
  AI providers charge. The last answer can go slightly over.

| Role level              | People they can change                 | Venue budgets |
|-------------------------|----------------------------------------|---------------|
| Executive (EXE)         | everyone below them, and themselves    | every venue   |
| Senior management (SRM) | lower levels in their venue            | their venue   |
| Management (MGT)        | lower levels in their venue            | view only     |

They see what each of those people spent, but never what anyone asked.
"""
from __future__ import annotations

from app.clock import utc_naive
import math
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, Iterator, List, Optional
from zoneinfo import ZoneInfo

from app.models.chatbot.maestro_models import MaestroPersonSetting, MaestroUsage, MaestroVenueBudget
from app.services.maestro.maestro_costs import Meter
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db

SERVICE_NAMESPACE = "maestro_access"
SERVICE_PRIORITY = 100

# Role levels from lowest to highest. Any other level ranks as an employee.
RANKS = {"SDM": 1, "DPM": 2, "MGT": 3, "SRM": 4, "EXE": 5}
MANAGEMENT, SENIOR, EXECUTIVE = 3, 4, 5

PERSON_LIMIT, VENUE_LIMIT = 5.0, 50.0  # until someone changes them
MAX_PERSON_LIMIT, MAX_VENUE_LIMIT = 1_000, 10_000
HOLD = 0.25  # counted while a question is being answered, so several at once can't slip past

ACTIVE = {"status": {"$ne": "inactive"}}
STAFF_FIELDS = {"_id": 0, **dict.fromkeys((
    "payroll_id", "linking_id", "first_name", "last_name", "preferred_name", "role_id", "role_name",
    "company_id", "venue_id", "venue_name"), 1)}


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


def _month() -> str:
    return datetime.now(ZoneInfo("Australia/Sydney")).strftime("%Y-%m")


def _rank(person: Dict[str, Any]) -> int:
    return RANKS.get(((person.get("role_id") or "").split("-") + [""])[1], 0)


def _amount(value: Any, highest: int) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) \
            or not 0 <= value <= highest:
        raise ValueError(f"Enter an amount from 0 to {highest:,}")
    return round(float(value), 2)


class MaestroAccessService:
    """Maestro access for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        self.users = _get_db()[USERS_COLLECTION]
        # Loaded each time, so a role change or deactivation applies straight away
        viewer = self.users.find_one({"payroll_id": payroll_id, **ACTIVE}, STAFF_FIELDS) if payroll_id else None
        if not viewer or not viewer.get("linking_id") or not viewer.get("company_id"):
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.viewer = viewer
        self.rank = _rank(viewer)

    # ----- Using chat -----
    def status(self) -> Dict[str, Any]:
        """What the chat page needs to know."""
        try:
            self.check()
            message = None
        except NotAllowedError as exc:
            message = str(exc)
        return {"allowed": message is None, "message": message, "can_manage": self.rank >= MANAGEMENT}

    def check(self, ignore: Any = None) -> None:
        """Raise if the person can't ask a question now."""
        person = self._person(self.viewer, MaestroPersonSetting.objects(person_id=self.viewer["linking_id"]).first())
        if not person["enabled"]:
            raise NotAllowedError("Maestro isn't switched on for you. Ask a manager if you need it.")
        used = MaestroUsage.objects(id__ne=ignore, month=_month())
        if used.filter(person_id=self.viewer["linking_id"]).sum("cost") >= person["limit"]:
            raise NotAllowedError("You've used your Maestro allowance for this month. It starts again on the 1st, "
                                  "or a manager can raise it.")
        venue_id = self.viewer.get("venue_id") or ""
        if used.filter(company_id=self.viewer["company_id"], venue_id=venue_id).sum("cost") >= self._budget(venue_id):
            raise NotAllowedError("Your venue has used its Maestro budget for this month. It starts again on the "
                                  "1st, or senior management can raise it.")

    @contextmanager
    def spending(self, agent: str) -> Iterator[Meter]:
        """Count what a question costs, including one that fails or is stopped part way."""
        meter = Meter()
        usage = MaestroUsage(
            person_id=self.viewer["linking_id"], company_id=self.viewer["company_id"],
            venue_id=self.viewer.get("venue_id") or "", month=_month(), agent=agent, cost=HOLD).save()
        try:
            self.check(ignore=usage.id)
            yield meter
        finally:
            if meter.cost:
                usage.update(set__cost=meter.cost)
            else:
                usage.delete()

    # ----- Managing it -----
    def overview(self, venue_id: Optional[str] = None) -> Dict[str, Any]:
        """One venue's budget, and the people there that the viewer can change."""
        self._require(MANAGEMENT)
        venues = self._venues()
        if venue_id is None:
            venue_id = self.viewer.get("venue_id") or ""
            if venue_id not in venues:
                venue_id = next(iter(venues), "")
        if venue_id not in venues:
            raise NotAllowedError("You can't see that venue")

        staff = [p for p in self._staff({"venue_id": venue_id or {"$in": [None, ""]}}) if self._can_change(p)]
        ids = [p["linking_id"] for p in staff]
        settings = {s.person_id: s for s in MaestroPersonSetting.objects(person_id__in=ids)}
        month = _month()
        spent: Dict[str, List[float]] = {}
        for usage in MaestroUsage.objects(person_id__in=ids, month=month).only("person_id", "cost"):
            spent.setdefault(usage.person_id, []).append(usage.cost)
        return {
            "month": month,
            "venue_id": venue_id,
            "venues": [{"id": k, "name": v} for k, v in venues.items()],
            "budget": self._budget(venue_id),
            "spent": round(MaestroUsage.objects(
                company_id=self.viewer["company_id"], venue_id=venue_id, month=month).sum("cost"), 2),
            "can_change_budget": self.rank >= SENIOR,
            "people": sorted(({
                **self._person(p, settings.get(p["linking_id"])),
                "questions": len(spent.get(p["linking_id"], [])),
                "spent": round(sum(spent.get(p["linking_id"], [])), 2),
            } for p in staff), key=lambda p: p["name"].lower()),
        }

    def change_person(self, person_id: str, data: Any) -> Dict[str, Any]:
        """Change "enabled", "limit" or both for one person."""
        self._require(MANAGEMENT)
        data = data if isinstance(data, dict) else {}
        person = next(iter(self._staff({"linking_id": str(person_id)})), None)
        if not person or not self._can_change(person):
            raise NotAllowedError("You can only change people below you in your venue")
        changes: Dict[str, Any] = {}
        if "enabled" in data:
            if not isinstance(data["enabled"], bool):
                raise ValueError("Choose on or off")
            changes["set__enabled"] = data["enabled"]
        if "limit" in data:
            changes["set__monthly_limit"] = _amount(data["limit"], MAX_PERSON_LIMIT)
        if not changes:
            raise ValueError("Nothing to change")
        setting = MaestroPersonSetting.objects(person_id=person["linking_id"]).modify(
            upsert=True, new=True, set__company_id=self.viewer["company_id"],
            set__changed_by=self.viewer["linking_id"], set__changed_at=utc_naive(), **changes)
        return self._person(person, setting)

    def change_budget(self, data: Any) -> Dict[str, Any]:
        """Change the budget of "venue_id" to "limit"."""
        self._require(SENIOR)
        data = data if isinstance(data, dict) else {}
        venue_id = data.get("venue_id")
        if not isinstance(venue_id, str) or venue_id not in self._venues():
            raise NotAllowedError("You can only change your own venue's budget")
        limit = _amount(data.get("limit"), MAX_VENUE_LIMIT)
        MaestroVenueBudget.objects(company_id=self.viewer["company_id"], venue_id=venue_id).update_one(
            upsert=True, set__monthly_limit=limit,
            set__changed_by=self.viewer["linking_id"], set__changed_at=utc_naive())
        return {"budget": limit}

    # ----- Rules -----
    def _require(self, rank: int) -> None:
        if self.rank < rank:
            raise NotAllowedError("Only senior management can change a venue's budget" if rank == SENIOR
                                  else "Only management can see this page")

    def _can_change(self, person: Dict[str, Any]) -> bool:
        """For people in the viewer's company."""
        if self.rank == EXECUTIVE:
            return _rank(person) < EXECUTIVE or person["linking_id"] == self.viewer["linking_id"]
        return bool(self.viewer.get("venue_id")) and person.get("venue_id") == self.viewer["venue_id"] \
            and _rank(person) < self.rank

    def _venues(self) -> Dict[str, str]:
        """The venues the viewer manages. "" is for people who have no venue."""
        if self.rank != EXECUTIVE:
            venue_id = self.viewer.get("venue_id")
            return {venue_id: self.viewer.get("venue_name") or venue_id} if venue_id else {}
        venues: Dict[str, str] = {}
        for person in self._staff({}):
            venue_id = person.get("venue_id") or ""
            venues.setdefault(venue_id, (person.get("venue_name") or venue_id) if venue_id else "No venue")
        return dict(sorted(venues.items(), key=lambda v: (not v[0], v[1])))

    def _staff(self, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        found = self.users.find({**ACTIVE, **query, "company_id": self.viewer["company_id"]}, STAFF_FIELDS)
        return [p for p in found if p.get("linking_id")]

    def _budget(self, venue_id: str) -> float:
        budget = MaestroVenueBudget.objects(company_id=self.viewer["company_id"], venue_id=venue_id).first()
        return budget.monthly_limit if budget else VENUE_LIMIT

    @staticmethod
    def _person(person: Dict[str, Any], setting: Optional[MaestroPersonSetting]) -> Dict[str, Any]:
        enabled = setting.enabled if setting else None
        limit = setting.monthly_limit if setting else None
        return {
            "id": person["linking_id"],
            "name": " ".join(filter(None, [
                person.get("preferred_name") or person.get("first_name"), person.get("last_name")])),
            "role": person.get("role_name") or "",
            "enabled": _rank(person) >= MANAGEMENT if enabled is None else enabled,
            "limit": PERSON_LIMIT if limit is None else limit,
        }


SERVICE_EXPORTS = {
    "MaestroAccessService": MaestroAccessService,
}
