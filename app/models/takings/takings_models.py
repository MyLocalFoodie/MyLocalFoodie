"""What a venue took each day, and the till (POS system) it's linked to."""
from __future__ import annotations

import mongoengine as me

from app.clock import utc_naive

HAND, SPREADSHEET = "hand", "spreadsheet"  # otherwise the id of a till, e.g. "square"


class Takings(me.Document):
    """One venue's total for one day, including tax and leaving out tips."""
    company_id = me.StringField(required=True)
    venue_id = me.StringField(required=True)
    date = me.DateTimeField(required=True)  # midnight
    cents = me.LongField(required=True)
    # The part that was food and the part that was drinks, or None if the day isn't split
    food_cents = me.LongField(null=True)
    drinks_cents = me.LongField(null=True)
    source = me.StringField(required=True)
    complete = me.BooleanField(default=True)  # False if the till was read before the day was over
    entered_by = me.StringField(default="")
    updated_at = me.DateTimeField(default=utc_naive)

    meta = {
        "collection": "takings",
        "strict": False,
        "indexes": [{"fields": ["company_id", "venue_id", "date"], "unique": True}],
    }


class TillLink(me.Document):
    """A venue's link to its till. The keys are encrypted and never leave the server."""
    company_id = me.StringField(required=True)
    venue_id = me.StringField(required=True)
    till = me.StringField(required=True)
    keys = me.StringField(required=True)
    keys_expire_at = me.DateTimeField(required=True)
    locations = me.ListField(me.DictField())  # id, name, timezone and currency
    location_id = me.StringField(default="")  # empty until one is chosen
    next_date = me.DateTimeField(null=True)  # the first day still to read
    updated_at = me.DateTimeField(null=True)  # the last time it was read to the end
    tried_at = me.DateTimeField(null=True)
    problem = me.StringField(default="")
    linked_by = me.StringField(default="")

    meta = {
        "collection": "till_links",
        "strict": False,
        "indexes": [{"fields": ["company_id", "venue_id"], "unique": True}],
    }
