"""
Australian PAYG withholding, for payments from 1 July 2026 to 30 June 2027.

The figures are from Schedules 1 and 8 of the Taxation Administration
(Withholding Schedules) Instrument 2026:
https://www.legislation.gov.au/F2026L00716

To add a year, add its tables to YEARS. Payments outside the years listed get
no figure rather than one from the wrong tables.

Not covered: working holiday makers, seniors, tax offsets, and one-off payments
such as bonuses, back pay and termination pay. They have their own schedules.
"""
from __future__ import annotations

from datetime import datetime
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Dict, Optional

FREQUENCIES = {"weekly": "Weekly", "fortnightly": "Fortnightly", "monthly": "Monthly"}

TAX_CATEGORIES = {
    "claimed": "Claims the tax-free threshold",
    "not_claimed": "Doesn't claim the tax-free threshold",
    "foreign": "Foreign resident",
    "medicare_full": "Claims threshold, full Medicare levy exemption",
    "medicare_half": "Claims threshold, half Medicare levy exemption",
    "no_tfn": "No tax file number, Australian resident",
    "foreign_no_tfn": "No tax file number, foreign resident",
}

ANY = "Infinity"  # the last row of a table has no upper limit


def _table(*rows):
    """Rows of (weekly earnings less than, a, b), for tax = a * earnings - b."""
    return [tuple(Decimal(value) for value in row) for row in rows]


YEARS = [{
    "from": datetime(2026, 7, 1),
    "to": datetime(2027, 6, 30),
    "scales": {
        "not_claimed": _table(  # scale 1
            ("188", "0.1500", "0.1500"), ("371", "0.2084", "11.0185"), ("515", "0.1790", "0.1066"),
            ("932", "0.3227", "74.1674"), ("2246", "0.3200", "71.6508"), ("3303", "0.3900", "228.8816"),
            (ANY, "0.4700", "493.1893")),
        "claimed": _table(  # scale 2
            ("362", "0", "0"), ("538", "0.1500", "54.3462"), ("673", "0.2500", "108.2135"),
            ("721", "0.1700", "54.3473"), ("865", "0.1790", "60.8377"), ("1282", "0.3227", "185.1935"),
            ("2596", "0.3200", "181.7319"), ("3653", "0.3900", "363.4627"), (ANY, "0.4700", "655.7704")),
        "foreign": _table(  # scale 3
            ("2596", "0.3000", "0.3000"), ("3653", "0.3700", "181.7308"), (ANY, "0.4500", "474.0385")),
        "medicare_full": _table(  # scale 5
            ("362", "0", "0"), ("721", "0.1500", "54.3462"), ("865", "0.1590", "60.8365"),
            ("1282", "0.3027", "185.1923"), ("2596", "0.3000", "181.7308"), ("3653", "0.3700", "363.4615"),
            (ANY, "0.4500", "655.7692")),
        "medicare_half": _table(  # scale 6
            ("362", "0", "0"), ("721", "0.1500", "54.3462"), ("865", "0.1590", "60.8365"),
            ("908", "0.3027", "185.1923"), ("1135", "0.3527", "230.6135"), ("1282", "0.3127", "185.1923"),
            ("2596", "0.3100", "181.7308"), ("3653", "0.3800", "363.4615"), (ANY, "0.4600", "655.7692")),
    },
    "flat_rates": {"no_tfn": Decimal("0.47"), "foreign_no_tfn": Decimal("0.45")},  # scale 4
    "study_loan": _table(
        ("1337", "0", "0"), ("2494", "0.15", "200.5615"), ("3577", "0.17", "250.4527"), (ANY, "0.10", "0")),
    "study_loan_not_claimed": _table(
        ("987", "0", "0"), ("2144", "0.15", "148.0615"), ("2727", "0.17", "190.9527"), (ANY, "0.10", "0")),
}]


def _dollars(value: Decimal, rounding: str = ROUND_HALF_UP) -> Decimal:
    return value.quantize(Decimal(1), rounding)


def _weekly_equivalent(earnings: Decimal, frequency: str) -> Decimal:
    if frequency == "fortnightly":
        earnings = earnings / 2
    elif frequency == "monthly":
        if earnings % 1 == Decimal("0.33"):
            earnings += Decimal("0.01")
        earnings = earnings * 3 / 13
    return _dollars(earnings, ROUND_FLOOR) + Decimal("0.99")


def _apply(table, weekly: Decimal, frequency: str) -> Decimal:
    a, b = next((a, b) for limit, a, b in table if weekly < limit)
    amount = _dollars(a * weekly - b)
    if frequency == "fortnightly":
        return amount * 2
    if frequency == "monthly":
        return _dollars(amount * 13 / 3)
    return amount


def withholding(earnings: Decimal, frequency: str, category: str, study_loan: bool,
                paid: datetime) -> Optional[Decimal]:
    """Tax to take out of one pay, or None if we don't have that year's tables."""
    year: Optional[Dict] = next((y for y in YEARS if y["from"] <= paid <= y["to"]), None)
    if not year:
        return None
    if earnings <= 0:
        return Decimal(0)
    if category in year["flat_rates"]:
        return _dollars(_dollars(earnings, ROUND_FLOOR) * year["flat_rates"][category], ROUND_FLOOR)
    weekly = _weekly_equivalent(earnings, frequency)
    tax = _apply(year["scales"][category], weekly, frequency)
    if study_loan:
        loan = "study_loan_not_claimed" if category == "not_claimed" else "study_loan"
        tax += _apply(year[loan], weekly, frequency)
    return tax
