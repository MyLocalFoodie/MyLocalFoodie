"""
Costs against target: what each venue spends on food, drinks, wages and other things,
as a share of its sales.

Costs belong to a work area. Food is always the kitchen's, and drinks (coffee too) are always
front of house's. Wages and other costs say which they're for.

Who can see, enter and set targets for each is in app/modules/auth/permissions_system_module.py.
A kitchen's managers only deal with the kitchen's costs, and front of house the same. Wages are
for senior management and above, which in a kitchen is Sous Chef.

Kitchen and front of house wages are worked out from approved timesheets and salaries (see wages.py).
Wages that someone enters replace them for the days they cover. One that covers a single day replaces
its whole week, as it may be a pay run. Everyone who sees wages also sees what an hour costs, so hourly
pay isn't hidden from them. Salaries are left out if the only one, besides the viewer's own, is
somebody's the viewer can't see.

Costs are entered without tax, but takings include it, so it's taken out of the takings
before they're compared. Everything the kitchen spends is a share of food sales, and everything
front of house spends is a share of drink sales. Other work areas don't sell anything, so theirs
is a share of all takings. A week with takings that aren't split into food and drinks has no
share for the kitchen or front of house, as it would be too high. Costs are what was bought, as stock on hand isn't counted.
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from datetime import datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction
from typing import Any, Callable, Dict, List, NamedTuple, Optional
from uuid import uuid4

from bson import ObjectId
from mongoengine.queryset.visitor import Q

from app.clock import utc_naive
from app.models.costs.costs_models import AREAS, HAND, SPREADSHEET, TYPES, Cost, CostTargets
from app.models.takings.takings_models import Takings
from app.modules.auth import DEPARTMENTS
from app.services.costs.wages import Wages, WorkedOut
from app.services.takings.spreadsheets import MAX_NOTE, read_costs
from app.services.takings.takings_services import (
    MAX_CENTS, NotAllowedError, VenueFigures, _cents, _check_past, _date, _day, _money)

logger = logging.getLogger(__name__)

SERVICE_NAMESPACE = "costs"
SERVICE_PRIORITY = 100

WEEKS_SHOWN = 5  # finished weeks, besides this one
COVERS = (1, 7, 14)  # days
MAX_LISTED, MAX_PREVIEW = 300, 100
WEEK = timedelta(days=7)
SALES = {"BOH": ("food_cents", "food sales"), "FOH": ("drinks_cents", "drink sales")}
ALL_SALES = ("cents", "takings")


class Line(NamedTuple):
    """One thing costs are added up for, such as kitchen wages."""
    type: str
    area: str  # empty for wages and other costs entered before costs were split by work area

    @property
    def key(self) -> str:
        return self.type if self.type in AREAS else f"{self.type}_{self.area}"

    @property
    def name(self) -> str:
        if self.type in AREAS:
            return TYPES[self.type]
        what = "wages" if self.type == "wages" else "other costs"
        return f"{DEPARTMENTS[self.area]} {what}" if self.area else f"{what.capitalize()} with no work area"


def _line(type_: str, area: Optional[str]) -> Line:
    return Line(type_, AREAS.get(type_) or area or "")


def _round(value: Fraction, places: str = "1") -> Decimal:
    return (Decimal(value.numerator) / Decimal(value.denominator)).quantize(Decimal(places), ROUND_HALF_UP)


def _tenths(value: Any) -> Optional[int]:
    """A target such as "32.5" in tenths of a percent, or None for no target."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            raise InvalidOperation
        tenths = Decimal(re.sub(r"[%\s]", "", str(value))) * 10
        if not tenths.is_finite() or not 0 < tenths <= 1000 or tenths != int(tenths):
            raise InvalidOperation
    except InvalidOperation:
        raise ValueError("Targets go from 0.1 to 100, with one decimal place at most") from None
    return int(tenths)


