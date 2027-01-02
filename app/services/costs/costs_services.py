"""
Costs against target: what each venue spends on food, drinks, wages and other things,
as a share of its takings.

Who sees and enters costs follows takings (see takings_services.py), except that only
executives, senior management and finance see or enter wages. In a kitchen that is Sous
Chef and above, not Junior Sous Chef (MGT). The same people set the targets.

Costs are entered without tax, but takings include it, so it's taken out of the takings
before they're compared. Shares are of all takings, not just food or drink sales, as
takings aren't split up. Costs are what was bought, as stock on hand isn't counted.
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from datetime import datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction
from typing import Any, Dict, List, Optional
from uuid import uuid4

from bson import ObjectId

from app.clock import utc_naive
from app.models.costs.costs_models import HAND, SPREADSHEET, TYPES, Cost, CostTargets
from app.models.takings.takings_models import Takings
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

    def __init__(self, payroll_id: Optional[str]):
        super().__init__(payroll_id)
        self.types = {type_: name for type_, name in TYPES.items() if type_ != "wages" or self.can_link}

    # ----- Reading -----
    def get_overview(self, today: Any, venue_id: Optional[str] = None) -> Dict[str, Any]:
        """Everything on the costs page."""
        day = _date(today)
        place = self._place(venue_id or self._own_venue())
        recent = Cost.objects(**place, type__in=list(self.types), date__gt=day - WEEK * WEEKS_SHOWN)
        return {
            **self._figures(place, day),
            "venue_id": place["venue_id"],
            "venues": [{"id": key, "name": name} for key, name in self._venues().items()],
            "types": [{"id": key, "name": name} for key, name in self.types.items()],
            "covers": list(COVERS),
            "costs": [self._cost_details(cost) for cost in recent.order_by("-date", "-_id").limit(MAX_LISTED)],
            "costs_count": recent.count(),
            "can_set_targets": self.can_link,
        }

    def get_summary(self, today: Any) -> Dict[str, Any]:
        """The figures on the dashboard, for the viewer's own venue if they have one."""
        venue_id = self._own_venue()
        figures = self._figures(self._place(venue_id), _date(today))
        figures.pop("weeks")
        return {**figures, "venue_id": venue_id}

    def _figures(self, place: Dict[str, str], today: datetime) -> Dict[str, Any]:
        weeks = self._weeks(place, today)
        country = self._country()
        return {
            "currency": country["currency"],
            "tax": country["sales_tax_label"],
            "targets": self._targets(place),
            "weeks": weeks,
            # The latest finished week with something to compare. This week isn't over, so it can't be judged yet.
            "latest": next((week for week in weeks if week["finished"]
                            and any(cost["percent"] is not None for cost in week["costs"])), None),
        }

    def _weeks(self, place: Dict[str, str], today: datetime) -> List[Dict[str, Any]]:
        """Each week from Monday to Sunday, newest first."""
        monday = today - timedelta(days=today.weekday())
        first = monday - WEEK * WEEKS_SHOWN
        takings = {t.date: t.cents for t in Takings.objects(**place, date__gte=first, date__lt=monday + WEEK, complete=True)}
        costs = list(Cost.objects(**place, date__gte=first, date__lt=monday + WEEK + timedelta(days=max(COVERS))))
        rate = self._country()["sales_tax_rate"]
        targets = self._targets(place)
        weeks = []
        for start in (monday - WEEK * n for n in range(WEEKS_SHOWN + 1)):
            end = start + timedelta(days=6)
            days = [day for day in takings if start <= day <= end]
            net = Fraction(sum(takings[day] for day in days)) / (1 + Fraction(rate))
            spent: Dict[str, Fraction] = {}
            for cost in costs:
                begins = cost.date - timedelta(days=cost.days - 1)
                overlap = (min(cost.date, end) - max(begins, start)).days + 1
                if overlap > 0:
                    spent[cost.type] = spent.get(cost.type, Fraction(0)) + Fraction(cost.cents * overlap, cost.days)
            weeks.append({
                "start": _day(start), "end": _day(end), "finished": end < today,
                "takings": _money(int(_round(net))) if days else None, "takings_days": len(days),
                "costs": [self._compare(type_, spent.get(type_), net, targets.get(type_)) for type_ in self.types],
            })
        return weeks

    @staticmethod
    def _compare(type_: str, spent: Optional[Fraction], net: Fraction, target: Optional[float]) -> Dict[str, Any]:
        """Anything that isn't known is None, never zero."""
        percent = None if spent is None or net <= 0 else _round(spent / net * 100, "0.1")
        known = percent is not None and target is not None
        goal = Decimal(str(target)) if known else None
        return {
            "type": type_, "name": TYPES[type_], "target": target,
            "amount": None if spent is None else _money(int(_round(spent))),
            "percent": None if percent is None else float(percent),
            "over": float(percent - goal) if known else None,  # points; below zero is under target
            "over_amount": _money(int(_round(spent - net * Fraction(goal) / 100))) if known else None,
        }

    def _targets(self, place: Dict[str, str]) -> Dict[str, float]:
        saved = CostTargets.objects(**place).first()
        return {type_: saved.targets[type_] / 10 for type_ in self.types if saved and saved.targets.get(type_)}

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
        self._check_type(data["type"])
        days = data.get("days", 1)
        if isinstance(days, bool) or days not in COVERS:
            raise ValueError("Choose how long this cost covers")
        note = data.get("note") or ""
        if not isinstance(note, str) or len(note.strip()) > MAX_NOTE:
            raise ValueError(f"Notes can have up to {MAX_NOTE} characters")
        cents = _cents(data.get("amount"), "cost", 1 - MAX_CENTS)
        if not cents:
            raise ValueError("Enter an amount other than 0")
        cost.type, cost.days, cost.note, cost.cents = data["type"], int(days), note.strip(), cents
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
        if costs.filter(type__nin=list(self.types)).first():
            raise NotAllowedError("This spreadsheet has wages in it, so only senior management and finance can remove it")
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
            days = int(form.get("wage_days") or 1)
        except ValueError:
            raise ValueError("Choose one of the columns in this file") from None
        if days not in COVERS:
            raise ValueError("Choose how long each wage line covers")
        self._check_type(form.get("type"))
        found = read_costs(name, content, dates, amounts, form.get("type") or None, notes)
        read = found.pop("lines")
        lines = sorted((line for line in read if line["type"] in self.types), key=lambda line: line["date"])
        for line in lines:
            line["date"] = _check_past(datetime.combine(line["date"], time()))
            line["days"] = days if line["type"] == "wages" else 1

        # Adding the same file again, or a newer export with old lines in it, mustn't count anything twice
        key = lambda line: (line["date"], line["type"], line["cents"], line["note"].lower())  # noqa: E731
        entered = Counter(key({"date": c.date, "type": c.type, "cents": c.cents, "note": c.note})
                          for c in Cost.objects(**place, date__in=list({line["date"] for line in lines}))) if lines else Counter()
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
            totals[line["type"]] += line["cents"]
        return {
            **found, "saved": save, "import_id": import_id, "wage_days": days,
            "count": len(new), "already_entered": len(lines) - len(new), "wages_left_out": len(read) - len(lines),
            "totals": [{"type": type_, "name": TYPES[type_], "amount": _money(totals[type_])} for type_ in TYPES if type_ in totals],
            "lines": [{"date": _day(line["date"]), "type": line["type"], "amount": _money(line["cents"]), "note": line["note"]}
                      for line in new[:MAX_PREVIEW]],
        }

    def set_targets(self, data: Any) -> Dict[str, Any]:
        """Replace a venue's targets. Leaving one empty removes it."""
        data = self._details(data)
        place = self._place(data.get("venue_id"))
        if not self.can_link:
            raise NotAllowedError("Only senior management and finance can set targets")
        targets = {type_: _tenths(self._details(data.get("targets")).get(type_)) for type_ in TYPES}
        CostTargets.objects(**place).update_one(
            set__targets={type_: tenths for type_, tenths in targets.items() if tenths},
            set__set_by=self._name(), set__updated_at=utc_naive(), upsert=True)
        return {"targets": self._targets(place)}

    # ----- Rules -----
    def _check_type(self, type_: Any) -> None:
        if type_ == "wages" and type_ not in self.types:
            raise NotAllowedError("Only senior management and finance can enter wages")

    def _find(self, cost_id: Any) -> Cost:
        """A cost at a venue the viewer can see. Any other gets the same answer as one that doesn't exist."""
        cost = Cost.objects(id=cost_id, company_id=self.company_id, type__in=list(self.types),
                            venue_id__in=list(self._venues())).first() if ObjectId.is_valid(cost_id) else None
        if not cost:
            raise LookupError("This cost isn't here any more")
        return cost

    @staticmethod
    def _cost_details(cost: Cost) -> Dict[str, Any]:
        return {"id": str(cost.id), "type": cost.type, "name": TYPES[cost.type], "date": _day(cost.date), "days": cost.days,
                "amount": _money(cost.cents), "note": cost.note, "by": cost.entered_by, "source": cost.source,
                "import_id": cost.import_id}
