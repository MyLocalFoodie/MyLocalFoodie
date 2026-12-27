"""Who may use Maestro chat, how much they may spend, and what they have spent."""
from datetime import datetime

import mongoengine as me


class MaestroPersonSetting(me.Document):
    """A manager's choice for one person. An empty field means the usual rule applies."""
    person_id = me.StringField(primary_key=True)  # linking_id, which never changes
    company_id = me.StringField(required=True)
    enabled = me.BooleanField(null=True)
    monthly_limit = me.FloatField(null=True)
    changed_by = me.StringField(required=True)  # linking_id
    changed_at = me.DateTimeField(default=datetime.utcnow)

    meta = {"collection": "maestro_person_settings", "strict": False}


class MaestroVenueBudget(me.Document):
    company_id = me.StringField(required=True)
    venue_id = me.StringField(default="")  # empty for people with no venue
    monthly_limit = me.FloatField(required=True)
    changed_by = me.StringField(required=True)  # linking_id
    changed_at = me.DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "maestro_venue_budgets",
        "strict": False,
        "indexes": [{"fields": ("company_id", "venue_id"), "unique": True}],
    }


class MaestroUsage(me.Document):
    """The cost of one question, in US dollars. Never holds what was asked."""
    person_id = me.StringField(required=True)
    company_id = me.StringField(required=True)
    venue_id = me.StringField(default="")
    month = me.StringField(required=True)  # e.g. "2027-01"
    agent = me.StringField(default="")
    cost = me.FloatField(required=True)
    created_at = me.DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "maestro_usage",
        "strict": False,
        "indexes": [("company_id", "venue_id", "month"), ("person_id", "month")],
    }
