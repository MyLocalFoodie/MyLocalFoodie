"""
Takings: what a venue took each day, who can see it, and where it comes from.

Who can see them is in app/modules/auth/permissions_system_module.py: managers see and
enter takings for the venues they lead, and group and finance roles for every venue.

A day can be split into food and drink sales, which costs are measured against. What's left of
the total is anything else, such as room hire.

Days are entered by hand, read from a spreadsheet, or read from a linked till. A till
never replaces a day that someone entered. Nothing is estimated or filled in.
"""
from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from flask import current_app
from itsdangerous import BadSignature, URLSafeTimedSerializer
from pymongo import UpdateOne

from app.clock import utc_naive
from app.models.business_entities.companies_models import BusinessEntity
from app.modules.auth import Access
from app.models.takings.takings_models import HAND, SPREADSHEET, Takings, TillLink
from app.services.payslips.pay_countries import COUNTRIES, DEFAULT_COUNTRY
from app.services.takings import square
from app.services.takings.spreadsheets import read_takings
from app.services.takings.tills import TillError, TillNotReady, lock, unlock
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db

logger = logging.getLogger(__name__)

SERVICE_NAMESPACE = "takings"
SERVICE_PRIORITY = 100

TILLS = {till.ID: till for till in (square,)}

MAX_CENTS = 10 ** 10
DAYS_SHOWN = 35
FIRST_READ_DAYS, DAYS_PER_READ = 28, 7  # a new link goes back four weeks, a week at a time
UPDATE_EVERY = timedelta(minutes=15)
SIGN_IN_SECONDS = 15 * 60
RENEW_BEFORE = timedelta(days=8)


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


def _money(cents: Optional[int]) -> Optional[str]:
    return None if cents is None else f"{Decimal(cents) / 100:.2f}"


def _cents(value: Any, what: str = "takings", lowest: int = 0) -> int:
    try:
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            raise InvalidOperation
        cents = Decimal(re.sub(r"[$,\s]", "", str(value))) * 100
    except InvalidOperation:
        raise ValueError(f"Enter the {what} as an amount, such as 1234.50") from None
    if not cents.is_finite() or not lowest <= cents < MAX_CENTS:
        raise ValueError(f"Enter an amount from {lowest // 100:,} to 99,999,999.99")
    if cents != int(cents):
        raise ValueError(f"Enter the {what} with up to 2 decimal places")
    return int(cents)


def _date(value: Any) -> datetime:
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            pass
    raise ValueError("Choose a valid date")


def _check_past(day: datetime) -> datetime:
    # It can already be tomorrow where the venue is
    if not datetime(2000, 1, 1) <= day <= utc_naive() + timedelta(hours=14):
        raise ValueError("Choose a date that isn't in the future")
    return day


def _day(value: datetime) -> str:
    return value.strftime("%Y-%m-%d")


def _utc(value: datetime) -> datetime:
    return value.astimezone(UTC).replace(tzinfo=None) if value.tzinfo else value


class VenueFigures:
    """Who can see which venues' figures. Takings and costs share these rules."""

    WHAT = "takings"
    SEE = "takings.see"

    def __init__(self, payroll_id: Optional[str]):
        self.db = _get_db()
        # Loaded each time, so a role change or deactivation applies straight away
        viewer = self.db[USERS_COLLECTION].find_one(
            {"payroll_id": payroll_id, "status": {"$ne": "inactive"}}) if payroll_id else None
        if not viewer or not viewer.get("company_id"):
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.access = Access(viewer)
        self.viewer = viewer
        self.company_id = viewer["company_id"]
        self.whole_company = self.access.whole_company(self.SEE)
        self.can_link = self.access.can("takings.link_till")
        if not self.access.can(self.SEE):
            raise NotAllowedError(f"Only managers and finance can see {self.WHAT}")
        if not self.whole_company and not viewer.get("venue_id"):
            raise NotAllowedError(f"Your staff record needs a venue to see {self.WHAT}")

    def _venues(self) -> Dict[str, str]:
        """The venues the viewer can see, by name."""
        found: Dict[str, Any] = {"$nin": [None, ""]}
        if not self.whole_company:
            others = self.viewer.get("other_venue_ids") or []
            if not others:
                return {self.viewer["venue_id"]: self.viewer.get("venue_name") or self.viewer["venue_id"]}
            found = {"$in": [self.viewer["venue_id"], *others]}
        people = self.db[USERS_COLLECTION].find(
            {"company_id": self.company_id, "venue_id": found}, {"venue_id": 1, "venue_name": 1})
        venues: Dict[str, str] = {}
        for p in people:
            venues[p["venue_id"]] = p.get("venue_name") or venues.get(p["venue_id"]) or p["venue_id"]
        return dict(sorted(venues.items(), key=lambda item: item[1].lower()))

    def _place(self, venue_id: Any) -> Dict[str, str]:
        venue_id = venue_id or self.viewer.get("venue_id")
        if not venue_id:
            raise ValueError("Choose a venue")
        if not isinstance(venue_id, str) or venue_id not in self._venues():
            raise NotAllowedError(f"You can't see that venue's {self.WHAT}")
        return {"company_id": self.company_id, "venue_id": venue_id}

    def _own_venue(self) -> str:
        """The viewer's venue, or the company's first if they don't have one."""
        venue_id = self.viewer.get("venue_id") or next(iter(self._venues()), None)
        if not venue_id:
            raise NotAllowedError("Your company has no venues yet")
        return venue_id

    @staticmethod
    def _details(data: Any) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise ValueError("Missing details")
        return data

    def _country(self) -> Dict[str, Any]:
        company = self.db[BusinessEntity._get_collection_name()].find_one(
            {"company_id": self.company_id}, {"country": 1}) or {}
        return COUNTRIES.get(company.get("country"), COUNTRIES[DEFAULT_COUNTRY])

    def _currency(self) -> str:
        return self._country()["currency"]

    def _name(self) -> str:
        return " ".join(filter(None, [self.viewer.get("first_name"), self.viewer.get("last_name")]))


