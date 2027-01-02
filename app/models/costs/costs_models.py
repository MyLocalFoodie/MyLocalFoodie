"""What a venue spent, and the share of takings it aims to spend."""
from __future__ import annotations

import mongoengine as me

from app.clock import utc_naive

TYPES = {"food": "Food", "drinks": "Drinks", "wages": "Wages", "other": "Other"}
AREAS = {"food": "BOH", "drinks": "FOH"}  # always
HAND, SPREADSHEET = "hand", "spreadsheet"


class Cost(me.Document):
    """One cost, such as an invoice or a wage run, without tax. A supplier's credit is below zero."""
    company_id = me.StringField(required=True)
    venue_id = me.StringField(required=True)
    type = me.StringField(required=True, choices=list(TYPES))
    # The department it belongs to, such as BOH. Food is always the kitchen's and drinks front of house's. Wages
    # and other costs entered before costs were split by work area have none.
    area = me.StringField(default="")
    date = me.DateTimeField(required=True)  # midnight, on the last day it covers
    days = me.IntField(default=1)  # how many days it covers, so a week's wages can be spread over the week
    cents = me.LongField(required=True)
    note = me.StringField(default="")
    source = me.StringField(required=True, choices=[HAND, SPREADSHEET])
    import_id = me.StringField(default="")  # the same for every line of one spreadsheet, so it can be undone
    entered_by = me.StringField(default="")
    updated_at = me.DateTimeField(default=utc_naive)

    meta = {
        "collection": "costs",
        "strict": False,
        "indexes": [("company_id", "venue_id", "-date"), ("company_id", "venue_id", "import_id")],
    }


class CostTargets(me.Document):
    """A venue's targets, in tenths of a percent of takings without tax."""
    company_id = me.StringField(required=True)
    venue_id = me.StringField(required=True)
    targets = me.DictField()  # a type and work area, such as "food" or "wages_BOH": tenths of a percent
    set_by = me.StringField(default="")
    updated_at = me.DateTimeField(default=utc_naive)

    meta = {
        "collection": "cost_targets",
        "strict": False,
        "indexes": [{"fields": ["company_id", "venue_id"], "unique": True}],
    }
