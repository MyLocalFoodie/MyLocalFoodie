"""
What differs between countries on a payslip.

Australia is the first. To add a country, add an entry here and set `country` on
the company's business_entity record. Companies without one are in Australia.
"""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
from typing import Any, Dict

from app.services.payslips import au_tax

DEFAULT_COUNTRY = "AU"


def is_abn(value: str) -> bool:
    """Check an 11-digit ABN's check digits, using the published ABN formula."""
    weights = (10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19)
    if not (value.isascii() and value.isdigit() and len(value) == 11):
        return False
    digits = [int(d) for d in value]
    digits[0] -= 1
    return sum(d * w for d, w in zip(digits, weights)) % 89 == 0


COUNTRIES: Dict[str, Dict[str, Any]] = {
    "AU": {
        "currency": "AUD",
        "locale": "en-AU",
        "tax_year_start": (7, 1),  # month, day
        "business_number_label": "ABN",
        "is_business_number": is_abn,
        "tax_label": "PAYG tax",
        # Takings include this, and costs are compared with takings without it
        "sales_tax_label": "GST",
        "sales_tax_rate": Decimal("0.10"),
        "pension_label": "Superannuation",
        "pension_fund_label": "Super fund",
        # Super guarantee since 1 July 2025. Only used to suggest an amount.
        "pension_rate": Decimal("0.12"),
        # Works out the tax to take out of a pay. Leave out for a country without tax tables.
        "withholding": au_tax.withholding,
        "frequencies": au_tax.FREQUENCIES,
        "tax_categories": au_tax.TAX_CATEGORIES,
        "tax_note": ("Worked out from the ATO's tax tables. Bonuses, back pay, termination pay and working "
                     "holiday visas have their own tables, so enter those amounts yourself."),
        # Hours of leave for each ordinary hour worked: 4 weeks and 10 days in 52 weeks.
        # Casual staff don't get either.
        "leave": {
            "annual": {"label": "Annual leave", "rate": Fraction(1, 13)},
            "personal": {"label": "Personal and carer's leave", "rate": Fraction(1, 26)},
        },
    },
}
