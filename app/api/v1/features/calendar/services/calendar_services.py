# ============================================================================
#      app/services/calendar/calendar_services.py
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
from app.modules.auth import VENUE, Access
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
# Custom Exceptions
# ============================================================================


class CalendarServiceError(Exception):
    """Base exception for calendar service errors."""
    pass


class UnauthorizedError(CalendarServiceError):
    """Raised when user lacks permission for the requested operation."""
    pass


class NotFoundError(CalendarServiceError):
    """Raised when a requested resource is not found."""
    pass


class InvalidStateError(CalendarServiceError):
    """Raised when an operation is invalid for the current state."""
    pass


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
        other_venue_ids: Optional[List[str]] = None,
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
        self.other_venue_ids = other_venue_ids or []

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
# Helper: Convert dict or UserContext to UserContext
# ============================================================================


def _to_user_context(user) -> UserContext:
    """Convert user dict or UserContext to UserContext."""
    if isinstance(user, UserContext):
        return user
    if isinstance(user, dict):
        return UserContext(
            payroll_id=user.get("payroll_id", ""),
            linking_id=user.get("linking_id", ""),
            company_id=user.get("company_id", ""),
            company_name=user.get("company_name", ""),
            venue_id=user.get("venue_id", ""),
            venue_name=user.get("venue_name", ""),
            work_area_id=user.get("work_area_id", ""),
            work_area_name=user.get("work_area_name", ""),
            role_id=user.get("role_id", ""),
            role_name=user.get("role_name", ""),
            first_name=user.get("first_name", ""),
            last_name=user.get("last_name", ""),
            other_venue_ids=user.get("other_venue_ids"),
        )
    raise TypeError(f"Expected dict or UserContext, got {type(user)}")


def _shared_events(ctx: UserContext) -> List[Q]:
    """Venue and work area events this person can see, the same as can_user_read_calendar."""
    access = Access({
        "role_id": ctx.role_id, "venue_id": ctx.venue_id, "other_venue_ids": ctx.other_venue_ids})
    venue, work_area = {"venue_id": ctx.venue_id}, {"venue_id": ctx.venue_id, "work_area_id": ctx.work_area_id}
    if access.whole_company("calendars.see"):
        venue, work_area = {}, {}
    elif access.scope("calendars.see") == VENUE:
        venue = work_area = {"venue_id__in": access.venues}
    return [Q(calendar_type="venue", **venue), Q(calendar_type="work_area", **work_area)]


# ============================================================================
# Calendar Services
# ============================================================================


