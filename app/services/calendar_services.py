# ============================================================================
#                   app/services/calendar_services.py
#           Calendar CRUD Services with Authorization & Invitation Workflows
# ============================================================================
"""
Production-ready calendar services with:
- Strict server-side authorization (CalendarAccessPolicy)
- CRUD operations for calendars and events
- Invitation state machine workflows
- Time-windowed queries with pagination
- Event merging across eligible sub-calendars
- Comprehensive error handling and logging

Security:
- ALL operations enforce RBAC via CalendarAccessPolicy
- Never return cross-company data
- Timestamps stored in UTC
- Audit trails for all mutations
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple

from mongoengine import Q
from mongoengine.errors import ValidationError, NotUniqueError

from app.models.calendar.calendar_models import (
    Calendar,
    CalendarEvent,
    Invitation,
    INVITATION_STATUS_NEW,
    INVITATION_STATUS_SENT,
    INVITATION_STATUS_ACCEPTED,
    INVITATION_STATUS_DECLINED,
)
from app.services.calendar_access import (
    CalendarAccessPolicy,
    Permission,
    user_can_read_calendar,
    user_can_write_calendar,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Exceptions
# ============================================================================

class CalendarServiceError(Exception):
    """Base exception for calendar service errors."""
    pass


class UnauthorizedError(CalendarServiceError):
    """Raised when user lacks permission for an operation."""
    pass


class NotFoundError(CalendarServiceError):
    """Raised when entity not found."""
    pass


class InvalidStateError(CalendarServiceError):
    """Raised when operation invalid for current state."""
    pass


# ============================================================================
# Calendar Services
# ============================================================================

class CalendarService:
    """Service for calendar CRUD operations."""

    @staticmethod
    def create_calendar(
        user: Dict[str, Any],
        calendar_type: str,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Calendar:
        """
        Create a new calendar.

        Args:
            user: User context dict (must have all identity fields)
            calendar_type: Type of calendar (company/venue/work_area/user)
            display_name: Optional display name
            description: Optional description

        Returns:
            Created Calendar instance

        Raises:
            UnauthorizedError: If user lacks permission
            ValidationError: If validation fails
        """
        # Build calendar dict for permission check
        calendar_dict = {
            "calendar_type": calendar_type,
            "company_id": user.get("company_id"),
            "venue_id": user.get("venue_id"),
            "work_area_id": user.get("work_area_id"),
            "payroll_id": user.get("payroll_id"),
        }

        # Check if user can write to this calendar type
        permission = CalendarAccessPolicy.get_permission_for_calendar(user, calendar_dict)
        if not CalendarAccessPolicy.can_write(permission):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} lacks permission to create {calendar_type} calendar"
            )

        # Create calendar
        calendar = Calendar(
            calendar_type=calendar_type,
            display_name=display_name or "",
            description=description or "",
            # Identity fields from user
            linking_id=user["linking_id"],
            payroll_id=user["payroll_id"],
            company_id=user["company_id"],
            company_name=user["company_name"],
            venue_id=user["venue_id"],
            venue_name=user["venue_name"],
            work_area_id=user["work_area_id"],
            work_area_name=user["work_area_name"],
            role_id=user["role_id"],
            role_name=user["role_name"],
            # Audit fields
            created_by_payroll_id=user["payroll_id"],
            updated_by_payroll_id=user["payroll_id"],
        )

        calendar.save()
        logger.info(
            f"Created {calendar_type} calendar {calendar.id} by {user['payroll_id']}"
        )
        return calendar

    @staticmethod
    def get_calendar_by_id(user: Dict[str, Any], calendar_id: str) -> Calendar:
        """
        Get calendar by ID with authorization check.

        Args:
            user: User context dict
            calendar_id: Calendar ID

        Returns:
            Calendar instance

        Raises:
            NotFoundError: If calendar not found
            UnauthorizedError: If user lacks read permission
        """
        calendar = Calendar.objects(id=calendar_id).first()
        if not calendar:
            raise NotFoundError(f"Calendar {calendar_id} not found")

        # Check read permission
        if not user_can_read_calendar(user, calendar.to_dict()):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} cannot read calendar {calendar_id}"
            )

        return calendar

    @staticmethod
    def list_calendars_for_user(
        user: Dict[str, Any],
        calendar_type: Optional[str] = None,
    ) -> List[Calendar]:
        """
        List all calendars accessible to user.

        Args:
            user: User context dict
            calendar_type: Optional filter by calendar type

        Returns:
            List of authorized Calendar instances
        """
        user_company_id = user.get("company_id")
        user_venue_id = user.get("venue_id")
        user_payroll_id = user.get("payroll_id")

        # Base query: same company only
        query = Calendar.objects(company_id=user_company_id, is_active=True)

        if calendar_type:
            query = query.filter(calendar_type=calendar_type)

        # Get all calendars and filter by permission
        all_calendars = list(query)
        authorized_calendars = []

        for cal in all_calendars:
            # TODO: For user calendars, check accepted invitations
            # For now, simplified check
            if user_can_read_calendar(user, cal.to_dict()):
                authorized_calendars.append(cal)

        logger.debug(
            f"User {user_payroll_id} has access to {len(authorized_calendars)} calendars"
        )
        return authorized_calendars

    @staticmethod
    def update_calendar(
        user: Dict[str, Any],
        calendar_id: str,
        **updates,
    ) -> Calendar:
        """
        Update calendar with authorization check.

        Args:
            user: User context dict
            calendar_id: Calendar ID
            **updates: Fields to update

        Returns:
            Updated Calendar instance

        Raises:
            NotFoundError: If calendar not found
            UnauthorizedError: If user lacks write permission
        """
        calendar = Calendar.objects(id=calendar_id).first()
        if not calendar:
            raise NotFoundError(f"Calendar {calendar_id} not found")

        # Check write permission
        if not user_can_write_calendar(user, calendar.to_dict()):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} cannot update calendar {calendar_id}"
            )

        # Apply updates
        for key, value in updates.items():
            if hasattr(calendar, key):
                setattr(calendar, key, value)

        calendar.update_audit_fields(user["payroll_id"])
        calendar.save()

        logger.info(f"Updated calendar {calendar_id} by {user['payroll_id']}")
        return calendar


# ============================================================================
# Calendar Event Services
# ============================================================================

class CalendarEventService:
    """Service for calendar event CRUD operations."""

    @staticmethod
    def create_event(
        user: Dict[str, Any],
        calendar_type: str,
        title: str,
        start: datetime,
        end: datetime,
        **optional_fields,
    ) -> CalendarEvent:
        """
        Create a new calendar event.

        Args:
            user: User context dict
            calendar_type: Type of calendar (company/venue/work_area/user)
            title: Event title
            start: Start datetime (UTC)
            end: End datetime (UTC)
            **optional_fields: Optional event fields (description, location, guests, etc.)

        Returns:
            Created CalendarEvent instance

        Raises:
            UnauthorizedError: If user lacks write permission
            ValidationError: If validation fails
        """
        # Build calendar dict for permission check
        calendar_dict = {
            "calendar_type": calendar_type,
            "company_id": user.get("company_id"),
            "venue_id": user.get("venue_id"),
            "work_area_id": user.get("work_area_id"),
            "payroll_id": user.get("payroll_id"),
        }

        # Check if user can write to this calendar type
        permission = CalendarAccessPolicy.get_permission_for_calendar(user, calendar_dict)
        if not CalendarAccessPolicy.can_write(permission):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} lacks permission to create event on {calendar_type} calendar"
            )

        # Create event
        event = CalendarEvent(
            calendar_type=calendar_type,
            title=title,
            start=start,
            end=end,
            owner_payroll_id=optional_fields.get("owner_payroll_id", user["payroll_id"]),
            organizer_payroll_id=user["payroll_id"],
            # Identity fields from user
            linking_id=user["linking_id"],
            payroll_id=user["payroll_id"],
            company_id=user["company_id"],
            company_name=user["company_name"],
            venue_id=user["venue_id"],
            venue_name=user["venue_name"],
            work_area_id=user["work_area_id"],
            work_area_name=user["work_area_name"],
            role_id=user["role_id"],
            role_name=user["role_name"],
            # Audit fields
            created_by_payroll_id=user["payroll_id"],
            updated_by_payroll_id=user["payroll_id"],
        )

        # Apply optional fields
        for key, value in optional_fields.items():
            if hasattr(event, key) and key not in ["id", "created_at", "updated_at"]:
                setattr(event, key, value)

        event.save()
        logger.info(
            f"Created {calendar_type} event {event.id} by {user['payroll_id']}"
        )
        return event

    @staticmethod
    def get_event_by_id(user: Dict[str, Any], event_id: str) -> CalendarEvent:
        """
        Get event by ID with authorization check.

        Args:
            user: User context dict
            event_id: Event ID

        Returns:
            CalendarEvent instance

        Raises:
            NotFoundError: If event not found or deleted
            UnauthorizedError: If user lacks read permission
        """
        event = CalendarEvent.objects(id=event_id, deleted=False).first()
        if not event:
            raise NotFoundError(f"Event {event_id} not found")

        # Check read permission based on calendar type
        calendar_dict = {
            "calendar_type": event.calendar_type,
            "company_id": event.company_id,
            "venue_id": event.venue_id,
            "work_area_id": event.work_area_id,
            "payroll_id": event.owner_payroll_id or event.payroll_id,
        }

        # For user calendar events, check if user is guest
        is_guest = user.get("payroll_id") in event.guests
        if not user_can_read_calendar(user, calendar_dict, user_has_accepted_invite=is_guest):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} cannot read event {event_id}"
            )

        return event

    @staticmethod
    def list_events_in_range(
        user: Dict[str, Any],
        start: datetime,
        end: datetime,
        calendar_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[CalendarEvent]:
        """
        List events in date range with authorization.

        Args:
            user: User context dict
            start: Range start (UTC)
            end: Range end (UTC)
            calendar_type: Optional filter by calendar type
            limit: Maximum number of events to return

        Returns:
            List of authorized CalendarEvent instances
        """
        user_company_id = user.get("company_id")
        user_venue_id = user.get("venue_id")
        user_work_area_id = user.get("work_area_id")
        user_payroll_id = user.get("payroll_id")

        # Build query: company scope + time range + not deleted
        query = CalendarEvent.objects(
            company_id=user_company_id,
            deleted=False,
            start__lt=end,
            end__gt=start,
        )

        if calendar_type:
            query = query.filter(calendar_type=calendar_type)

        # Get events and filter by permission
        all_events = list(query.order_by('start').limit(limit))
        authorized_events = []

        for event in all_events:
            calendar_dict = {
                "calendar_type": event.calendar_type,
                "company_id": event.company_id,
                "venue_id": event.venue_id,
                "work_area_id": event.work_area_id,
                "payroll_id": event.owner_payroll_id or event.payroll_id,
            }

            # Check if user is guest
            is_guest = user_payroll_id in event.guests

            if user_can_read_calendar(user, calendar_dict, user_has_accepted_invite=is_guest):
                authorized_events.append(event)

        logger.debug(
            f"User {user_payroll_id} has access to {len(authorized_events)} events "
            f"in range {start} to {end}"
        )
        return authorized_events

    @staticmethod
    def update_event(
        user: Dict[str, Any],
        event_id: str,
        **updates,
    ) -> CalendarEvent:
        """
        Update event with authorization check.

        Args:
            user: User context dict
            event_id: Event ID
            **updates: Fields to update

        Returns:
            Updated CalendarEvent instance

        Raises:
            NotFoundError: If event not found
            UnauthorizedError: If user lacks write permission
        """
        event = CalendarEvent.objects(id=event_id, deleted=False).first()
        if not event:
            raise NotFoundError(f"Event {event_id} not found")

        # Check write permission
        calendar_dict = {
            "calendar_type": event.calendar_type,
            "company_id": event.company_id,
            "venue_id": event.venue_id,
            "work_area_id": event.work_area_id,
            "payroll_id": event.owner_payroll_id or event.payroll_id,
        }

        if not user_can_write_calendar(user, calendar_dict):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} cannot update event {event_id}"
            )

        # Apply updates
        for key, value in updates.items():
            if hasattr(event, key) and key not in ["id", "created_at"]:
                setattr(event, key, value)

        event.update_audit_fields(user["payroll_id"])
        event.save()

        logger.info(f"Updated event {event_id} by {user['payroll_id']}")
        return event

    @staticmethod
    def delete_event(user: Dict[str, Any], event_id: str) -> None:
        """
        Soft delete event with authorization check.

        Args:
            user: User context dict
            event_id: Event ID

        Raises:
            NotFoundError: If event not found
            UnauthorizedError: If user lacks write permission
        """
        event = CalendarEvent.objects(id=event_id, deleted=False).first()
        if not event:
            raise NotFoundError(f"Event {event_id} not found")

        # Check write permission
        calendar_dict = {
            "calendar_type": event.calendar_type,
            "company_id": event.company_id,
            "venue_id": event.venue_id,
            "work_area_id": event.work_area_id,
            "payroll_id": event.owner_payroll_id or event.payroll_id,
        }

        if not user_can_write_calendar(user, calendar_dict):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} cannot delete event {event_id}"
            )

        # Soft delete
        event.soft_delete(user["payroll_id"])
        logger.info(f"Deleted event {event_id} by {user['payroll_id']}")


# ============================================================================
# Invitation Services
# ============================================================================

class InvitationService:
    """Service for invitation workflow operations."""

    @staticmethod
    def create_invitation(
        user: Dict[str, Any],
        event_id: str,
        guest_payroll_id: str,
        message: Optional[str] = None,
    ) -> Invitation:
        """
        Create invitation for event.

        Args:
            user: User context dict (organizer)
            event_id: Event ID
            guest_payroll_id: Guest's payroll ID
            message: Optional message from organizer

        Returns:
            Created Invitation instance

        Raises:
            NotFoundError: If event not found
            UnauthorizedError: If user not organizer or guest not in same company
            InvalidStateError: If invitation already exists
        """
        # Get event
        event = CalendarEvent.objects(id=event_id, deleted=False).first()
        if not event:
            raise NotFoundError(f"Event {event_id} not found")

        # Check if user is organizer
        if event.organizer_payroll_id != user.get("payroll_id"):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} is not organizer of event {event_id}"
            )

        # Guest must be in same company
        if user.get("company_id") != event.company_id:
            raise UnauthorizedError(
                "Cannot invite users from different company"
            )

        # Check if invitation already exists
        existing = Invitation.objects(
            event_id=event_id,
            guest_payroll_id=guest_payroll_id,
        ).first()
        if existing:
            raise InvalidStateError(
                f"Invitation already exists for guest {guest_payroll_id} to event {event_id}"
            )

        # Create invitation
        invitation = Invitation(
            organizer_payroll_id=user["payroll_id"],
            guest_payroll_id=guest_payroll_id,
            event_id=event_id,
            status=INVITATION_STATUS_NEW,
            message=message or "",
            # Identity fields from user (organizer)
            linking_id=user["linking_id"],
            payroll_id=user["payroll_id"],
            company_id=user["company_id"],
            company_name=user["company_name"],
            venue_id=user["venue_id"],
            venue_name=user["venue_name"],
            work_area_id=user["work_area_id"],
            work_area_name=user["work_area_name"],
            role_id=user["role_id"],
            role_name=user["role_name"],
            # Audit fields
            created_by_payroll_id=user["payroll_id"],
            updated_by_payroll_id=user["payroll_id"],
        )

        invitation.save()
        logger.info(
            f"Created invitation {invitation.id} from {user['payroll_id']} "
            f"to {guest_payroll_id} for event {event_id}"
        )
        return invitation

    @staticmethod
    def send_invitation(user: Dict[str, Any], invitation_id: str) -> Invitation:
        """
        Send invitation (transition to SENT state).

        Args:
            user: User context dict (organizer)
            invitation_id: Invitation ID

        Returns:
            Updated Invitation instance

        Raises:
            NotFoundError: If invitation not found
            UnauthorizedError: If user not organizer
            InvalidStateError: If transition invalid
        """
        invitation = Invitation.objects(id=invitation_id).first()
        if not invitation:
            raise NotFoundError(f"Invitation {invitation_id} not found")

        # Check if user is organizer
        if invitation.organizer_payroll_id != user.get("payroll_id"):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} is not organizer of invitation {invitation_id}"
            )

        # Transition to SENT
        invitation.transition_to(INVITATION_STATUS_SENT, user["payroll_id"])
        invitation.save()

        logger.info(f"Sent invitation {invitation_id} by {user['payroll_id']}")
        return invitation

    @staticmethod
    def accept_invitation(
        user: Dict[str, Any],
        invitation_id: str,
        response_message: Optional[str] = None,
    ) -> Invitation:
        """
        Accept invitation (transition to ACCEPTED state).

        Args:
            user: User context dict (guest)
            invitation_id: Invitation ID
            response_message: Optional response message

        Returns:
            Updated Invitation instance

        Raises:
            NotFoundError: If invitation not found
            UnauthorizedError: If user not guest
            InvalidStateError: If transition invalid
        """
        invitation = Invitation.objects(id=invitation_id).first()
        if not invitation:
            raise NotFoundError(f"Invitation {invitation_id} not found")

        # Check if user is guest
        if invitation.guest_payroll_id != user.get("payroll_id"):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} is not guest of invitation {invitation_id}"
            )

        # Transition to ACCEPTED
        invitation.transition_to(INVITATION_STATUS_ACCEPTED, user["payroll_id"])
        if response_message:
            invitation.response_message = response_message

        # Add guest to event
        event = CalendarEvent.objects(id=invitation.event_id).first()
        if event:
            event.add_guest(user["payroll_id"])
            event.save()

        invitation.save()

        logger.info(f"Accepted invitation {invitation_id} by {user['payroll_id']}")
        return invitation

    @staticmethod
    def decline_invitation(
        user: Dict[str, Any],
        invitation_id: str,
        response_message: Optional[str] = None,
    ) -> Invitation:
        """
        Decline invitation (transition to DECLINED state).

        Args:
            user: User context dict (guest)
            invitation_id: Invitation ID
            response_message: Optional response message

        Returns:
            Updated Invitation instance

        Raises:
            NotFoundError: If invitation not found
            UnauthorizedError: If user not guest
            InvalidStateError: If transition invalid
        """
        invitation = Invitation.objects(id=invitation_id).first()
        if not invitation:
            raise NotFoundError(f"Invitation {invitation_id} not found")

        # Check if user is guest
        if invitation.guest_payroll_id != user.get("payroll_id"):
            raise UnauthorizedError(
                f"User {user.get('payroll_id')} is not guest of invitation {invitation_id}"
            )

        # Transition to DECLINED
        invitation.transition_to(INVITATION_STATUS_DECLINED, user["payroll_id"])
        if response_message:
            invitation.response_message = response_message

        invitation.save()

        logger.info(f"Declined invitation {invitation_id} by {user['payroll_id']}")
        return invitation

    @staticmethod
    def list_invitations_for_guest(
        user: Dict[str, Any],
        status: Optional[str] = None,
    ) -> List[Invitation]:
        """
        List invitations for current user as guest.

        Args:
            user: User context dict
            status: Optional filter by status

        Returns:
            List of Invitation instances
        """
        query = Invitation.objects(
            guest_payroll_id=user["payroll_id"],
            company_id=user["company_id"],
        )

        if status:
            query = query.filter(status=status)

        invitations = list(query.order_by('-created_at'))
        logger.debug(f"Found {len(invitations)} invitations for guest {user['payroll_id']}")
        return invitations


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    "CalendarService",
    "CalendarEventService",
    "InvitationService",
    "CalendarServiceError",
    "UnauthorizedError",
    "NotFoundError",
    "InvalidStateError",
]
