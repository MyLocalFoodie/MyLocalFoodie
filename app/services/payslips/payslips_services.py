"""
Payslips: who can see and issue them, and how the totals are worked out.

Everyone sees their own payslips. Executives (EXE) and payroll and finance managers
also issue, see and cancel payslips for anyone in their company, whatever that person's
level. The roles are in app/modules/auth/permissions_system_module.py.

Tax, leave and hours can be suggested (see estimate and get_hours), but
the person issuing the payslip has the final say on every figure.
"""
from __future__ import annotations

from app.clock import utc_naive
import io
import logging
import re
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from bson import ObjectId
from bson.errors import InvalidId
from mongoengine.errors import NotUniqueError

from app.models.business_entities.companies_models import BusinessEntity
from app.models.payslips.company_logos_models import CompanyLogo
from app.models.payslips.payslips_models import (
    CANCELLED, ISSUED, Deduction, Earning, Leave, Payslip)
from app.models.roster.roster_models import PUBLISHED, Shift
from app.models.roster.timesheet_models import APPROVED, Timesheet
from app.modules.auth import Access
from app.services.payslips.pay_countries import COUNTRIES, DEFAULT_COUNTRY
from app.services.photos.photos_services import open_picture
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db

logger = logging.getLogger(__name__)

SERVICE_NAMESPACE = "payslips"
SERVICE_PRIORITY = 100

MAX_LINES = 30
MAX_TEXT = 100
MAX_ROSTER_DAYS = 100
MAX_NUMBER = Decimal("10000000")
CENT = Decimal("0.01")
MAX_LOGO_BYTES, LOGO_SIZE = 5 * 1024 * 1024, (600, 240)

STAFF_FIELDS = {
    "_id": 0, "linking_id": 1, "payroll_id": 1, "first_name": 1, "last_name": 1, "role_id": 1, "role_name": 1,
    "company_id": 1, "company_name": 1, "venue_name": 1, "status": 1,
}
ADDRESS_FIELDS = {"address": 1, "suburb": 1, "state": 1, "post_code": 1}


class NotAllowedError(Exception):
    """The signed-in user may not do this."""


def _name(person: Dict[str, Any]) -> str:
    return " ".join(filter(None, [person.get("first_name"), person.get("last_name")]))


def _address(person: Dict[str, Any]) -> List[str]:
    """Their home address in up to two lines. Anything missing is left out."""
    street, *town = (str(value).strip() if isinstance(value, (str, int)) else "" for value in map(person.get, ADDRESS_FIELDS))
    return [line for line in (street, " ".join(filter(None, town))) if line]


def _text(value: Any, label: str, required: bool = False) -> str:
    value = "" if value is None else value
    if not isinstance(value, str) or len(value.strip()) > MAX_TEXT:
        raise ValueError(f"{label} can be up to {MAX_TEXT} characters")
    if required and not value.strip():
        raise ValueError(f"Enter {label[0].lower()}{label[1:]}")
    return value.strip()


def _number(value: Any, label: str, places: int = 2, signed: bool = False) -> Decimal:
    """A number of at least 0 (unless signed), with no more than this many decimal places."""
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        raise ValueError(f"Enter {label} as a number") from None
    if not number.is_finite() or (number < 0 and not signed) or abs(number) >= MAX_NUMBER:
        raise ValueError(f"Enter {label} as a number from 0 to {MAX_NUMBER - 1:,}")
    if number != round(number, places):
        raise ValueError(f"Enter {label} with up to {places} decimal places")
    return number


def _choice(value: Any, choices: Dict[str, Any], label: str) -> str:
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"Choose {label}")
    return value


def _date(value: Any, label: str) -> datetime:
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            pass
    raise ValueError(f"Enter {label}")


def _lines(value: Any, label: str) -> List[Dict[str, Any]]:
    value = value or []
    if not isinstance(value, list) or not all(isinstance(line, dict) for line in value):
        raise ValueError(f"Check the {label}")
    if len(value) > MAX_LINES:
        raise ValueError(f"A payslip can have up to {MAX_LINES} {label}")
    return value


