"""A private note, or a notice on a venue's or work area's notice board."""
from __future__ import annotations

from datetime import datetime

import mongoengine as me

PERSONAL, VENUE, WORK_AREA = "personal", "venue", "work_area"


class Note(me.Document):
    scope = me.StringField(choices=(PERSONAL, VENUE, WORK_AREA), required=True)
    # Whose private note it is, or who posted the notice
    author_id = me.StringField(required=True)  # linking_id, which never changes
    author_name = me.StringField(default="")
    author_level = me.StringField(default="")  # role level when posted, e.g. "SRM"
    company_id = me.StringField(required=True)
    venue_id = me.StringField(null=True)  # empty for a private note
    work_area_id = me.StringField(null=True)  # only for a work area's notice
    title = me.StringField(required=True, max_length=100)
    text = me.StringField(default="", max_length=5000)
    editor_name = me.StringField(default="")  # who last changed it, once edited
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    meta = {
        # Not beta's "user_notes": its notes have no owner, so can't be shown safely
        "collection": "staff_notes",
        "strict": False,
        "indexes": [("scope", "author_id"), ("company_id", "venue_id", "work_area_id")],
    }
