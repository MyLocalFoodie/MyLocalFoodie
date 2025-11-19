# ============================================================================
#                    app/models/calendar/calendar_models.py
#           Production-Ready Calendar Models with RBAC & Invitations
# ============================================================================
"""
Calendar system models for MyLocalFoodie.

Implements:
- ScopedDocument: Base class with identity & audit fields
- Calendar: Sub-calendar entities (company/venue/work_area/user)
- CalendarEvent: Events with multi-level permissions and soft delete
- Invitation: Meeting invitations with state machine

Security:
- Server-side authorization enforced at service layer
- Never expose cross-company data
- All timestamps in UTC
- Comprehensive audit trails

RBAC Permission Matrices:
- company_calendar: ADM-EXE-*/ADM-SRM-* (RW), others same company (RO)
- venue_calendar: executives + supervisors (RW), others same venue (RO)
- work_area_calendar: executives + managers (RW), others same venue (RO)
- user_calendar: owner + executives (RW), invited users same company (RO)
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from mongoengine import (
    Document,
    StringField,
    DateTimeField,
    BooleanField,
    IntField,
    ListField,
    ReferenceField,
    EmbeddedDocument,
    EmbeddedDocumentField,
)

logger = logging.getLogger(__name__)

# ============================================================================
# Registry Metadata
# ============================================================================

REGISTRY_NAMESPACE = "calendar"
__version__ = "1.0.0"

# ============================================================================
# Abstract Base: ScopedDocument
# ============================================================================


class ScopedDocument(Document):
    """
    Abstract base document with identity and audit fields.

    All calendar entities inherit this to ensure proper scoping and isolation.
    Required on every record for authorization and auditing.
    """

    meta = {"abstract": True, "strict": False}

    # -------------------------------------------------------------------------
    # Identity & Linking Fields (REQUIRED)
    # -------------------------------------------------------------------------
    linking_id = StringField(required=True, max_length=100)
    payroll_id = StringField(required=True, max_length=100)

    company_id = StringField(required=True, max_length=100)
    company_name = StringField(required=True, max_length=200)

    venue_id = StringField(required=True, max_length=100)
    venue_name = StringField(required=True, max_length=200)

    work_area_id = StringField(required=True, max_length=100)
    work_area_name = StringField(required=True, max_length=200)

    role_id = StringField(required=True, max_length=100)
    role_name = StringField(required=True, max_length=200)

    # -------------------------------------------------------------------------
    # Audit Fields
    # -------------------------------------------------------------------------
    created_at = DateTimeField(default=lambda: datetime.now(timezone.utc))
    updated_at = DateTimeField(default=lambda: datetime.now(timezone.utc))

    created_by_payroll_id = StringField(required=True, max_length=100)
    updated_by_payroll_id = StringField(required=True, max_length=100)

    def update_audit_fields(self, user_payroll_id: str) -> None:
        """Update audit timestamps and user ID."""
        self.updated_at = datetime.now(timezone.utc)
        self.updated_by_payroll_id = user_payroll_id


# ============================================================================
# Calendar Model (Sub-Calendars)
# ============================================================================


class Calendar(ScopedDocument):
    """
    Represents a sub-calendar entity.

    Types:
    - company: Scoped to company_id
    - venue: Scoped to company_id + venue_id
    - work_area: Scoped to company_id + work_area_id
    - user: Scoped to payroll_id (personal calendar)

    Permissions enforced at service layer using CalendarAccessPolicy.
    """

    meta = {
        "collection": "calendars",
        "indexes": [
            "calendar_type",
            "company_id",
            {"fields": ["company_id", "calendar_type"]},
            {"fields": ["company_id", "venue_id"]},
            {"fields": ["company_id", "work_area_id"]},
            "payroll_id",
            "linking_id",
        ],
        "strict": False,
    }

    # Calendar type: company | venue | work_area | user
    calendar_type = StringField(
        required=True,
        choices=["company", "venue", "work_area", "user"],
    )

    # Display name (e.g., "Peter G" for user calendar, "Main Venue" for venue calendar)
    display_name = StringField(required=True, max_length=200)

    # Optional description
    description = StringField(max_length=500)

    # Active status
    is_active = BooleanField(default=True)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for API responses."""
        return {
            "id": str(self.id),
            "calendar_type": self.calendar_type,
            "display_name": self.display_name,
            "description": self.description,
            "company_id": self.company_id,
            "company_name": self.company_name,
            "venue_id": self.venue_id,
            "venue_name": self.venue_name,
            "work_area_id": self.work_area_id,
            "work_area_name": self.work_area_name,
            "payroll_id": self.payroll_id,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ============================================================================
# Invitation State Enum (using strings for MongoDB compatibility)
# ============================================================================

INVITATION_STATUS_NEW = "NEW"
INVITATION_STATUS_SENT = "SENT"
INVITATION_STATUS_ACCEPTED = "ACCEPTED"
INVITATION_STATUS_DECLINED = "DECLINED"
INVITATION_STATUS_CANCELLED = "CANCELLED"

INVITATION_STATUSES = [
    INVITATION_STATUS_NEW,
    INVITATION_STATUS_SENT,
    INVITATION_STATUS_ACCEPTED,
    INVITATION_STATUS_DECLINED,
    INVITATION_STATUS_CANCELLED,
]


# ============================================================================
# Invitation Model
# ============================================================================


class Invitation(ScopedDocument):
    """
    Meeting/event invitation with state machine.

    Workflow:
    NEW → SENT → ACCEPTED/DECLINED
    Any state → CANCELLED (by organizer)

    Rules:
    - Organizer and guest must be in same company_id
    - State transitions logged to audit trail
    - Acceptance grants RW access to organizer's user_calendar (if executive role)
    """

    meta = {
        "collection": "invitations",
        "indexes": [
            "organizer_payroll_id",
            "guest_payroll_id",
            "event_id",
            "status",
            {"fields": ["company_id", "status"]},
            {"fields": ["guest_payroll_id", "status"]},
            {"fields": ["organizer_payroll_id", "status"]},
        ],
        "strict": False,
    }

    # Organizer (who sends the invite)
    organizer_payroll_id = StringField(required=True, max_length=100)

    # Guest (who receives the invite)
    guest_payroll_id = StringField(required=True, max_length=100)

    # Event reference (soft reference via ID string)
    event_id = StringField(required=True, max_length=100)

    # Invitation status
    status = StringField(
        required=True,
        choices=INVITATION_STATUSES,
        default=INVITATION_STATUS_NEW,
    )

    # Optional message from organizer
    message = StringField(max_length=500)

    # Response message from guest
    response_message = StringField(max_length=500)

    # Timestamps for state changes
    sent_at = DateTimeField()
    responded_at = DateTimeField()
    cancelled_at = DateTimeField()

    def transition_to(self, new_status: str, user_payroll_id: str) -> None:
        """
        Transition to a new status with audit logging.

        Args:
            new_status: Target status
            user_payroll_id: User performing the transition

        Raises:
            ValueError: If transition is invalid
        """
        valid_transitions = {
            INVITATION_STATUS_NEW: [INVITATION_STATUS_SENT, INVITATION_STATUS_CANCELLED],
            INVITATION_STATUS_SENT: [
                INVITATION_STATUS_ACCEPTED,
                INVITATION_STATUS_DECLINED,
                INVITATION_STATUS_CANCELLED,
            ],
            INVITATION_STATUS_ACCEPTED: [INVITATION_STATUS_CANCELLED],
            INVITATION_STATUS_DECLINED: [INVITATION_STATUS_CANCELLED],
            INVITATION_STATUS_CANCELLED: [],  # Terminal state
        }

        if new_status not in valid_transitions.get(self.status, []):
            raise ValueError(
                f"Invalid transition from {self.status} to {new_status}"
            )

        # Update status
        old_status = self.status
        self.status = new_status

        # Update timestamps
        now = datetime.now(timezone.utc)
        if new_status == INVITATION_STATUS_SENT:
            self.sent_at = now
        elif new_status in [INVITATION_STATUS_ACCEPTED, INVITATION_STATUS_DECLINED]:
            self.responded_at = now
        elif new_status == INVITATION_STATUS_CANCELLED:
            self.cancelled_at = now

        # Update audit fields
        self.update_audit_fields(user_payroll_id)

        logger.info(
            f"Invitation {self.id} transitioned from {old_status} to {new_status} "
            f"by {user_payroll_id}"
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for API responses."""
        return {
            "id": str(self.id),
            "organizer_payroll_id": self.organizer_payroll_id,
            "guest_payroll_id": self.guest_payroll_id,
            "event_id": self.event_id,
            "status": self.status,
            "message": self.message,
            "response_message": self.response_message,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "responded_at": self.responded_at.isoformat() if self.responded_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ============================================================================
# CalendarEvent Model
# ============================================================================


class CalendarEvent(ScopedDocument):
    """
    Main calendar event model with multi-level permissions.

    Supports:
    - Multiple calendar types (company/venue/work_area/user)
    - Guest lists and invitations
    - Soft delete
    - UTC timestamps
    - Comprehensive audit trail

    Authorization:
    - Checked at service layer using CalendarAccessPolicy
    - Never returned across company boundaries
    """

    meta = {
        "collection": "calendar_events",
        "indexes": [
            "calendar_type",
            "owner_payroll_id",
            "organizer_payroll_id",
            "company_id",
            {"fields": ["company_id", "calendar_type"]},
            {"fields": ["company_id", "start"]},
            {"fields": ["start", "end"]},
            {"fields": ["company_id", "venue_id", "start"]},
            {"fields": ["company_id", "work_area_id", "start"]},
            {"fields": ["owner_payroll_id", "start"]},
            "guests",
            "deleted",
        ],
        "strict": False,
    }

    # -------------------------------------------------------------------------
    # Event Identity
    # -------------------------------------------------------------------------

    # Calendar type: company | venue | work_area | user
    calendar_type = StringField(
        required=True,
        choices=["company", "venue", "work_area", "user"],
    )

    # Owner (payroll_id of the calendar owner, for user calendars)
    owner_payroll_id = StringField(max_length=100)

    # Organizer (who created/manages the event)
    organizer_payroll_id = StringField(required=True, max_length=100)

    # -------------------------------------------------------------------------
    # Event Details
    # -------------------------------------------------------------------------

    title = StringField(required=True, max_length=200)
    description = StringField(max_length=2000)

    # Start and end times (UTC)
    start = DateTimeField(required=True)
    end = DateTimeField(required=True)

    # All-day event flag
    all_day = BooleanField(default=False)

    # Location/notes
    location = StringField(max_length=500)
    notes = StringField(max_length=2000)

    # -------------------------------------------------------------------------
    # Guests & Invitations
    # -------------------------------------------------------------------------

    # List of guest payroll_ids
    guests = ListField(StringField(max_length=100), default=list)

    # Whether invitations are required
    invite_required = BooleanField(default=False)

    # -------------------------------------------------------------------------
    # Visibility & Status
    # -------------------------------------------------------------------------

    # Visibility flags
    is_public = BooleanField(default=True)
    is_private = BooleanField(default=False)

    # Event status
    status = StringField(
        choices=["scheduled", "in_progress", "completed", "cancelled"],
        default="scheduled",
    )

    # Soft delete flag
    deleted = BooleanField(default=False)
    deleted_at = DateTimeField()
    deleted_by_payroll_id = StringField(max_length=100)

    def soft_delete(self, user_payroll_id: str) -> None:
        """Soft delete the event."""
        self.deleted = True
        self.deleted_at = datetime.now(timezone.utc)
        self.deleted_by_payroll_id = user_payroll_id
        self.update_audit_fields(user_payroll_id)
        logger.info(f"Event {self.id} soft deleted by {user_payroll_id}")

    def add_guest(self, guest_payroll_id: str) -> None:
        """Add a guest to the event."""
        if guest_payroll_id not in self.guests:
            self.guests.append(guest_payroll_id)
            logger.debug(f"Added guest {guest_payroll_id} to event {self.id}")

    def remove_guest(self, guest_payroll_id: str) -> None:
        """Remove a guest from the event."""
        if guest_payroll_id in self.guests:
            self.guests.remove(guest_payroll_id)
            logger.debug(f"Removed guest {guest_payroll_id} from event {self.id}")

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for API responses."""
        return {
            "id": str(self.id),
            "calendar_type": self.calendar_type,
            "owner_payroll_id": self.owner_payroll_id,
            "organizer_payroll_id": self.organizer_payroll_id,
            "title": self.title,
            "description": self.description,
            "start": self.start.isoformat() if self.start else None,
            "end": self.end.isoformat() if self.end else None,
            "all_day": self.all_day,
            "location": self.location,
            "notes": self.notes,
            "guests": self.guests,
            "invite_required": self.invite_required,
            "is_public": self.is_public,
            "is_private": self.is_private,
            "status": self.status,
            "deleted": self.deleted,
            "company_id": self.company_id,
            "company_name": self.company_name,
            "venue_id": self.venue_id,
            "venue_name": self.venue_name,
            "work_area_id": self.work_area_id,
            "work_area_name": self.work_area_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ============================================================================
# Registry Exports
# ============================================================================

__registry_exports__ = {
    "ScopedDocument": ScopedDocument,
    "Calendar": Calendar,
    "CalendarEvent": CalendarEvent,
    "Invitation": Invitation,
}


def get_registry_exports():
    """Return registry exports for auto-discovery."""
    return __registry_exports__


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
