"""The hours someone says they worked, and whether a manager has approved them."""
from __future__ import annotations

from typing import Any, Dict

import mongoengine as me

from app.models.roster.roster_models import TIME_PATTERN, Shift, WorkTimes

SUBMITTED, APPROVED, RETURNED = "submitted", "approved", "returned"


class Timesheet(WorkTimes, me.Document):
    # Where the work was. It stays put if the person moves or leaves
    company_id = me.StringField(required=True)
    venue_id = me.StringField(required=True)
    work_area_id = me.StringField(required=True)
    linking_id = me.StringField(required=True)
    shift_id = me.StringField()  # empty for work that wasn't rostered
    date = me.DateTimeField(required=True)  # midnight on the day the work started
    start_time = me.StringField(regex=TIME_PATTERN, required=True)
    end_time = me.StringField(regex=TIME_PATTERN, required=True)  # earlier than the start means next day
    break_minutes = me.IntField(min_value=0, default=0)  # unpaid
    notes = me.StringField(max_length=500, default="")
    status = me.StringField(choices=(SUBMITTED, APPROVED, RETURNED), default=SUBMITTED)
    version = me.IntField(default=1)  # goes up with every change, so nobody approves hours they haven't seen
    updated_at = me.DateTimeField()
    reviewed_by = me.StringField()  # payroll ID
    reviewed_at = me.DateTimeField()
    reason = me.StringField(max_length=500, default="")  # why it was sent back

    meta = {
        "collection": "timesheets",
        "strict": False,
        "indexes": [
            {"fields": ("company_id", "linking_id", "date", "start_time"), "unique": True},
            ("company_id", "status", "date"),
        ],
    }

    def is_for(self, shift: Shift) -> bool:
        """Whether this is for the same work as a rostered shift, even if it wasn't sent for it."""
        return self.linking_id == shift.linking_id and (
            (self.shift_id == str(shift.id) and self.date == shift.date)
            or (self.starts_at < shift.ends_at and shift.starts_at < self.ends_at))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id), "shift_id": self.shift_id, "date": self.date.strftime("%Y-%m-%d"),
            "start_time": self.start_time, "end_time": self.end_time, "break_minutes": self.break_minutes,
            "hours": self.hours, "notes": self.notes, "status": self.status, "version": self.version,
            "reason": self.reason,
        }
