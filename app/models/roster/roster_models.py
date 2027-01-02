"""A rostered shift, day off, or open shift waiting for someone to work it."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict

import mongoengine as me

DRAFT, PUBLISHED = "draft", "published"
TIME_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"


class WorkTimes:
    """The times a shift and a timesheet share. Needs date, start_time, end_time and break_minutes."""

    is_rdo = False

    @property
    def starts_at(self) -> datetime:
        return self._at("00:00" if self.is_rdo else self.start_time)

    @property
    def ends_at(self) -> datetime:
        if self.is_rdo:
            return self.date + timedelta(days=1)
        end = self._at(self.end_time)
        return end if end > self.starts_at else end + timedelta(days=1)

    @property
    def hours(self) -> float:
        """Paid hours."""
        if self.is_rdo:
            return 0
        length = self.ends_at - self.starts_at - timedelta(minutes=self.break_minutes or 0)
        return round(length.total_seconds() / 3600, 2)

    def _at(self, clock: str) -> datetime:
        return datetime.combine(self.date.date(), datetime.strptime(clock, "%H:%M").time())


class Shift(WorkTimes, me.Document):
    company_id = me.StringField(required=True)
    venue_id = me.StringField(required=True)
    work_area_id = me.StringField(required=True)
    linking_id = me.StringField(null=True)  # empty for an open shift
    date = me.DateTimeField(required=True)  # midnight on the day the shift starts
    is_rdo = me.BooleanField(default=False)  # rostered day off
    start_time = me.StringField(regex=TIME_PATTERN)
    end_time = me.StringField(regex=TIME_PATTERN)  # earlier than the start means next day
    break_minutes = me.IntField(min_value=0, default=0)  # unpaid
    notes = me.StringField(max_length=500, default="")
    status = me.StringField(choices=(DRAFT, PUBLISHED), default=DRAFT)
    updated_by = me.StringField()
    updated_at = me.DateTimeField()

    meta = {
        "collection": "payroll_rostered_hours",
        "strict": False,
        "indexes": [("company_id", "venue_id", "date"), ("company_id", "linking_id", "date")],
    }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "linking_id": self.linking_id,
            "venue_id": self.venue_id,
            "work_area_id": self.work_area_id,
            "date": self.date.strftime("%Y-%m-%d"),
            "is_rdo": self.is_rdo,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "break_minutes": self.break_minutes,
            "notes": self.notes,
            "status": self.status,
            "hours": self.hours,
        }