def _blank(value: Any) -> bool:
    return value is None or value == ""


class PayslipService:
    """Payslips for one signed-in person."""

    def __init__(self, payroll_id: Optional[str]):
        self.db = _get_db()
        # Loaded each time, so a role change or deactivation applies straight away
        viewer = self.db[USERS_COLLECTION].find_one(
            {"payroll_id": payroll_id, "status": {"$ne": "inactive"}}, STAFF_FIELDS) if payroll_id else None
        if not viewer or not viewer.get("linking_id") or not viewer.get("company_id"):
            raise NotAllowedError("Your account isn't linked to an active staff record")
        self.viewer = viewer
        self.company_id = viewer["company_id"]
        self.can_issue = Access(viewer).can("payslips.issue")

    # ----- Reading -----
    def get_overview(self) -> Dict[str, Any]:
        """The viewer's own payslips and, for people who can issue them, the staff list."""
        result = {"mine": self._list(self.viewer["linking_id"]), "can_issue": self.can_issue}
        if self.can_issue:
            result["logo"] = self._logo_version()
            # People who have left too, as they still need their final payslip
            people = self.db[USERS_COLLECTION].find(
                {"company_id": self.company_id, "linking_id": {"$nin": [None, ""]}}, STAFF_FIELDS)
            result["staff"] = [
                {"id": p["linking_id"], "name": _name(p), "role": p.get("role_name") or "",
                 "left": p.get("status") == "inactive"}
                for p in sorted(people, key=lambda p: (p.get("last_name") or "", p.get("first_name") or ""))
            ]
        return result

    def get_employee(self, linking_id: str) -> Dict[str, Any]:
        """One person's payslips, and what to start their next one with."""
        self._require_issuer()
        person = self._employee(linking_id, {"employment_details": 1})
        job = person.get("employment_details") or {}
        rates = job.get("pay_rate") or {}
        last = Payslip.objects(company_id=self.company_id, linking_id=linking_id, status=ISSUED).order_by(
            "-payment_date", "-issued_at").first()
        last_in_company = Payslip.objects(company_id=self.company_id).order_by("-issued_at").first()
        country = self._country()
        leave = {} if job.get("employment_type") == "casual" else COUNTRIES[country].get("leave", {})
        balances = {entry.kind: entry.balance for entry in (last.leave if last else [])}
        return {
            "payslips": self._list(linking_id),
            "country": self._country_details(country),
            "defaults": {
                "pay_type": "salary" if job.get("pay_type") == "salary" else "hourly",
                "hourly_rate": rates.get("hourly_rate"),
                "annual_rate": rates.get("per_annum_rate"),
                "pension_fund": last.pension_fund if last else "",
                "business_number": last_in_company.business_number if last_in_company else "",
                "frequency": (last.frequency if last else "") or "weekly",
                "tax_category": (last.tax_category if last else "") or self._tax_category(rates),
                "study_loan": bool(last and last.study_loan),
                "full_time": job.get("employment_type") == "full time",
                "leave": [{"kind": kind, "label": rules["label"], "opening": str(balances.get(kind, "0.00"))}
                          for kind, rules in leave.items()],
            },
        }

    def get_hours(self, linking_id: str, start: Any, end: Any) -> Dict[str, Any]:
        """One person's hours from start to end, on weekdays, Saturdays and Sundays.

        Only approved timesheets count. Salaries don't need them, as extra hours aren't paid. Also how
        many were approved, how many nobody has approved yet, and how many shifts have no timesheet.
        """
        self._require_issuer()
        person = self._employee(linking_id)
        first = _date(start, "the first day of the pay period")
        last = _date(end, "the last day of the pay period")
        if not timedelta(0) <= last - first < timedelta(days=MAX_ROSTER_DAYS):
            raise ValueError(f"Choose a pay period of up to {MAX_ROSTER_DAYS} days")
        totals = {"weekday": Decimal(0), "saturday": Decimal(0), "sunday": Decimal(0)}
        theirs = {"company_id": self.company_id, "linking_id": person["linking_id"]}
        # A day either side too, as work can run past midnight into this pay period or out of it
        nearby = list(Timesheet.objects(
            date__gte=first - timedelta(days=1), date__lte=last + timedelta(days=1), **theirs))
        missing = [
            shift for shift in Shift.objects(
                status=PUBLISHED, is_rdo__ne=True, date__gte=first, date__lte=last, **theirs)
            if not any(sheet.is_for(shift) for sheet in nearby)
        ]
        in_period = [sheet for sheet in nearby if first <= sheet.date <= last]
        approved = [sheet for sheet in in_period if sheet.status == APPROVED]
        # Everything is paid in the period a shift starts in, including the part after midnight
        for shift in approved:
            midnight = shift.date + timedelta(days=1)
            before = (min(shift.ends_at, midnight) - shift.starts_at).total_seconds() / 60
            after = max((shift.ends_at - midnight).total_seconds() / 60, 0)
            # We don't know when the break was, so take it from the longer part first
            pause = shift.break_minutes or 0
            if before >= after:
                before, after = before - min(pause, before), after - max(pause - before, 0)
            else:
                before, after = before - max(pause - after, 0), after - min(pause, after)
            for day, minutes in ((shift.date, before), (midnight, after)):
                name = {5: "saturday", 6: "sunday"}.get(day.weekday(), "weekday")
                totals[name] += Decimal(str(minutes))
        return {
            **{name: str((minutes / 60).quantize(CENT, ROUND_HALF_UP)) for name, minutes in totals.items()},
            "approved": len(approved), "waiting": len(in_period) - len(approved), "missing": len(missing),
        }

    def estimate(self, data: Any) -> Dict[str, Any]:
        """Suggested tax and leave for one pay. Tax is None if there are no tables for that date."""
        self._require_issuer()
        if not isinstance(data, dict):
            raise ValueError("Missing pay details")
        rules = COUNTRIES[self._country()]
        tax = None
        if "withholding" in rules and data.get("payment_date"):
            tax = rules["withholding"](
                _number(data.get("taxable"), "the taxable earnings"),
                _choice(data.get("frequency"), rules["frequencies"], "how often they're paid"),
                _choice(data.get("tax_category"), rules["tax_categories"], "their tax situation"),
                data.get("study_loan") is True,
                _date(data.get("payment_date"), "the payment date"))
        hours = _number(data.get("ordinary_hours") or 0, "the ordinary hours")
        return {
            "tax": None if tax is None else str(tax.quantize(CENT)),
            "leave": {
                kind: str((hours * leave["rate"].numerator / leave["rate"].denominator).quantize(CENT, ROUND_HALF_UP))
                for kind, leave in rules.get("leave", {}).items()
            },
        }

    def get_payslip(self, payslip_id: str) -> Dict[str, Any]:
        payslip = self._get(payslip_id)
        since, this_year = self._this_tax_year(payslip)
        return {
            **self._summary(payslip),
            "logo": self._logo_version(),
            "can_cancel": self.can_issue and payslip.status == ISSUED,
            "country": self._country_details(payslip.country),
            "company_name": payslip.company_name,
            "business_number": payslip.business_number,
            "payroll_id": payslip.payroll_id,
            "role_name": payslip.role_name,
            "venue_name": payslip.venue_name,
            "address": list(payslip.address),
            "pay_type": payslip.pay_type,
            "annual_rate": None if payslip.annual_rate is None else str(payslip.annual_rate),
            "earnings": [
                {"description": e.description, "amount": str(e.amount),
                 "hours": None if e.hours is None else str(e.hours),
                 "rate": None if e.rate is None else str(e.rate)}
                for e in payslip.earnings
            ],
            "deductions": [
                {"description": d.description, "paid_to": d.paid_to, "amount": str(d.amount)}
                for d in payslip.deductions
            ],
            "tax": str(payslip.tax),
            "pension": str(payslip.pension),
            "pension_fund": payslip.pension_fund,
            "leave": [{"label": entry.label, "accrued": str(entry.accrued), "taken": str(entry.taken),
                       "balance": str(entry.balance)} for entry in payslip.leave],
            "year_to_date": {
                "from": since.strftime("%Y-%m-%d"),
                **{f: str(sum((getattr(p, f) for p in this_year), Decimal(0))) for f in ("gross", "tax", "net", "pension")},
            } if this_year else None,
            "earnings_to_date": self._to_date(payslip, this_year, "earnings", "description"),
            "deductions_to_date": self._to_date(payslip, this_year, "deductions", "description", "paid_to"),
            "issued_by": payslip.issued_by,
            "issued_at": f"{payslip.issued_at.isoformat()}Z",
            "cancelled_by": payslip.cancelled_by,
            "cancel_reason": payslip.cancel_reason,
        }

    # ----- Changing -----
    def issue(self, data: Any) -> Dict[str, Any]:
        self._require_issuer()
        if not isinstance(data, dict):
            raise ValueError("Missing payslip details")
        person = self._employee(data.get("employee_id"), ADDRESS_FIELDS)
        country = self._country()
        rules = COUNTRIES[country]

        start = _date(data.get("period_start"), "the first day of the pay period")
        end = _date(data.get("period_end"), "the last day of the pay period")
        paid = _date(data.get("payment_date"), "the payment date")
        if end < start:
            raise ValueError("The pay period ends before it starts")

        business_number = re.sub(r"\s", "", _text(data.get("business_number"), rules["business_number_label"]))
        if business_number and not rules["is_business_number"](business_number):
            raise ValueError(f"Check the {rules['business_number_label']}. It isn't a valid number.")

        pay_type = data.get("pay_type")
        if pay_type not in ("hourly", "salary"):
            raise ValueError("Choose hourly or salary")
        annual_rate = _number(data.get("annual_rate"), "the annual salary") if pay_type == "salary" else None

        earnings = [self._earning(line) for line in _lines(data.get("earnings"), "earnings")]
        if not earnings:
            raise ValueError("Add at least one line of earnings")
        if pay_type == "hourly" and not any(e.hours for e in earnings):
            raise ValueError("Enter the hours worked and the hourly rate")
        deductions = [
            Deduction(description=_text(d.get("description"), "What the deduction is for", required=True),
                      paid_to=_text(d.get("paid_to"), "Who the deduction was paid to"),
                      amount=_number(d.get("amount"), "the deduction"))
            for d in _lines(data.get("deductions"), "deductions")
        ]
        tax = _number(data.get("tax"), "the tax")
        pension = _number(data.get("pension"), f"the {rules['pension_label'].lower()}")
        frequency, tax_category = data.get("frequency") or "", data.get("tax_category") or ""
        if frequency:
            _choice(frequency, rules.get("frequencies", {}), "how often they're paid")
        if tax_category:
            _choice(tax_category, rules.get("tax_categories", {}), "their tax situation")
        gross = sum((e.amount for e in earnings), Decimal(0))
        net = gross - tax - sum((d.amount for d in deductions), Decimal(0))
        if net < 0:
            raise ValueError("Tax and deductions come to more than the earnings")

        payslip = Payslip(
            company_id=self.company_id,
            company_name=person.get("company_name") or self.viewer.get("company_name") or self.company_id,
            business_number=business_number, country=country, currency=rules["currency"],
            linking_id=person["linking_id"], payroll_id=person.get("payroll_id") or "",
            employee_name=_name(person) or person["linking_id"], role_name=person.get("role_name") or "",
            venue_name=person.get("venue_name") or "", address=_address(person),
            period_start=start, period_end=end, payment_date=paid,
            pay_type=pay_type, annual_rate=annual_rate, earnings=earnings, deductions=deductions,
            gross=gross, tax=tax, net=net, pension=pension,
            pension_fund=_text(data.get("pension_fund"), rules["pension_fund_label"]),
            leave=self._leave(data.get("leave"), rules.get("leave", {})),
            frequency=frequency, tax_category=tax_category, study_loan=data.get("study_loan") is True,
            issued_by=_name(self.viewer))
        try:
            payslip.save()
        except NotUniqueError:  # the model's unique index
            raise ValueError("They already have a payslip for this pay period and payment date. "
                             "To replace it, cancel that one first.") from None
        logger.info("Payslip %s issued for %s by %s", payslip.id, payslip.linking_id, self.viewer["linking_id"])
        return self.get_payslip(str(payslip.id))

    def cancel(self, payslip_id: str, data: Any) -> Dict[str, Any]:
        self._require_issuer()
        payslip = self._get(payslip_id)
        reason = _text(data.get("reason") if isinstance(data, dict) else None, "The reason", required=True)
        if payslip.status == CANCELLED:
            raise ValueError("This payslip is already cancelled")
        payslip.status = CANCELLED
        payslip.cancel_reason = reason
        payslip.cancelled_by = _name(self.viewer)
        payslip.cancelled_at = utc_naive()
        payslip.save()
        logger.info("Payslip %s cancelled by %s", payslip.id, self.viewer["linking_id"])
        return self.get_payslip(payslip_id)

    # ----- The company's logo -----
    def get_logo(self) -> bytes:
        logo = CompanyLogo.objects(company_id=self.company_id).first()
        if not logo:
            raise LookupError("Your company hasn't added a logo")
        return bytes(logo.image)

    def set_logo(self, content: bytes) -> Dict[str, Any]:
        self._require_issuer()
        if not content:
            raise ValueError("Choose a picture of your logo")
        if len(content) > MAX_LOGO_BYTES:
            raise ValueError(f"Choose a picture of up to {MAX_LOGO_BYTES // 1024 ** 2} MB")
        picture = open_picture(content)
        picture.thumbnail(LOGO_SIZE)  # never makes it bigger
        image = io.BytesIO()
        picture.save(image, "PNG", optimize=True)
        CompanyLogo.objects(company_id=self.company_id).update_one(
            upsert=True, set__image=image.getvalue(), set__version=uuid4().hex,
            set__set_by=_name(self.viewer), set__updated_at=utc_naive())
        return {"logo": self._logo_version()}

    def remove_logo(self) -> Dict[str, Any]:
        self._require_issuer()
        CompanyLogo.objects(company_id=self.company_id).delete()
        return {"logo": None}

    def _logo_version(self) -> Optional[str]:
        logo = CompanyLogo.objects(company_id=self.company_id).only("version").first()
        return logo.version if logo else None

    @staticmethod
    def _earning(line: Dict[str, Any]) -> Earning:
        description = _text(line.get("description"), "What the earnings are for", required=True)
        if _blank(line.get("hours")) and _blank(line.get("rate")):
            return Earning(description=description, amount=_number(line.get("amount"), "the amount earned"))
        hours = _number(line.get("hours"), "the hours")
        rate = _number(line.get("rate"), "the hourly rate", places=4)
        return Earning(description=description, hours=hours, rate=rate,
                       amount=(hours * rate).quantize(CENT, ROUND_HALF_UP))

    @staticmethod
    def _leave(value: Any, kinds: Dict[str, Any]) -> List[Leave]:
        lines = _lines(value, "leave")
        names = [_choice(line.get("kind"), kinds, "a kind of leave") for line in lines]
        if len(set(names)) != len(names):
            raise ValueError("Enter each kind of leave once")
        return [
            Leave(kind=kind, label=kinds[kind]["label"],
                  # Below zero when someone has taken leave in advance
                  opening=_number(line.get("opening"), "the leave balance before this pay", signed=True),
                  accrued=_number(line.get("accrued"), "the leave accrued"),
                  taken=_number(line.get("taken"), "the leave taken"))
            for kind, line in zip(names, lines)
        ]

    @staticmethod
    def _tax_category(rates: Dict[str, Any]) -> str:
        if rates.get("tax_threshold_claimed") is False:
            return "not_claimed"
        return "medicare_full" if rates.get("medicare_levy_exemption") is True else "claimed"

    # ----- Rules -----
    def _require_issuer(self) -> None:
        if not self.can_issue:
            raise NotAllowedError("Only executive management, payroll and finance can do this")

    def _get(self, payslip_id: str) -> Payslip:
        try:
            payslip = Payslip.objects(id=ObjectId(payslip_id), company_id=self.company_id).first()
        except InvalidId:
            payslip = None
        # Someone else's payslip gets the same answer as one that doesn't exist
        if not payslip or not (self.can_issue or payslip.linking_id == self.viewer["linking_id"]):
            raise LookupError("We couldn't find this payslip")
        return payslip

    def _employee(self, linking_id: Any, extra: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
        person = self.db[USERS_COLLECTION].find_one(
            {"linking_id": linking_id, "company_id": self.company_id}, {**STAFF_FIELDS, **(extra or {})},
        ) if linking_id and isinstance(linking_id, str) else None
        if not person:
            raise LookupError("We couldn't find this person in your company")
        return person

    def _country(self) -> str:
        company = self.db[BusinessEntity._get_collection_name()].find_one(
            {"company_id": self.company_id}, {"country": 1}) or {}
        country = company.get("country") or DEFAULT_COUNTRY
        if country not in COUNTRIES:
            raise ValueError(f"Payslips aren't set up for {country} yet")
        return country

    # ----- Output -----
    def _list(self, linking_id: str) -> List[Dict[str, Any]]:
        payslips = Payslip.objects(company_id=self.company_id, linking_id=linking_id)
        return [self._summary(p) for p in payslips.order_by("-payment_date", "-issued_at")]

    @staticmethod
    def _summary(payslip: Payslip) -> Dict[str, Any]:
        return {
            "id": str(payslip.id),
            "employee_name": payslip.employee_name,
            "period_start": payslip.period_start.strftime("%Y-%m-%d"),
            "period_end": payslip.period_end.strftime("%Y-%m-%d"),
            "payment_date": payslip.payment_date.strftime("%Y-%m-%d"),
            "currency": payslip.currency,
            "gross": str(payslip.gross),
            "net": str(payslip.net),
            "status": payslip.status,
        }

    @staticmethod
    def _country_details(country: str) -> Dict[str, Any]:
        rules = COUNTRIES[country]
        return {
            **{k: rules[k] for k in ("currency", "locale", "business_number_label", "tax_label",
                                     "pension_label", "pension_fund_label")},
            "pension_rate": str(rules["pension_rate"]),
            "tax_note": rules.get("tax_note", ""),
            "frequencies": rules.get("frequencies", {}),
            "tax_categories": rules.get("tax_categories", {}),
        }

    @staticmethod
    def _this_tax_year(payslip: Payslip) -> Tuple[datetime, List[Payslip]]:
        """When its tax year began, and the payslips issued here since, up to this one (none if it is cancelled)."""
        paid = payslip.payment_date
        month, day = COUNTRIES[payslip.country]["tax_year_start"]
        start = datetime(paid.year, month, day)
        if start > paid:
            start = datetime(paid.year - 1, month, day)
        if payslip.status != ISSUED:
            return start, []
        return start, [
            p for p in Payslip.objects(
                company_id=payslip.company_id, linking_id=payslip.linking_id, status=ISSUED,
                currency=payslip.currency, payment_date__gte=start, payment_date__lte=paid)
            if (p.payment_date, p.issued_at, p.id) <= (paid, payslip.issued_at, payslip.id)
        ]

    @staticmethod
    def _to_date(payslip: Payslip, this_year: List[Payslip], lines: str, *names: str) -> List[Dict[str, str]]:
        """Each line's total this tax year: this payslip's own lines first, then any others."""
        found: Dict[Tuple[str, ...], Dict[str, str]] = {}
        totals: Dict[Tuple[str, ...], Decimal] = {}
        for p in [payslip, *this_year] if this_year else []:
            for line in getattr(p, lines):
                name = {field: getattr(line, field) for field in names}
                key = tuple(value.casefold() for value in name.values())
                found.setdefault(key, name)
                if p is not payslip:
                    totals[key] = totals.get(key, Decimal(0)) + line.amount
        return [{**name, "amount": str(totals[key])} for key, name in found.items()]


SERVICE_EXPORTS = {"PayslipService": PayslipService}
