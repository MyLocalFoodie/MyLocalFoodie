from __future__ import annotations

import re
from datetime import datetime
from enum import Enum

from mongoengine import Document, StringField, DateTimeField, signals

# ============================================================================
# Domain
# ============================================================================

class EventCategory(str, Enum):
    MEETING = "meeting"
    MILESTONE = "milestone"
    DEADLINE = "deadline"
    TRAINING = "training"
    EVENT = "event"
    REMINDER = "reminder"
    GENERAL = "general"

_TITLE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\s\-\(\)\/&\.\,':!?]{0,199}$")  # 1..200 chars

# ============================================================================
# Model
# ============================================================================

class Event(Document):
    """
    Event model for calendar/scheduling functionality.

    Represents calendar events, meetings, deadlines, and reminders
    for dashboard and scheduling features.
    """
    meta = {
        "collection": "events",
        "indexes": [
            "event_date",  # For date-based queries
            "-created_at",  # For recent events
            {"fields": ["event_date", "category"]},  # Compound index
        ],
        "strict": False,
    }

    title = StringField(required=True, max_length=200)
    description = StringField(max_length=1000)
    event_date = DateTimeField(required=True)
    event_time = StringField(max_length=20)  # Optional time string (e.g., "14:00")
    category = StringField(required=True, choices=[c.value for c in EventCategory], default=EventCategory.GENERAL.value)
    created_by = StringField()  # User ID who created the event
    venue_id = StringField()  # Optional venue association
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)

    def clean(self):
        """Validate and normalize event data before save."""
        if self.title:
            self.title = " ".join(self.title.split())
            if not _TITLE_RE.match(self.title):
                raise ValueError("Invalid event title format.")

        if self.category:
            self.category = str(self.category).strip().lower()

        # Normalize description
        if self.description:
            self.description = " ".join(self.description.split())

    def to_dict(self):
        """
        Serialize event to dictionary for API responses.

        Returns:
            dict: Event data with serialized ObjectId
        """
        return {
            "id": str(self.id),
            "title": self.title,
            "description": self.description,
            "event_date": self.event_date.isoformat() if self.event_date else None,
            "event_time": self.event_time,
            "category": self.category,
            "created_by": self.created_by,
            "venue_id": self.venue_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def pre_save(cls, sender, document, **kwargs):
        """Update timestamp before save."""
        document.updated_at = datetime.utcnow()

    @classmethod
    def find_upcoming(cls, limit=10, category=None):
        """
        Find upcoming events (from now forward).

        Args:
            limit: Maximum number of events to return
            category: Optional category filter

        Returns:
            QuerySet: Upcoming events ordered by date
        """
        query = cls.objects(event_date__gte=datetime.utcnow())

        if category:
            query = query.filter(category=category)

        return query.order_by('event_date').limit(limit)

    @classmethod
    def find_by_date_range(cls, from_date, to_date, category=None):
        """
        Find events within a date range.

        Args:
            from_date: Start date (datetime)
            to_date: End date (datetime)
            category: Optional category filter

        Returns:
            QuerySet: Events within date range
        """
        query = cls.objects(
            event_date__gte=from_date,
            event_date__lte=to_date
        )

        if category:
            query = query.filter(category=category)

        return query.order_by('event_date')

signals.pre_save.connect(Event.pre_save, sender=Event)

# ============================================================================
# Registry integration (models_registry)
# ============================================================================

def register_models(app) -> None:
    """
    Register Event with the global ModelRegistry.
    Call this once during app startup after MongoEngine init.
    """
    from app.registries.models import get_registry
    reg = get_registry(app)
    reg.register("Event", Event)