class TakingsService(VenueFigures):
    """Takings for one signed-in person."""

    # ----- Reading -----
    def get_overview(self, today: Any, venue_id: Optional[str] = None) -> Dict[str, Any]:
        """Everything on the takings page."""
        day = _date(today)
        venues = self._venues()
        place = self._place(venue_id or self.viewer.get("venue_id") or next(iter(venues), None))
        days = Takings.objects(**place, date__gt=day - timedelta(days=DAYS_SHOWN), date__lte=day).order_by("-date")
        link = TillLink.objects(**place).first()
        return {
            **self._figures(place, day),
            "venue_id": place["venue_id"],
            "venues": [{"id": key, "name": name} for key, name in venues.items()],
            "days": [{"date": _day(d.date), "amount": _money(d.cents), "food": _money(d.food_cents),
                      "drinks": _money(d.drinks_cents), "source": d.source, "by": d.entered_by,
                      "complete": d.complete} for d in days],
            "can_link": self.can_link,
            "tills": [{"id": till.ID, "name": till.NAME, "ready": till.ready()} for till in TILLS.values()],
            "till": self._link_details(link) if link else None,
        }

    def get_summary(self, today: Any) -> Dict[str, Any]:
        """The figures on the dashboard, for the viewer's own venue if they have one."""
        venues = self._venues()
        venue_id = self._own_venue()
        place = self._place(venue_id)
        return {**self._figures(place, _date(today)), "venue_id": venue_id, "venue_name": venues.get(venue_id) or ""}

    def _figures(self, place: Dict[str, str], today: datetime) -> Dict[str, Any]:
        """The latest finished day and this week so far, next to the same days a week earlier."""
        days = {d.date: d for d in Takings.objects(**place, date__gt=today - timedelta(days=DAYS_SHOWN), date__lte=today)}
        finished = {day: d.cents for day, d in days.items() if d.complete}
        week_before = lambda day: finished.get(day - timedelta(days=7))  # noqa: E731
        latest = max(finished, default=None)
        monday = today - timedelta(days=today.weekday())
        this_week = [day for day in finished if day >= monday]
        before = [week_before(day) for day in this_week]
        now = days.get(today)
        link = TillLink.objects(**place).first()
        return {
            "currency": self._currency(),
            "latest": {"date": _day(latest), "amount": _money(finished[latest]),
                       "week_before": _money(week_before(latest))} if latest else None,
            "week": {"total": _money(sum(finished[day] for day in this_week)), "days": len(this_week),
                     "week_before": None if None in before else _money(sum(before))} if this_week else None,
            "so_far": _money(now.cents) if now and not now.complete else None,
            "update_due": bool(link and link.location_id and (
                not link.tried_at or utc_naive() - link.tried_at > UPDATE_EVERY)),
            "till_problem": link.problem if link else "",
        }

    # ----- Entering -----
    def enter(self, date: str, data: Any) -> Dict[str, Any]:
        data = self._details(data)
        place, day = self._place(data.get("venue_id")), _check_past(_date(date))
        amount, *parts = ("" if data.get(key) is None else data[key] for key in ("amount", "food", "drinks"))
        food = drinks = None
        if parts != ["", ""]:
            if "" in parts:
                raise ValueError("Enter both food and drinks, with 0 if there were none")
            food, drinks = _cents(parts[0], "food sales"), _cents(parts[1], "drink sales")
            amount = _money(food + drinks) if amount == "" else amount
        cents = _cents(amount)
        if food is not None and food + drinks > cents:
            raise ValueError("Food and drinks come to more than the total")
        self._save(place, {day: {"cents": cents, "food": food, "drinks": drinks}}, HAND)
        return {"date": _day(day), "amount": _money(cents)}

    def remove(self, date: str, venue_id: Optional[str] = None) -> Dict[str, Any]:
        place, day = self._place(venue_id), _date(date)
        if not Takings.objects(**place, date=day).delete():
            raise LookupError("There are no takings for this day")
        # The till's own figure can take its place at the next update
        TillLink.objects(**place, next_date__gt=day).update(next_date=day, tried_at=None)
        return {"removed": _day(day)}

    def read_spreadsheet(self, name: str, content: bytes, venue_id: Optional[str] = None, date_column: Any = None,
                         amount_column: Any = None, save: bool = False, food_columns: Optional[str] = None,
                         drinks_columns: Optional[str] = None) -> Dict[str, Any]:
        """What a spreadsheet would change, and the change itself if save is True."""
        place = self._place(venue_id)
        try:
            dates, amounts = (c if c == "split" else int(c) if c else None for c in (date_column, amount_column))
            # Columns to add up, such as "4,5" for beer and wine. "none" is different from not choosing.
            food, drinks = ([] if c == "none" else [int(x) for x in c.split(",")] if c else None
                            for c in (food_columns, drinks_columns))
            if dates == "split":
                raise ValueError
        except ValueError:
            raise ValueError("Choose one of the columns in this file") from None
        found = read_takings(name, content, dates, amounts, food, drinks)
        days = {_check_past(datetime.combine(day, time())): entry for day, entry in sorted(found["days"].items())}
        was = {d.date: d.cents for d in Takings.objects(**place, date__in=list(days))} if days else {}
        if save:
            if not days:
                raise ValueError("There are no takings to save. Choose the column with the takings.")
            self._save(place, days, SPREADSHEET)
        return {
            **found, "saved": save,
            "days": [{"date": _day(day), "amount": _money(entry["cents"]), "food": _money(entry["food"]),
                      "drinks": _money(entry["drinks"]), "was": _money(was.get(day)),
                      "lines": entry["lines"]} for day, entry in days.items()],
        }

    def _save(self, place: Dict[str, str], days: Dict[datetime, Dict[str, Any]], source: str) -> None:
        by, now = self._name(), utc_naive()
        Takings.ensure_indexes()
        Takings._get_collection().bulk_write([
            UpdateOne({**place, "date": day},
                      {"$set": {"cents": entry["cents"], "food_cents": entry["food"], "drinks_cents": entry["drinks"],
                                "source": source, "complete": True, "entered_by": by, "updated_at": now}},
                      upsert=True)
            for day, entry in days.items()], ordered=False)
        logger.info("%s day(s) of takings saved for %s by %s", len(days), place["venue_id"], self.viewer.get("linking_id"))

    # ----- The till -----
    def start_link(self, data: Any) -> Dict[str, str]:
        """Where to send the viewer to sign in to their till."""
        data = self._details(data)
        place = self._place(data.get("venue_id"))
        self._require_linker()
        till = TILLS.get(data.get("till")) if isinstance(data.get("till"), str) else None
        if not till:
            raise ValueError("Choose a till")
        if not till.ready():
            raise TillNotReady(till.NAME)
        state = self._signer().dumps([self.viewer["payroll_id"], place["venue_id"], till.ID])
        return {"url": till.sign_in_url(state)}

    def finish_link(self, data: Any) -> Dict[str, Any]:
        """Called when the viewer comes back from the till's sign-in page."""
        data = self._details(data)
        code, state = data.get("code"), data.get("state")
        if not isinstance(code, str) or not code or not isinstance(state, str):
            raise ValueError("The till wasn't linked. Try again.")
        try:
            payroll_id, venue_id, till_id = self._signer().loads(state, max_age=SIGN_IN_SECONDS)
        except (BadSignature, ValueError, TypeError):
            raise ValueError("That took too long or wasn't started here. Link the till again.") from None
        if payroll_id != self.viewer["payroll_id"]:
            raise ValueError("Someone else started linking this till. Link it again from your own account.")
        place = self._place(venue_id)
        self._require_linker()
        till = TILLS[till_id]
        if not till.ready():
            raise TillNotReady(till.NAME)
        keys, expires = till.finish_sign_in(code)
        currency = self._currency()
        locations = [x for x in till.get_locations(keys) if x["currency"] == currency]
        if not locations:
            raise TillError(f"This {till.NAME} account has no open location that uses {currency}")
        link = TillLink.objects(**place).first() or TillLink(**place)
        link.till, link.keys, link.keys_expire_at = till.ID, lock(keys), _utc(expires)
        link.locations, link.location_id = locations, locations[0]["id"] if len(locations) == 1 else ""
        link.next_date = link.updated_at = link.tried_at = None
        link.problem, link.linked_by = "", self._name()
        link.save()
        logger.info("%s linked for %s by %s", till.NAME, venue_id, self.viewer.get("linking_id"))
        return {"venue_id": venue_id, "till": self._link_details(link)}

    def choose_location(self, data: Any) -> Dict[str, Any]:
        data = self._details(data)
        link = self._link(self._place(data.get("venue_id")))
        self._require_linker()
        if data.get("location_id") not in [x["id"] for x in link.locations]:
            raise ValueError("Choose one of the locations")
        if data["location_id"] != link.location_id:
            link.location_id = data["location_id"]
            link.next_date = link.updated_at = link.tried_at = None
            link.save()
        return self._link_details(link)

    def update_from_till(self, data: Any) -> Dict[str, Any]:
        """Read up to a week of takings. "more" is True if there are later days still to read."""
        place = self._place(self._details(data).get("venue_id"))
        link = self._link(place)
        location = next((dict(x) for x in link.locations if x["id"] == link.location_id), None)
        if not location:
            raise ValueError("Choose which location this venue is first")
        till = TILLS[link.till]
        try:
            keys = unlock(link.keys)
            if link.keys_expire_at - utc_naive() < RENEW_BEFORE:
                keys, expires = till.renew(keys)
                link.keys, link.keys_expire_at = lock(keys), _utc(expires)
            today = till.today(location)
            first = link.next_date.date() if link.next_date else today - timedelta(days=FIRST_READ_DAYS - 1)
            first = min(first, today)
            last = min(first + timedelta(days=DAYS_PER_READ - 1), today)
            found = till.get_days(keys, location, first, last)
        except TillError as e:
            link.problem, link.tried_at = str(e), utc_naive()
            link.save()
            raise
        self._save_from_till(place, link.till, found, first, last, today)
        # Read today again next time, as it isn't over
        link.next_date = datetime.combine(min(last + timedelta(days=1), today), time())
        link.problem = ""
        more = last < today
        if not more:
            link.updated_at = link.tried_at = utc_naive()
        link.save()
        return {"more": more, "till": self._link_details(link)}

    @staticmethod
    def _save_from_till(place, source, found, first, last, today) -> None:
        between = {"$gte": datetime.combine(first, time()), "$lte": datetime.combine(last, time())}
        takings = Takings._get_collection()
        Takings.ensure_indexes()
        entered = {d["date"] for d in takings.find({**place, "date": between, "source": {"$in": [HAND, SPREADSHEET]}})}
        new = {datetime.combine(day, time()): cents for day, cents in found.items()}
        new = {day: cents for day, cents in new.items() if day not in entered}
        takings.delete_many({**place, "date": {**between, "$nin": list(new)}, "source": {"$nin": [HAND, SPREADSHEET]}})
        if new:
            takings.bulk_write([
                UpdateOne({**place, "date": day}, {"$set": {
                    "cents": cents, "source": source, "complete": day.date() < today, "entered_by": "", "updated_at": utc_naive()}},
                    upsert=True)
                for day, cents in new.items()], ordered=False)

    def unlink(self, venue_id: Optional[str] = None) -> Dict[str, Any]:
        """Forget the till's keys. Days already read from it stay."""
        link = self._link(self._place(venue_id))
        self._require_linker()
        till = TILLS[link.till]
        try:
            till.end_access(unlock(link.keys))
            ended = True
        except TillError as e:
            logger.warning("Couldn't end access at %s: %s", till.NAME, e)
            ended = False
        link.delete()
        return {"unlinked": True, "ended_at_till": ended, "name": till.NAME}

    def _require_linker(self) -> None:
        if not self.can_link:
            raise NotAllowedError("Only senior management and finance can link a till")

    @staticmethod
    def _link(place: Dict[str, str]) -> TillLink:
        link = TillLink.objects(**place).first()
        if not link:
            raise LookupError("This venue isn't linked to a till")
        return link

    @staticmethod
    def _signer() -> URLSafeTimedSerializer:
        return URLSafeTimedSerializer(current_app.secret_key, salt="till-link")

    @staticmethod
    def _link_details(link: TillLink) -> Dict[str, Any]:
        places: List[Dict[str, str]] = [{"id": x["id"], "name": x["name"]} for x in link.locations]
        return {
            "id": link.till, "name": TILLS[link.till].NAME, "locations": places, "location_id": link.location_id,
            "location_name": next((x["name"] for x in places if x["id"] == link.location_id), ""),
            "updated_at": f"{link.updated_at.isoformat()}Z" if link.updated_at else None,
            "problem": link.problem, "linked_by": link.linked_by,
        }
