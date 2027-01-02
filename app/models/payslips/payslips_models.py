"""
Payslips as issued.

Names, rates, country and currency are copied onto each payslip, so it stays the
same if the staff or company record changes later. An issued payslip is never
edited or deleted, only cancelled.
"""
from __future__ import annotations

from app.clock import utc_naive

import mongoengine as me

ISSUED, CANCELLED = "issued", "cancelled"


def Money(**kwargs):
    """An exact amount. Stored as text, because floats can't hold cents exactly."""
    return me.DecimalField(precision=2, force_string=True, **kwargs)


class Earning(me.EmbeddedDocument):
    description = me.StringField(required=True)
    hours = me.DecimalField(precision=2, force_string=True, null=True)
    rate = me.DecimalField(precision=4, force_string=True, null=True)
    amount = Money(required=True)


class Deduction(me.EmbeddedDocument):
    description = me.StringField(required=True)
    paid_to = me.StringField(default="")  # the fund or account it went to
    amount = Money(required=True)


class Leave(me.EmbeddedDocument):
    """Hours of one kind of leave."""
    kind = me.StringField(required=True)  # a key of the country's "leave" in pay_countries.py
    label = me.StringField(required=True)
    opening = me.DecimalField(precision=2, force_string=True, required=True)  # before this pay
    accrued = me.DecimalField(precision=2, force_string=True, required=True)
    taken = me.DecimalField(precision=2, force_string=True, required=True)

    @property
    def balance(self):
        return self.opening + self.accrued - self.taken


class Payslip(me.Document):
    company_id = me.StringField(required=True)
    company_name = me.StringField(required=True)
    business_number = me.StringField(default="")  # e.g. the ABN in Australia
    country = me.StringField(required=True)  # a key of COUNTRIES in pay_countries.py
    currency = me.StringField(required=True)

    linking_id = me.StringField(required=True)
    payroll_id = me.StringField(default="")
    employee_name = me.StringField(required=True)
    role_name = me.StringField(default="")
    venue_name = me.StringField(default="")
    address = me.ListField(me.StringField())  # a line each

    period_start = me.DateTimeField(required=True)
    period_end = me.DateTimeField(required=True)
    payment_date = me.DateTimeField(required=True)

    pay_type = me.StringField(choices=("hourly", "salary"), required=True)
    annual_rate = Money(null=True)  # only for salaries
    earnings = me.EmbeddedDocumentListField(Earning, required=True)
    deductions = me.EmbeddedDocumentListField(Deduction)
    gross = Money(required=True)
    tax = Money(required=True)
    net = Money(required=True)
    pension = Money(required=True)  # paid by the employer on top, e.g. super
    pension_fund = me.StringField(default="")
    leave = me.EmbeddedDocumentListField(Leave)

    # How the tax was suggested. Kept to start the next payslip with, and not shown on this one.
    frequency = me.StringField(default="")
    tax_category = me.StringField(default="")
    study_loan = me.BooleanField(default=False)

    status = me.StringField(choices=(ISSUED, CANCELLED), default=ISSUED)
    issued_by = me.StringField(default="")
    issued_at = me.DateTimeField(default=utc_naive)
    cancelled_by = me.StringField(default="")
    cancelled_at = me.DateTimeField(null=True)
    cancel_reason = me.StringField(default="")

    meta = {
        "collection": "payslips",
        "strict": False,
        "indexes": [
            ("company_id", "linking_id", "-payment_date"),
            # One issued payslip per pay, even if two people issue it at the same moment
            {
                "fields": ["company_id", "linking_id", "period_start", "period_end", "payment_date"],
                "unique": True,
                "partialFilterExpression": {"status": ISSUED},
            },
        ],
    }
