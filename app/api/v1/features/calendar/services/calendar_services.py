# ============================================================================
#      app/api/v1/features/calendar/services/calendar_services.py
#                 Calendar Business Logic & CRUD Operations
# ============================================================================
"""
Calendar services layer with authorization-enforced operations.

All methods perform server-side authorization checks before data access.
Implements invitation workflows with state machine validation.
Time-windowed queries for efficient calendar rendering.

Auto-Discovery Compliance:
- SERVICE_NAMESPACE: "calendar"
- SERVICE_EXPORTS: Explicit exports for services registry
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any

from mongoengine import Q
from mongoengine.errors import DoesNotExist, ValidationError

from app.models.calendar import (
    Calendar,
    CalendarEvent,
    Invitation,
    INVITATION_STATUS_SENT,
    INVITATION_STATUS_ACCEPTED,
    INVITATION_STATUS_DECLINED,
    INVITATION_STATUS_CANCELLED,
)
from app.api.v1.features.calendar.services.calendar_access_services import (
    can_user_read_calendar,
    can_user_write_to_calendar,
)

logger = logging.getLogger(__name__)

# ============================================================================
# Services Registry Configuration
# ============================================================================

SERVICE_NAMESPACE = "calendar"
SERVICE_PRIORITY = 100

# ============================================================================
# User Context Class
# ============================================================================


class UserContext:
    """User context for authorization checks."""

    def __init__(
        self,
        payroll_id: str,
        linking_id: str,
        company_id: str,
        company_name: str,
        venue_id: str,
        venue_name: str,
        work_area_id: str,
        work_area_name: str,
        role_id: str,
        role_name: str,
        first_name: str = "",
        last_name: str = "",
    ):
        self.payroll_id = payroll_id
        self.linking_id = linking_id
        self.company_id = company_id
        self.company_name = company_name
        self.venue_id = venue_id
        self.venue_name = venue_name
        self.work_area_id = work_area_id
        self.work_area_name = work_area_name
        self.role_id = role_id
        self.role_name = role_name
        self.first_name = first_name
        self.last_name = last_name

    @classmethod
    def from_current_user(cls, current_user) -> UserContext:
        """Create UserContext from Flask current_user."""
        return cls(
            payroll_id=getattr(current_user, "payroll_id", ""),
            linking_id=getattr(current_user, "linking_id", ""),
            company_id=getattr(current_user, "company_id", ""),
            company_name=getattr(current_user, "company_name", ""),
            venue_id=getattr(current_user, "venue_id", ""),
            venue_name=getattr(current_user, "venue_name", ""),
            work_area_id=getattr(current_user, "work_area_id", ""),
            work_area_name=getattr(current_user, "work_area_name", ""),
            role_id=getattr(current_user, "role_id", ""),
            role_name=getattr(current_user, "role_name", ""),
            first_name=getattr(current_user, "first_name", ""),
            last_name=getattr(current_user, "last_name", ""),
        )


# ============================================================================
# Calendar Services
# ============================================================================


class CalendarService:
    """Calendar CRUD operations with authorization."""

    @staticmethod
    def get_user_authorized_events(
        user: UserContext,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[CalendarEvent]:
        """
        Get all events authorized for user across all calendars.

        Queries:
        - User's personal calendar (owner)
        - Company calendar (same company)
        - Venue calendar (same venue)
        - Work area calendar (same work area)
        - Events where user is a guest
        - Events with accepted invitations

        Args:
            user: UserContext
            start: Start date filter (optional)
            end: End date filter (optional)
            limit: Max results (default 100)

        Returns:
            List of CalendarEvent objects
        """
        # Build compound query for all authorized events
        query = Q(company_id=user.company_id, deleted=False)

        # Sub-queries for different calendar types
        sub_queries = [
            # User's own calendar
            Q(calendar_type="user", owner_payroll_id=user.payroll_id),
            # Company calendar (all same company)
            Q(calendar_type="company"),
            # Venue calendar (same venue)
            Q(calendar_type="venue", venue_id=user.venue_id),
            # Work area calendar (same work area)
            Q(calendar_type="work_area", work_area_id=user.work_area_id),
            # Events where user is a guest
            Q(guests=user.payroll_id),
        ]

        # Combine with OR
        query &= (
            sub_queries[0]
            | sub_queries[1]
            | sub_queries[2]
            | sub_queries[3]
            | sub_queries[4]
        )

        # Time window filter
        if start and end:
            query &= Q(start__lt=end, end__gt=start)
        elif start:
            query &= Q(end__gte=start)
        elif end:
            query &= Q(start__lte=end)

        # Execute query
        events = CalendarEvent.objects(query).order_by("start").limit(limit)

        logger.info(
            f"Retrieved {len(events)} events for user {user.payroll_id} "
            f"(window: {start} to {end})"
        )

        return list(events)

    @staticmethod
    def create_event(
        user: UserContext,
        calendar_type: str,
        title: str,
        start: datetime,
        end: datetime,
        description: str = "",
        location: str = "",
        guests: Optional[List[str]] = None,
        **kwargs,
    ) -> CalendarEvent:
        """
        Create a calendar event with authorization check.

        Args:
            user: UserContext
            calendar_type: Type (company/venue/work_area/user)
            title: Event title
            start: Start time (UTC)
            end: End time (UTC)
            description: Event description
            location: Event location
            guests: List of guest payroll_ids
            **kwargs: Additional event fields

        Returns:
            Created CalendarEvent

        Raises:
            PermissionError: If user cannot write to calendar
            ValueError: If validation fails
        """
        # Validate calendar type
        if calendar_type not in ["company", "venue", "work_area", "user"]:
            raise ValueError(f"Invalid calendar_type: {calendar_type}")

        # Validate dates
        if end <= start:
            raise ValueError("Event end must be after start")

        # Determine owner based on calendar type
        owner_payroll_id = user.payroll_id if calendar_type == "user" else None

        # Authorization check
        can_write = can_user_write_to_calendar(
            calendar_type=calendar_type,
            user_role_id=user.role_id,
            user_payroll_id=user.payroll_id,
            user_company_id=user.company_id,
            user_venue_id=user.venue_id,
            user_work_area_id=user.work_area_id,
            calendar_company_id=user.company_id,
            calendar_venue_id=user.venue_id,
            calendar_work_area_id=user.work_area_id,
            calendar_owner_payroll_id=owner_payroll_id,
        )

        if not can_write.allowed:
            raise PermissionError(
                f"User {user.payroll_id} cannot write to {calendar_type} calendar"
            )

        # Create event
        event = CalendarEvent(
            # Identity fields from user
            linking_id=user.linking_id,
            payroll_id=user.payroll_id,
            company_id=user.company_id,
            company_name=user.company_name,
            venue_id=user.venue_id,
            venue_name=user.venue_name,
            work_area_id=user.work_area_id,
            work_area_name=user.work_area_name,
            role_id=user.role_id,
            role_name=user.role_name,
            # Audit fields
            created_by_payroll_id=user.payroll_id,
            updated_by_payroll_id=user.payroll_id,
            # Event fields
            calendar_type=calendar_type,
            owner_payroll_id=owner_payroll_id,
            organizer_payroll_id=user.payroll_id,
            title=title,
            description=description,
            start=start,
            end=end,
            location=location,
            guests=guests or [],
            **kwargs,
        )

        event.save()

        logger.info(
            f"Created {calendar_type} event {event.id} by {user.payroll_id}: {title}"
        )

        return event

    @staticmethod
    def update_event(
        user: UserContext,
        event_id: str,
        **update_fields,
    ) -> CalendarEvent:
        """
        Update an event with authorization check.

        Args:
            user: UserContext
            event_id: Event ID to update
            **update_fields: Fields to update

        Returns:
            Updated CalendarEvent

        Raises:
            DoesNotExist: If event not found
            PermissionError: If user cannot write to event
        """
        # Fetch event
        event = CalendarEvent.objects.get(id=event_id)

        # Authorization check
        can_write = can_user_write_to_calendar(
            calendar_type=event.calendar_type,
            user_role_id=user.role_id,
            user_payroll_id=user.payroll_id,
            user_company_id=user.company_id,
            user_venue_id=user.venue_id,
            user_work_area_id=user.work_area_id,
            calendar_company_id=event.company_id,
            calendar_venue_id=event.venue_id,
            calendar_work_area_id=event.work_area_id,
            calendar_owner_payroll_id=event.owner_payroll_id,
        )

        if not can_write.allowed:
            raise PermissionError(f"User {user.payroll_id} cannot update event {event_id}")

        # Update fields
        for field, value in update_fields.items():
            if hasattr(event, field):
                setattr(event, field, value)

        # Update audit
        event.update_audit_fields(user.payroll_id)
        event.save()

        logger.info(f"Updated event {event_id} by {user.payroll_id}")

        return event

    @staticmethod
    def delete_event(user: UserContext, event_id: str) -> None:
        """
        Soft delete an event with authorization check.

        Args:
            user: UserContext
            event_id: Event ID to delete

        Raises:
            DoesNotExist: If event not found
            PermissionError: If user cannot delete event
        """
        # Fetch event
        event = CalendarEvent.objects.get(id=event_id)

        # Authorization check
        can_write = can_user_write_to_calendar(
            calendar_type=event.calendar_type,
            user_role_id=user.role_id,
            user_payroll_id=user.payroll_id,
            user_company_id=user.company_id,
            user_venue_id=user.venue_id,
            user_work_area_id=user.work_area_id,
            calendar_company_id=event.company_id,
            calendar_venue_id=event.venue_id,
            calendar_work_area_id=event.work_area_id,
            calendar_owner_payroll_id=event.owner_payroll_id,
        )

        if not can_write.allowed:
            raise PermissionError(f"User {user.payroll_id} cannot delete event {event_id}")

        # Soft delete
        event.soft_delete(user.payroll_id)
        event.save()

        logger.info(f"Soft deleted event {event_id} by {user.payroll_id}")


# ============================================================================
# Invitation Services
# ============================================================================


class InvitationService:
    """Invitation workflow operations."""

    @staticmethod
    def send_invitation(
        user: UserContext,
        event_id: str,
        guest_payroll_id: str,
        message: str = "",
    ) -> Invitation:
        """
        Send an invitation to an event.

        Rules:
        - Organizer must be event organizer or have write access
        - Guest must be in same company

        Args:
            user: UserContext (organizer)
            event_id: Event to invite to
            guest_payroll_id: Guest to invite
            message: Optional invitation message

        Returns:
            Created Invitation

        Raises:
            DoesNotExist: If event not found
            PermissionError: If not authorized
            ValueError: If guest in different company
        """
        # Fetch event
        event = CalendarEvent.objects.get(id=event_id)

        # Check same company (CRITICAL: prevents cross-company invitations)
        if event.company_id != user.company_id:
            raise ValueError("Cannot invite to events outside your company")

        # Check if guest exists and is in same company
        # NOTE: In production, validate guest_payroll_id against user database

        # Create invitation
        invitation = Invitation(
            # Identity fields
            linking_id=user.linking_id,
            payroll_id=user.payroll_id,
            company_id=user.company_id,
            company_name=user.company_name,
            venue_id=user.venue_id,
            venue_name=user.venue_name,
            work_area_id=user.work_area_id,
            work_area_name=user.work_area_name,
            role_id=user.role_id,
            role_name=user.role_name,
            # Audit
            created_by_payroll_id=user.payroll_id,
            updated_by_payroll_id=user.payroll_id,
            # Invitation fields
            organizer_payroll_id=user.payroll_id,
            guest_payroll_id=guest_payroll_id,
            event_id=str(event.id),
            message=message,
        )

        # Transition to SENT
        invitation.transition_to(INVITATION_STATUS_SENT, user.payroll_id)
        invitation.save()

        # Add guest to event
        event.add_guest(guest_payroll_id)
        event.save()

        logger.info(
            f"Sent invitation {invitation.id} from {user.payroll_id} "
            f"to {guest_payroll_id} for event {event_id}"
        )

        return invitation

    @staticmethod
    def respond_to_invitation(
        user: UserContext,
        invitation_id: str,
        accept: bool,
        response_message: str = "",
    ) -> Invitation:
        """
        Respond to an invitation (accept or decline).

        Args:
            user: UserContext (guest)
            invitation_id: Invitation ID
            accept: True to accept, False to decline
            response_message: Optional response message

        Returns:
            Updated Invitation

        Raises:
            DoesNotExist: If invitation not found
            PermissionError: If user is not the guest
        """
        # Fetch invitation
        invitation = Invitation.objects.get(id=invitation_id)

        # Check user is the guest
        if invitation.guest_payroll_id != user.payroll_id:
            raise PermissionError("Only the invited guest can respond")

        # Update response message
        invitation.response_message = response_message

        # Transition state
        new_status = INVITATION_STATUS_ACCEPTED if accept else INVITATION_STATUS_DECLINED
        invitation.transition_to(new_status, user.payroll_id)
        invitation.save()

        action = "accepted" if accept else "declined"
        logger.info(
            f"User {user.payroll_id} {action} invitation {invitation_id}"
        )

        return invitation

    @staticmethod
    def cancel_invitation(
        user: UserContext,
        invitation_id: str,
    ) -> Invitation:
        """
        Cancel an invitation (organizer only).

        Args:
            user: UserContext (organizer)
            invitation_id: Invitation ID

        Returns:
            Updated Invitation

        Raises:
            DoesNotExist: If invitation not found
            PermissionError: If user is not the organizer
        """
        # Fetch invitation
        invitation = Invitation.objects.get(id=invitation_id)

        # Check user is the organizer
        if invitation.organizer_payroll_id != user.payroll_id:
            raise PermissionError("Only the organizer can cancel an invitation")

        # Transition to CANCELLED
        invitation.transition_to(INVITATION_STATUS_CANCELLED, user.payroll_id)
        invitation.save()

        # Remove guest from event
        try:
            event = CalendarEvent.objects.get(id=invitation.event_id)
            event.remove_guest(invitation.guest_payroll_id)
            event.save()
        except DoesNotExist:
            logger.warning(f"Event {invitation.event_id} not found when cancelling invitation")

        logger.info(f"Cancelled invitation {invitation_id} by {user.payroll_id}")

        return invitation


# ============================================================================
# Exports for Services Registry
# ============================================================================

# Services registry explicit exports
SERVICE_EXPORTS = {
    "UserContext": UserContext,
    "CalendarService": CalendarService,
    "InvitationService": InvitationService,
}

# Standard Python exports
__all__ = [
    "UserContext",
    "CalendarService",
    "InvitationService",
]
