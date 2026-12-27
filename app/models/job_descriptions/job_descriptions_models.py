"""A company's description of one role, and who has confirmed they've read it."""
from __future__ import annotations

from datetime import datetime

import mongoengine as me

JOB_TYPES = ("Full-time", "Part-time", "Casual", "Fixed-term", "Contract", "Temporary", "Seasonal", "Other")


class JobDescription(me.Document):
    company_id = me.StringField(required=True)
    role_id = me.StringField(required=True)  # from load_role_mappings(), e.g. "BOH-SRM-201"
    job_title = me.StringField(required=True)
    job_type = me.StringField(choices=JOB_TYPES, required=True)
    location = me.StringField(default="")
    supervisor = me.StringField(default="")
    job_description = me.StringField(required=True)  # a summary of the role
    main_duties = me.ListField(me.StringField())
    qualifications = me.ListField(me.StringField())
    experience_summary = me.StringField(default="")
    skills = me.ListField(me.StringField())
    performance_goals = me.ListField(me.StringField())
    version = me.IntField(default=1)  # goes up with each change, so staff confirm the new one
    updated_by = me.StringField(default="")
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    meta = {
        # Not "job_descriptions": that template's unique slug would allow one company per title
        "collection": "company_job_descriptions",
        "strict": False,
        "indexes": [{"fields": ("company_id", "role_id"), "unique": True}],
    }


class JobDescriptionConfirmation(me.Document):
    """Never changed or deleted: a record of what someone confirmed, and when."""
    company_id = me.StringField(required=True)
    linking_id = me.StringField(required=True)
    role_id = me.StringField(required=True)
    version = me.IntField(required=True)
    content = me.DictField()  # what the description said at the time
    confirmed_at = me.DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "job_description_confirmations",
        "strict": False,
        "indexes": [{"fields": ("company_id", "linking_id", "role_id", "version"), "unique": True}],
    }