class CostsService(VenueFigures):
    """Costs for one signed-in person."""

    WHAT = "costs"

    SEE = "costs.see"

    def __init__(self, payroll_id: Optional[str]):
        super().__init__(payroll_id)
        self.areas = self.access.departments("costs.see")
        self.lines = self._lines("costs.see")
        self.target_lines = [line for line in self._lines("costs.set_targets") if line in self.lines and line.area]
        if not self.lines:
            raise NotAllowedError("Only managers and finance can see costs")

    def _lines(self, permission: str) -> List[Line]:
        """The lines a permission covers, by work area."""
        areas, wages = self.access.departments(permission), self.access.departments("wages.see")
        lines = [Line(type_, area) for area in areas for type_ in TYPES
                 if AREAS.get(type_, area) == area and (type_ != "wages" or area in wages)]
        if len(areas) == len(DEPARTMENTS):
            lines += [Line(type_, "") for type_ in TYPES if type_ not in AREAS and (type_ != "wages" or wages)]
        return lines

    def _costs(self, **query: Any):
        """Costs on the lines the viewer can see."""
        seen = Q(type__in=[line.type for line in self.lines if line.type in AREAS])
        for type_ in TYPES:
            areas = [line.area for line in self.lines if line.type == type_ and type_ not in AREAS]
            if areas:
                seen |= Q(type=type_, area__in=areas)
            if "" in areas:
                seen |= Q(type=type_, area__exists=False)
        return Cost.objects(Q(**query) & seen)

    # ----- Reading -----
    def get_overview(self, today: Any, venue_id: Optional[str] = None) -> Dict[str, Any]:
        """Everything on the costs page."""
        day = _date(today)
        place = self._place(venue_id or self._own_venue())
        recent = self._costs(**place, date__gt=day - WEEK * WEEKS_SHOWN)
        return {
            **self._figures(place, day),
            "venue_id": place["venue_id"],
            "venues": [{"id": key, "name": name} for key, name in self._venues().items()],
            "types": [{"id": type_, "name": name, "areas": [
                {"id": line.area, "name": DEPARTMENTS[line.area]} for line in self.lines if line.type == type_ and line.area]}
                for type_, name in TYPES.items() if any(line.type == type_ and line.area for line in self.lines)],
            "covers": list(COVERS),
            "costs": [self._cost_details(cost) for cost in recent.order_by("-date", "-_id").limit(MAX_LISTED)],
            "costs_count": recent.count(),
            "areas": [{"id": area, "name": name} for area, name in self.areas.items()],
            "target_lines": [{"key": line.key, "name": line.name} for line in self.target_lines],
        }

    def get_summary(self, today: Any) -> Dict[str, Any]:
        """The figures on the dashboard, for the viewer's own venue if they have one."""
        venue_id = self._own_venue()
        figures = self._figures(self._place(venue_id), _date(today))
        figures.pop("weeks")
        return {**figures, "venue_id": venue_id}

    def _figures(self, place: Dict[str, str], today: datetime) -> Dict[str, Any]:
        weeks = self._weeks(place, today)
        latest = next((week for week in weeks if week["finished"]
                       and any(cost["percent"] is not None for cost in week["costs"])), None)
        country = self._country()
        return {
            "currency": country["currency"],
            "tax": country["sales_tax_label"],
            "on_top": f"{country['pension_rate'] * 100:f}".rstrip("0").rstrip(".") + f"% {country['pension_label'].lower()}",
            "targets": self._targets(place),
            "weeks": weeks,
            # The latest finished week with something to compare. This week isn't over, so it can't be judged yet.
            "latest": latest,
            # Costs and takings are there, but not how much was food and how much was drinks
            "needs_split": not latest and any(
                week["finished"] and cost["amount"] is not None and week["sales"][cost["area"]]["unsplit"]
                for week in weeks for cost in week["costs"]),
        }

    def _weeks(self, place: Dict[str, str], today: datetime) -> List[Dict[str, Any]]:
        """Each week from Monday to Sunday, newest first."""
        monday = today - timedelta(days=today.weekday())
        first = monday - WEEK * WEEKS_SHOWN
        takings = {t.date: t for t in Takings.objects(**place, date__gte=first, date__lt=monday + WEEK, complete=True)}
        costs = list(self._costs(**place, date__gte=first, date__lt=monday + WEEK + timedelta(days=max(COVERS))))
        rate = self._country()["sales_tax_rate"]
        worked_out = self._worked_out(place, first, today)
        targets = self._targets(place)
        weeks = []
        for start in (monday - WEEK * n for n in range(WEEKS_SHOWN + 1)):
            end = start + timedelta(days=6)
            days = [day for day in takings if start <= day <= end]
            sales = {}
            for area in {line.area for line in self.lines} | {""}:
                field, name = SALES.get(area, ALL_SALES)
                known = [takings[day][field] for day in days if takings[day][field] is not None]
                sales[area] = {"name": name, "days": len(known), "unsplit": len(days) - len(known), "net": Fraction(sum(known)) / (1 + Fraction(rate))}
            spent: Dict[Line, Fraction] = {}
            wages = worked_out(start)
            for cost in costs:
                begins = cost.date - timedelta(days=cost.days - 1)
                overlap = (min(cost.date, end) - max(begins, start)).days + 1
                if overlap > 0:
                    line = _line(cost.type, cost.area)
                    spent[line] = spent.get(line, Fraction(0)) + Fraction(cost.cents * overlap, cost.days)
            entered = set(spent)
            for line, found in wages.items():
                if found.cents is not None:
                    spent[line] = spent.get(line, Fraction(0)) + found.cents
            weeks.append({
                "start": _day(start), "end": _day(end), "finished": end < today,
                "takings": _money(int(_round(sales[""]["net"]))) if days else None, "takings_days": len(days),
                "sales": {area: {"name": found["name"], "days": found["days"], "unsplit": found["unsplit"],
                                 "amount": _money(int(_round(found["net"]))) if found["days"] else None}
                          for area, found in sales.items()},
                "costs": [{
                    **self._compare(
                        line, spent.get(line), Fraction(0) if sales[line.area]["unsplit"] else sales[line.area]["net"],
                        targets.get(line.key)),
                    **(self._where_from(wages[line], entered=line in entered) if line in wages else {}),
                } for line in self.lines],
            })
        # Most venues have no costs for guest services or administration
        used = {cost["key"] for week in weeks for cost in week["costs"] if cost["amount"] is not None or cost["target"] is not None}
        for week in weeks:
            week["costs"] = [cost for cost in week["costs"]
                             if cost["key"] in used or cost["area"] in ("BOH", "FOH") or len(self.areas) == 1]
        return weeks

    def _worked_out(self, place: Dict[str, str], first: datetime, today: datetime) -> Callable[[datetime], Dict[Line, WorkedOut]]:
        """Gives the wages worked out for the week starting on a day, up to yesterday, where none were entered."""
        lines = [line for line in self.lines if line.type == "wages" and line.area in SALES]
        if not lines:
            return lambda start: {}
        wages = Wages(self.db, place, first, today - timedelta(days=1), self._country()["pension_rate"])
        # Every work area's, as wages from before the split could be anyone's and not everyone can see them
        entered = list(Cost.objects(**place, type="wages", date__gte=first))

        def week(start: datetime) -> Dict[Line, WorkedOut]:
            days = {day for day in (start + timedelta(days=n) for n in range(7)) if day < today}
            found = {}
            for line in lines:
                left = set(days)
                for cost in entered:
                    if cost.area in (line.area, "", None):
                        begins, ends = cost.date - timedelta(days=cost.days - 1), cost.date
                        if cost.days == 1:
                            begins = cost.date - timedelta(days=cost.date.weekday())
                            ends = begins + timedelta(days=6)
                        left -= {day for day in left if begins <= day <= ends}
                found[line] = wages.work_out(line.area, left)
                if self._gives_away_a_salary(found[line]):
                    found[line] = found[line]._replace(cents=found[line].hourly, private=True)
            return found
        return week

    def _gives_away_a_salary(self, found: WorkedOut) -> bool:
        """Whether the viewer could tell what someone else's salary is, and isn't allowed to know."""
        return (len(found.salaried - {self.viewer.get("linking_id")}) == 1
                and not self.access.can("staff.see_pay") and not self.access.can("payslips.issue"))

    def _where_from(self, found: WorkedOut, entered: bool) -> Dict[str, Any]:
        worked_out = found.cents is not None
        return {
            "source": "both" if entered and worked_out else "timesheets" if worked_out else "entered" if entered else None,
            "left_out": found.left_out, "private": found.private,
            "per_hour": str(_round(found.hourly / found.hours / 100, "0.01")) if found.hours else None,
            # Targets are for all wages, so wages without salaries can't be judged against one
            **({"over": None, "over_amount": None} if found.private else {}),
        }

    @staticmethod
    def _compare(line: Line, spent: Optional[Fraction], net: Fraction, target: Optional[float]) -> Dict[str, Any]:
        """Anything that isn't known is None, never zero."""
        percent = None if spent is None or net <= 0 else _round(spent / net * 100, "0.1")
        known = percent is not None and target is not None
        goal = Decimal(str(target)) if known else None
        return {
            "key": line.key, "type": line.type, "area": line.area, "name": line.name, "area_name": DEPARTMENTS.get(line.area, ""),
            "target": target,
            "amount": None if spent is None else _money(int(_round(spent))),
            "percent": None if percent is None else float(percent),
            "over": float(percent - goal) if known else None,  # points; below zero is under target
            "over_amount": _money(int(_round(spent - net * Fraction(goal) / 100))) if known else None,
        }

    def _targets(self, place: Dict[str, str]) -> Dict[str, float]:
        saved = CostTargets.objects(**place).first()
        return {line.key: saved.targets[line.key] / 10 for line in self.lines if saved and saved.targets.get(line.key)}

    # ----- Entering -----
    def enter(self, data: Any) -> Dict[str, Any]:
        data = self._details(data)
        cost = Cost(**self._place(data.get("venue_id")), source=HAND)
        return self._save(cost, data)

    def change(self, cost_id: str, data: Any) -> Dict[str, Any]:
        return self._save(self._find(cost_id), self._details(data))

    def _save(self, cost: Cost, data: Dict[str, Any]) -> Dict[str, Any]:
        if data.get("type") not in list(TYPES):
            raise ValueError("Choose food, drinks, wages or other")
        line = self._allowed(data["type"], data.get("area"))
        days = data.get("days", 1)
        if isinstance(days, bool) or days not in COVERS:
            raise ValueError("Choose how long this cost covers")
        note = data.get("note") or ""
        if not isinstance(note, str) or len(note.strip()) > MAX_NOTE:
            raise ValueError(f"Notes can have up to {MAX_NOTE} characters")
        cents = _cents(data.get("amount"), "cost", 1 - MAX_CENTS)
        if not cents:
            raise ValueError("Enter an amount other than 0")
        cost.type, cost.area, cost.days, cost.note, cost.cents = line.type, line.area, int(days), note.strip(), cents
        cost.date = _check_past(_date(data.get("date")))
        cost.entered_by, cost.updated_at = self._name(), utc_naive()
        cost.save()
        return self._cost_details(cost)

    def remove(self, cost_id: str) -> Dict[str, Any]:
        cost = self._find(cost_id)
        cost.delete()
        logger.info("A cost at %s was removed by %s", cost.venue_id, self.viewer.get("linking_id"))
        return {"removed": 1}

    def remove_import(self, import_id: str, venue_id: Optional[str] = None) -> Dict[str, Any]:
        """Undo a whole spreadsheet."""
        place = self._place(venue_id)
        costs = Cost.objects(**place, import_id=import_id, source=SPREADSHEET)
        if any(_line(cost.type, cost.area) not in self.lines for cost in costs):
            raise NotAllowedError("This spreadsheet has costs in it that you can't see, so you can't remove it all")
        removed = costs.delete()
        if not removed:
            raise LookupError("This spreadsheet's costs are already gone")
        logger.info("%s imported cost(s) at %s were removed by %s", removed, place["venue_id"], self.viewer.get("linking_id"))
        return {"removed": removed}

    def read_spreadsheet(self, name: str, content: bytes, form: Dict[str, Any], save: bool = False) -> Dict[str, Any]:
        """What a spreadsheet would add, and the change itself if save is True."""
        place = self._place(form.get("venue_id"))
        try:
            dates, amounts, notes = (int(form[key]) if form.get(key) else None
                                     for key in ("date_column", "amount_column", "note_column"))
            area = form.get("area") or ""
            area_column = int(area[7:]) if area.startswith("column:") else None
            days = int(form.get("wage_days") or 1)
        except ValueError:
            raise ValueError("Choose one of the columns in this file") from None
        if days not in COVERS:
            raise ValueError("Choose how long each wage line covers")
        if area and area_column is None and area not in self.areas:
            raise ValueError("Choose one of your work areas")
        if form.get("type") in TYPES and not any(line.type == form["type"] for line in self.lines):
            raise self._refusal(form["type"])
        found = read_costs(name, content, dates, amounts, form.get("type") or None, notes, area_column)
        if area and area_column is None:
            found["area_column"] = None
        # A work area named in the file comes first. If you only look after one, lines that don't say are for it.
        rest = area if area in self.areas else next(iter(self.areas)) if len(self.areas) == 1 else ""
        lines, needs_area, left_out = [], 0, 0
        for line in found.pop("lines"):
            key = _line(line["type"], line["area"] or rest)
            line["area"] = key.area
            if key not in self.lines:
                left_out += 1
            elif not key.area:
                needs_area += 1
            else:
                lines.append(line)
        lines.sort(key=lambda line: line["date"])
        for line in lines:
            line["date"] = _check_past(datetime.combine(line["date"], time()))
            line["days"] = days if line["type"] == "wages" else 1

        # Adding the same file again, or a newer export with old lines in it, mustn't count anything twice
        key = lambda line: (line["date"], _line(line["type"], line["area"]), line["cents"], line["note"].lower())  # noqa: E731
        entered = Counter(key({"date": c.date, "type": c.type, "area": c.area, "cents": c.cents, "note": c.note})
                          for c in self._costs(**place, date__in=list({line["date"] for line in lines}))) if lines else Counter()
        new = []
        for line in lines:
            if entered[key(line)]:
                entered[key(line)] -= 1
            else:
                new.append(line)
        import_id = ""
        if save:
            if not new:
                raise ValueError("There are no new costs in this file")
            import_id = uuid4().hex
            shared = {**place, "source": SPREADSHEET, "import_id": import_id, "entered_by": self._name()}
            Cost.objects.insert([Cost(**line, **shared) for line in new], load_bulk=False)
            logger.info("%s cost(s) imported for %s by %s", len(new), place["venue_id"], self.viewer.get("linking_id"))
        totals = Counter()
        for line in new:
            totals[_line(line["type"], line["area"])] += line["cents"]
        return {
            **found, "saved": save, "import_id": import_id, "wage_days": days,
            "count": len(new), "already_entered": len(lines) - len(new),
            "area": area if area in self.areas else None if found["area_column"] is None else f"column:{found['area_column']}",
            "needs_area": needs_area, "left_out": left_out,
            "totals": [{"key": line.key, "name": line.name, "amount": _money(totals[line])} for line in self.lines if line in totals],
            "lines": [{"date": _day(line["date"]), "type": line["type"], "name": _line(line["type"], line["area"]).name, "amount": _money(line["cents"]), "note": line["note"]}
                      for line in new[:MAX_PREVIEW]],
        }

    def set_targets(self, data: Any) -> Dict[str, Any]:
        """Change some of a venue's targets. An empty one is removed, and any not mentioned stay as they are."""
        data = self._details(data)
        place = self._place(data.get("venue_id"))
        if not self.target_lines:
            raise NotAllowedError("Only senior management and finance can set targets")
        targets = self._details(data.get("targets"))
        if not targets or not set(targets) <= {line.key for line in self.target_lines}:
            raise NotAllowedError("You can only set targets for your own work area")
        targets = {key: _tenths(value) for key, value in targets.items()}
        change = {"$set": {"set_by": self._name(), "updated_at": utc_naive(),
                           **{f"targets.{key}": tenths for key, tenths in targets.items() if tenths}}}
        if None in targets.values():
            change["$unset"] = {f"targets.{key}": "" for key, tenths in targets.items() if not tenths}
        CostTargets.objects(**place).update_one(__raw__=change, upsert=True)
        return {"targets": self._targets(place)}

    # ----- Rules -----
    def _refusal(self, type_: str) -> NotAllowedError:
        if type_ == "wages":
            return NotAllowedError("Only senior management and finance can enter wages")
        return NotAllowedError(f"{TYPES[type_]} costs belong to another work area")

    def _allowed(self, type_: str, area: Any) -> Line:
        """The line a cost goes on, if the viewer can enter it."""
        allowed = [line for line in self.lines if line.type == type_ and line.area]
        if not allowed:
            raise self._refusal(type_)
        if type_ in AREAS or (not area and len(allowed) == 1):
            return allowed[0]
        line = next((line for line in allowed if line.area == area), None)
        if not line:
            raise ValueError("Choose which work area this cost is for")
        return line

    def _find(self, cost_id: Any) -> Cost:
        """A cost at a venue the viewer can see. Any other gets the same answer as one that doesn't exist."""
        cost = self._costs(id=cost_id, company_id=self.company_id,
                           venue_id__in=list(self._venues())).first() if ObjectId.is_valid(cost_id) else None
        if not cost:
            raise LookupError("This cost isn't here any more")
        return cost

    @staticmethod
    def _cost_details(cost: Cost) -> Dict[str, Any]:
        return {"id": str(cost.id), "type": cost.type, "area": cost.area, "name": _line(cost.type, cost.area).name, "date": _day(cost.date), "days": cost.days,
                "amount": _money(cost.cents), "note": cost.note, "by": cost.entered_by, "source": cost.source,
                "import_id": cost.import_id}
