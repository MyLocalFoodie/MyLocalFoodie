# ============================================================================
#                    app/models/calendar/__init__.py
#                   Calendar Models Package Initialization
# ============================================================================
"""
Calendar models package for MyLocalFoodie.

Exports:
- ScopedDocument: Base class with identity and audit fields
- Calendar: Sub-calendar entities
- CalendarEvent: Main event model
- Invitation: Meeting invitation model
"""

from app.models.calendar.calendar_models import (
    ScopedDocument,
    Calendar,
    CalendarEvent,
    Invitation,
    INVITATION_STATUSES,
    INVITATION_STATUS_NEW,
    INVITATION_STATUS_SENT,
    INVITATION_STATUS_ACCEPTED,
    INVITATION_STATUS_DECLINED,
    INVITATION_STATUS_CANCELLED,
    get_registry_exports,
)

__all__ = [
    "ScopedDocument",
    "Calendar",
    "CalendarEvent",
    "Invitation",
    "INVITATION_STATUSES",
    "INVITATION_STATUS_NEW",
    "INVITATION_STATUS_SENT",
    "INVITATION_STATUS_ACCEPTED",
    "INVITATION_STATUS_DECLINED",
    "INVITATION_STATUS_CANCELLED",
    "get_registry_exports",
]
