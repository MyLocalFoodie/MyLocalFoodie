"""The logo at the top of a company's payslips. Small enough to keep in the database."""
from __future__ import annotations

import mongoengine as me

from app.clock import utc_naive


class CompanyLogo(me.Document):
    company_id = me.StringField(required=True, unique=True)
    image = me.BinaryField(required=True)  # a PNG
    version = me.StringField(required=True)  # changes with the picture, so browsers don't show an old one
    set_by = me.StringField(default="")
    updated_at = me.DateTimeField(default=utc_naive)

    meta = {"collection": "company_logos", "strict": False}