class CalendarService:
    """Calendar CRUD operations with authorization."""

    @staticmethod
    def list_calendars_for_user(
        user,
        calendar_type: Optional[str] = None,
    ) -> List[Calendar]:
        """
        List calendars accessible to the user.

        Args:
            user: UserContext or dict with user identity fields
            calendar_type: Optional filter by calendar type

        Returns:
            List of Calendar objects the user can read
        """
        ctx = _to_user_context(user)
        query = Q(company_id=ctx.company_id, is_active=True)
        if calendar_type:
            query &= Q(calendar_type=calendar_type)

        calendars = Calendar.objects(query).order_by("calendar_type", "display_name")

        result = []
        for cal in calendars:
            can_read = can_user_read_calendar(
                calendar_type=cal.calendar_type,
                user_role_id=ctx.role_id,
                user_payroll_id=ctx.payroll_id,
                user_company_id=ctx.company_id,
                user_venue_id=ctx.venue_id,
                user_work_area_id=ctx.work_area_id,
                user_other_venue_ids=ctx.other_venue_ids,
                calendar_company_id=cal.company_id,
                calendar_venue_id=cal.venue_id,
                calendar_work_area_id=cal.work_area_id,
                calendar_owner_payroll_id=cal.payroll_id,
            )
            if can_read.allowed:
                result.append(cal)

        logger.info(
            f"User {ctx.payroll_id} listed {len(result)} calendars "
            f"(type filter: {calendar_type})"
        )
        return result

    @staticmethod
    def create_calendar(
        user,
        calendar_type: str,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Calendar:
        """
        Create a new calendar with authorization check.

        Args:
            user: UserContext or dict
            calendar_type: Type (company/venue/work_area/user)
            display_name: Optional display name
            description: Optional description

        Returns:
            Created Calendar

        Raises:
            UnauthorizedError: If user cannot create this calendar type
            ValueError: If validation fails
        """
        ctx = _to_user_context(user)

        if calendar_type not in ["company", "venue", "work_area", "user"]:
            raise ValueError(f"Invalid calendar_type: {calendar_type}")

        owner_payroll_id = ctx.payroll_id if calendar_type == "user" else None

        can_write = can_user_write_to_calendar(
            calendar_type=calendar_type,
            user_role_id=ctx.role_id,
            user_payroll_id=ctx.payroll_id,
            user_company_id=ctx.company_id,
            user_venue_id=ctx.venue_id,
            user_work_area_id=ctx.work_area_id,
            calendar_company_id=ctx.company_id,
            calendar_venue_id=ctx.venue_id,
            calendar_work_area_id=ctx.work_area_id,
            calendar_owner_payroll_id=owner_payroll_id,
        )
        if not can_write.can_write:
            raise UnauthorizedError(
                f"User {ctx.payroll_id} cannot create {calendar_type} calendar"
            )

        if not display_name:
            display_name = f"{ctx.first_name or ctx.payroll_id}'s {calendar_type} calendar"

        calendar = Calendar(
            linking_id=ctx.linking_id,
            payroll_id=ctx.payroll_id,
            company_id=ctx.company_id,
            company_name=ctx.company_name,
            venue_id=ctx.venue_id,
            venue_name=ctx.venue_name,
            work_area_id=ctx.work_area_id,
            work_area_name=ctx.work_area_name,
            role_id=ctx.role_id,
            role_name=ctx.role_name,
            created_by_payroll_id=ctx.payroll_id,
            updated_by_payroll_id=ctx.payroll_id,
            calendar_type=calendar_type,
            display_name=display_name,
            description=description or "",
        )
        calendar.save()

        logger.info(
            f"Created {calendar_type} calendar {calendar.id} by {ctx.payroll_id}"
        )
        return calendar

    @staticmethod
    def get_calendar_by_id(user, calendar_id: str) -> Calendar:
        """
        Get calendar by ID with authorization check.

        Args:
            user: UserContext or dict
            calendar_id: Calendar ID

        Returns:
            Calendar object

        Raises:
            NotFoundError: If calendar not found
            UnauthorizedError: If user cannot read this calendar
        """
        ctx = _to_user_context(user)

        try:
            calendar = Calendar.objects.get(id=calendar_id)
        except DoesNotExist:
            raise NotFoundError(f"Calendar {calendar_id} not found")

        can_read = can_user_read_calendar(
            calendar_type=calendar.calendar_type,
            user_role_id=ctx.role_id,
            user_payroll_id=ctx.payroll_id,
            user_company_id=ctx.company_id,
            user_venue_id=ctx.venue_id,
            user_work_area_id=ctx.work_area_id,
            user_other_venue_ids=ctx.other_venue_ids,
            calendar_company_id=calendar.company_id,
            calendar_venue_id=calendar.venue_id,
            calendar_work_area_id=calendar.work_area_id,
            calendar_owner_payroll_id=calendar.payroll_id,
        )
        if not can_read.allowed:
            raise UnauthorizedError(
                f"User {ctx.payroll_id} cannot access calendar {calendar_id}"
            )

        return calendar

    @staticmethod
    def update_calendar(user, calendar_id: str, **update_fields) -> Calendar:
        """
        Update a calendar with authorization check.

        Args:
            user: UserContext or dict
            calendar_id: Calendar ID
            **update_fields: Fields to update

        Returns:
            Updated Calendar

        Raises:
            NotFoundError: If calendar not found
            UnauthorizedError: If user cannot write to this calendar
        """
        ctx = _to_user_context(user)

        try:
            calendar = Calendar.objects.get(id=calendar_id)
        except DoesNotExist:
            raise NotFoundError(f"Calendar {calendar_id} not found")

        can_write = can_user_write_to_calendar(
            calendar_type=calendar.calendar_type,
            user_role_id=ctx.role_id,
            user_payroll_id=ctx.payroll_id,
            user_company_id=ctx.company_id,
            user_venue_id=ctx.venue_id,
            user_work_area_id=ctx.work_area_id,
            calendar_company_id=calendar.company_id,
            calendar_venue_id=calendar.venue_id,
            calendar_work_area_id=calendar.work_area_id,
            calendar_owner_payroll_id=calendar.payroll_id,
        )
        if not can_write.can_write:
            raise UnauthorizedError(
                f"User {ctx.payroll_id} cannot update calendar {calendar_id}"
            )

        allowed_fields = {"display_name", "description", "is_active"}
        for field, value in update_fields.items():
            if field in allowed_fields and hasattr(calendar, field):
                setattr(calendar, field, value)

        calendar.update_audit_fields(ctx.payroll_id)
        calendar.save()

        logger.info(f"Updated calendar {calendar_id} by {ctx.payroll_id}")
        return calendar

    @staticmethod
    def get_user_authorized_events(
        user: UserContext,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[CalendarEvent]:
        """
        Get all events authorized for user across all calendars.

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
            *_shared_events(user),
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
            UnauthorizedError: If user cannot write to calendar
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
            raise UnauthorizedError(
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
            NotFoundError: If event not found
            UnauthorizedError: If user cannot write to event
        """
        try:
            event = CalendarEvent.objects.get(id=event_id)
        except DoesNotExist:
            raise NotFoundError(f"Event {event_id} not found")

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

        if not can_write.can_write:
            raise UnauthorizedError(
                f"User {user.payroll_id} cannot update event {event_id}"
            )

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
            NotFoundError: If event not found
            UnauthorizedError: If user cannot delete event
        """
        try:
            event = CalendarEvent.objects.get(id=event_id)
        except DoesNotExist:
            raise NotFoundError(f"Event {event_id} not found")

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

        if not can_write.can_write:
            raise UnauthorizedError(
                f"User {user.payroll_id} cannot delete event {event_id}"
            )

        # Soft delete
        event.soft_delete(user.payroll_id)
        event.save()

        logger.info(f"Soft deleted event {event_id} by {user.payroll_id}")


# ============================================================================
# Calendar Event Services
# ============================================================================


class CalendarEventService:
    """Calendar event CRUD operations with authorization.

    Provides a dict-friendly API surface that delegates to CalendarService
    for core operations.
    """

    @staticmethod
    def list_events_in_range(
        user,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        calendar_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[CalendarEvent]:
        """
        List events in a date range with authorization filtering.

        Args:
            user: UserContext or dict
            start: Range start
            end: Range end
            calendar_type: Optional filter by calendar type
            limit: Max results

        Returns:
            List of authorized CalendarEvent objects
        """
        ctx = _to_user_context(user)

        query = Q(company_id=ctx.company_id, deleted=False)

        sub_queries = [
            Q(calendar_type="user", owner_payroll_id=ctx.payroll_id),
            Q(calendar_type="company"),
            *_shared_events(ctx),
            Q(guests=ctx.payroll_id),
        ]
        query &= (
            sub_queries[0]
            | sub_queries[1]
            | sub_queries[2]
            | sub_queries[3]
            | sub_queries[4]
        )

        if calendar_type:
            query &= Q(calendar_type=calendar_type)

        if start and end:
            query &= Q(start__lt=end, end__gt=start)
        elif start:
            query &= Q(end__gte=start)
        elif end:
            query &= Q(start__lte=end)

        events = CalendarEvent.objects(query).order_by("start").limit(limit)

        logger.info(
            f"Retrieved {len(events)} events for user {ctx.payroll_id} "
            f"(range: {start} to {end}, type: {calendar_type})"
        )
        return list(events)

    @staticmethod
    def create_event(
        user,
        calendar_type: str,
        title: str,
        start: datetime,
        end: datetime,
        **kwargs,
    ) -> CalendarEvent:
        """
        Create a calendar event with authorization check.

        Args:
            user: UserContext or dict
            calendar_type: Type (company/venue/work_area/user)
            title: Event title
            start: Start time (UTC)
            end: End time (UTC)
            **kwargs: Additional event fields

        Returns:
            Created CalendarEvent
        """
        ctx = _to_user_context(user)
        return CalendarService.create_event(
            ctx, calendar_type, title, start, end, **kwargs
        )

    @staticmethod
    def get_event_by_id(user, event_id: str) -> CalendarEvent:
        """
        Get event by ID with authorization check.

        Args:
            user: UserContext or dict
            event_id: Event ID

        Returns:
            CalendarEvent object

        Raises:
            NotFoundError: If event not found
            UnauthorizedError: If user cannot read this event
        """
        ctx = _to_user_context(user)

        try:
            event = CalendarEvent.objects.get(id=event_id, deleted=False)
        except DoesNotExist:
            raise NotFoundError(f"Event {event_id} not found")

        can_read = can_user_read_calendar(
            calendar_type=event.calendar_type,
            user_role_id=ctx.role_id,
            user_payroll_id=ctx.payroll_id,
            user_company_id=ctx.company_id,
            user_venue_id=ctx.venue_id,
            user_work_area_id=ctx.work_area_id,
            user_other_venue_ids=ctx.other_venue_ids,
            calendar_company_id=event.company_id,
            calendar_venue_id=event.venue_id,
            calendar_work_area_id=event.work_area_id,
            calendar_owner_payroll_id=event.owner_payroll_id,
        )
        if not can_read.allowed:
            raise UnauthorizedError(
                f"User {ctx.payroll_id} cannot access event {event_id}"
            )

        return event

    @staticmethod
    def update_event(user, event_id: str, **update_fields) -> CalendarEvent:
        """
        Update an event with authorization check.

        Args:
            user: UserContext or dict
            event_id: Event ID
            **update_fields: Fields to update

        Returns:
            Updated CalendarEvent
        """
        ctx = _to_user_context(user)
        return CalendarService.update_event(ctx, event_id, **update_fields)

    @staticmethod
    def delete_event(user, event_id: str) -> None:
        """
        Soft delete an event with authorization check.

        Args:
            user: UserContext or dict
            event_id: Event ID
        """
        ctx = _to_user_context(user)
        CalendarService.delete_event(ctx, event_id)


# ============================================================================
# Invitation Services
# ============================================================================


class InvitationService:
    """Invitation workflow operations."""

    @staticmethod
    def create_invitation(
        user,
        event_id: str,
        guest_payroll_id: str,
        message: Optional[str] = None,
    ) -> Invitation:
        """
        Create an invitation in NEW state.

        Args:
            user: UserContext or dict (organizer)
            event_id: Event to invite to
            guest_payroll_id: Guest to invite
            message: Optional invitation message

        Returns:
            Created Invitation in NEW state

        Raises:
            NotFoundError: If event not found
            UnauthorizedError: If not authorized
            InvalidStateError: If guest in different company
        """
        ctx = _to_user_context(user)

        try:
            event = CalendarEvent.objects.get(id=event_id)
        except DoesNotExist:
            raise NotFoundError(f"Event {event_id} not found")

        if event.company_id != ctx.company_id:
            raise InvalidStateError(
                "Cannot invite to events outside your company"
            )

        invitation = Invitation(
            linking_id=ctx.linking_id,
            payroll_id=ctx.payroll_id,
            company_id=ctx.company_id,
            company_name=ctx.company_name,
            venue_id=ctx.venue_id,
            venue_name=ctx.venue_name,
            work_area_id=ctx.work_area_id,
            work_area_name=ctx.work_area_name,
            role_id=ctx.role_id,
            role_name=ctx.role_name,
            created_by_payroll_id=ctx.payroll_id,
            updated_by_payroll_id=ctx.payroll_id,
            organizer_payroll_id=ctx.payroll_id,
            guest_payroll_id=guest_payroll_id,
            event_id=str(event.id),
            message=message or "",
        )
        invitation.save()

        event.add_guest(guest_payroll_id)
        event.save()

        logger.info(
            f"Created invitation {invitation.id} from {ctx.payroll_id} "
            f"to {guest_payroll_id} for event {event_id}"
        )
        return invitation

    @staticmethod
    def send_invitation(
        user,
        invitation_id: str,
    ) -> Invitation:
        """
        Send an invitation (transition NEW -> SENT).

        Args:
            user: UserContext or dict (organizer)
            invitation_id: Invitation ID to send

        Returns:
            Updated Invitation

        Raises:
            NotFoundError: If invitation not found
            UnauthorizedError: If not the organizer
            InvalidStateError: If transition is invalid
        """
        ctx = _to_user_context(user)

        try:
            invitation = Invitation.objects.get(id=invitation_id, company_id=ctx.company_id)
        except DoesNotExist:
            raise NotFoundError(f"Invitation {invitation_id} not found")

        if invitation.organizer_payroll_id != ctx.payroll_id:
            raise UnauthorizedError("Only the organizer can send invitations")

        try:
            invitation.transition_to(INVITATION_STATUS_SENT, ctx.payroll_id)
        except ValueError as e:
            raise InvalidStateError(str(e))

        invitation.save()

        logger.info(
            f"Sent invitation {invitation_id} by {ctx.payroll_id}"
        )
        return invitation

    @staticmethod
    def accept_invitation(
        user,
        invitation_id: str,
        response_message: Optional[str] = None,
    ) -> Invitation:
        """
        Accept an invitation (transition SENT -> ACCEPTED).

        Args:
            user: UserContext or dict (guest)
            invitation_id: Invitation ID
            response_message: Optional response message

        Returns:
            Updated Invitation

        Raises:
            NotFoundError: If invitation not found
            UnauthorizedError: If not the guest
            InvalidStateError: If transition is invalid
        """
        ctx = _to_user_context(user)

        try:
            invitation = Invitation.objects.get(id=invitation_id, company_id=ctx.company_id)
        except DoesNotExist:
            raise NotFoundError(f"Invitation {invitation_id} not found")

        if invitation.guest_payroll_id != ctx.payroll_id:
            raise UnauthorizedError("Only the invited guest can respond")

        if response_message:
            invitation.response_message = response_message

        try:
            invitation.transition_to(INVITATION_STATUS_ACCEPTED, ctx.payroll_id)
        except ValueError as e:
            raise InvalidStateError(str(e))

        invitation.save()

        logger.info(f"User {ctx.payroll_id} accepted invitation {invitation_id}")
        return invitation

    @staticmethod
    def decline_invitation(
        user,
        invitation_id: str,
        response_message: Optional[str] = None,
    ) -> Invitation:
        """
        Decline an invitation (transition SENT -> DECLINED).

        Args:
            user: UserContext or dict (guest)
            invitation_id: Invitation ID
            response_message: Optional response message

        Returns:
            Updated Invitation

        Raises:
            NotFoundError: If invitation not found
            UnauthorizedError: If not the guest
            InvalidStateError: If transition is invalid
        """
        ctx = _to_user_context(user)

        try:
            invitation = Invitation.objects.get(id=invitation_id, company_id=ctx.company_id)
        except DoesNotExist:
            raise NotFoundError(f"Invitation {invitation_id} not found")

        if invitation.guest_payroll_id != ctx.payroll_id:
            raise UnauthorizedError("Only the invited guest can respond")

        if response_message:
            invitation.response_message = response_message

        try:
            invitation.transition_to(INVITATION_STATUS_DECLINED, ctx.payroll_id)
        except ValueError as e:
            raise InvalidStateError(str(e))

        invitation.save()

        logger.info(f"User {ctx.payroll_id} declined invitation {invitation_id}")
        return invitation

    @staticmethod
    def list_invitations_for_guest(
        user,
        status: Optional[str] = None,
    ) -> List[Invitation]:
        """
        List invitations received by the user.

        Args:
            user: UserContext or dict
            status: Optional status filter

        Returns:
            List of Invitation objects
        """
        ctx = _to_user_context(user)

        query = Q(
            guest_payroll_id=ctx.payroll_id,
            company_id=ctx.company_id,
        )
        if status:
            query &= Q(status=status)

        invitations = Invitation.objects(query).order_by("-created_at")

        logger.info(
            f"User {ctx.payroll_id} listed {len(invitations)} received invitations"
        )
        return list(invitations)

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
        invitation = Invitation.objects.get(id=invitation_id, company_id=user.company_id)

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
        invitation = Invitation.objects.get(id=invitation_id, company_id=user.company_id)

        # Check user is the organizer
        if invitation.organizer_payroll_id != user.payroll_id:
            raise PermissionError("Only the organizer can cancel an invitation")

        # Transition to CANCELLED
        invitation.transition_to(INVITATION_STATUS_CANCELLED, user.payroll_id)
        invitation.save()

        # Remove guest from event
        try:
            event = CalendarEvent.objects.get(id=invitation.event_id, company_id=user.company_id)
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
    "CalendarEventService": CalendarEventService,
    "InvitationService": InvitationService,
    "CalendarServiceError": CalendarServiceError,
    "UnauthorizedError": UnauthorizedError,
    "NotFoundError": NotFoundError,
    "InvalidStateError": InvalidStateError,
}

# Standard Python exports
__all__ = [
    "UserContext",
    "CalendarService",
    "CalendarEventService",
    "InvitationService",
    "CalendarServiceError",
    "UnauthorizedError",
    "NotFoundError",
    "InvalidStateError",
]
