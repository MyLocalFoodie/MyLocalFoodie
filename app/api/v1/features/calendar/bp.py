# ============================================================================
#           app/api/v1/features/calendar/bp.py
#   Production-Ready Calendar API with RBAC, Authentication & Invitations
# ============================================================================
"""
Calendar API Blueprint with comprehensive RBAC authorization.

Endpoints:
    Calendars:
        GET    /api/v1/calendar/calendars           - List authorized calendars
        POST   /api/v1/calendar/calendars           - Create calendar
        GET    /api/v1/calendar/calendars/<id>      - Get calendar details
        PUT    /api/v1/calendar/calendars/<id>      - Update calendar

    Events:
        GET    /api/v1/calendar/events              - List authorized events (time-windowed)
        POST   /api/v1/calendar/events              - Create event
        GET    /api/v1/calendar/events/<id>         - Get event details
        PUT    /api/v1/calendar/events/<id>         - Update event
        DELETE /api/v1/calendar/events/<id>         - Soft delete event

    Invitations:
        POST   /api/v1/calendar/invitations         - Create invitation
        POST   /api/v1/calendar/invitations/<id>/send     - Send invitation
        POST   /api/v1/calendar/invitations/<id>/accept   - Accept invitation
        POST   /api/v1/calendar/invitations/<id>/decline  - Decline invitation
        GET    /api/v1/calendar/invitations/received      - List received invitations

Security:
    - All endpoints require authentication (@require_auth)
    - Server-side RBAC enforced via CalendarAccessPolicy
    - CSRF protection on state-changing operations
    - Input sanitization via MongoDB sanitization decorators
    - Never returns cross-company data
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any

from flask import Blueprint, request, jsonify, current_app, g
from mongoengine import ValidationError

# Authentication & Security
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db
from app.utils.auth.decorators import require_auth
from app.utils.validation.mongodb_sanitization import sanitize_request_json

# Services
from app.services.calendar.calendar_services import (
    CalendarService,
    CalendarEventService,
    InvitationService,
    CalendarServiceError,
    UnauthorizedError,
    NotFoundError,
    InvalidStateError,
)

logger = logging.getLogger(__name__)

# ============================================================================
# Blueprint Registry Metadata
# ============================================================================

__bpname__ = "feature_calendar"
__bpprefix__ = "/api/v1/calendar"
__bptag__ = "calendar"
__bpdescription__ = "Calendar API with RBAC-based sub-calendars and invitations"
__version__ = "2.0.0"

bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


# ============================================================================
# Helper Functions
# ============================================================================

def _get_current_user() -> Dict[str, Any]:
    """
    Get current user from Flask g context.

    Returns:
        User context dict with all identity fields

    Raises:
        ValueError: If user not authenticated or missing required fields
    """
    if not hasattr(g, 'user') or not g.user:
        raise ValueError("User not authenticated")

    user = g.user

    # Validate required fields
    required_fields = [
        'linking_id', 'payroll_id',
        'company_id', 'company_name',
        'venue_id', 'venue_name',
        'work_area_id', 'work_area_name',
        'role_id', 'role_name',
    ]

    missing = [f for f in required_fields if not user.get(f)]
    if missing:
        raise ValueError(f"User missing required fields: {', '.join(missing)}")

    # Not kept in the session: the other venues they lead
    record = _get_db()[USERS_COLLECTION].find_one(
        {"payroll_id": user["payroll_id"]}, {"_id": 0, "other_venue_ids": 1})
    return {**user, "other_venue_ids": (record or {}).get("other_venue_ids")}


def _success(data, status_code=200):
    """Success response wrapper."""
    return jsonify({"success": True, "data": data}), status_code


def _error(message: str, status_code=400, **extra):
    """Error response wrapper."""
    payload = {"success": False, "error": message}
    if extra:
        payload.update(extra)
    return jsonify(payload), status_code


def _parse_iso_datetime(date_str: Optional[str]) -> Optional[datetime]:
    """
    Parse ISO 8601 datetime string to UTC datetime.

    Args:
        date_str: ISO 8601 formatted datetime string

    Returns:
        datetime object in UTC or None

    Raises:
        ValueError: If format invalid
    """
    if not date_str:
        return None

    if len(date_str) > 100:
        raise ValueError("Datetime string too long")

    try:
        # Handle 'Z' suffix
        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        # Ensure UTC
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        raise ValueError(
            f"Invalid datetime format: {date_str}. Use ISO 8601 (e.g., 2025-11-19T10:00:00Z)"
        )


# ============================================================================
# Calendar Endpoints
# ============================================================================

@bp.get("/calendars")
@require_auth
def list_calendars():
    """
    GET /api/v1/calendar/calendars

    List all calendars accessible to current user.

    Query Parameters:
        calendar_type (optional): Filter by type (company/venue/work_area/user)

    Returns:
        200 OK: {"success": true, "data": [...]}
        401 Unauthorized: Not authenticated
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        calendar_type = request.args.get('calendar_type')

        calendars = CalendarService.list_calendars_for_user(
            user=user,
            calendar_type=calendar_type
        )

        data = [cal.to_dict() for cal in calendars]
        logger.info(f"User {user['payroll_id']} listed {len(data)} calendars")

        return _success(data)

    except ValueError as e:
        logger.warning(f"Calendar list failed: {e}")
        return _error(str(e), 401)
    except Exception as e:
        logger.exception("Failed to list calendars")
        return _error("Failed to retrieve calendars", 500)


@bp.post("/calendars")
@require_auth
@sanitize_request_json()
def create_calendar():
    """
    POST /api/v1/calendar/calendars

    Create a new calendar.

    Request Body:
        {
            "calendar_type": "user|company|venue|work_area",
            "display_name": "My Calendar" (optional),
            "description": "Calendar description" (optional)
        }

    Returns:
        201 Created: {"success": true, "data": {...}}
        400 Bad Request: Invalid input
        401 Unauthorized: Not authenticated
        403 Forbidden: Insufficient permissions
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        data = request.get_json() or {}

        calendar_type = data.get('calendar_type')
        if not calendar_type:
            return _error("Missing required field: calendar_type", 400)

        if calendar_type not in ['company', 'venue', 'work_area', 'user']:
            return _error("Invalid calendar_type", 400)

        calendar = CalendarService.create_calendar(
            user=user,
            calendar_type=calendar_type,
            display_name=data.get('display_name'),
            description=data.get('description'),
        )

        logger.info(f"User {user['payroll_id']} created {calendar_type} calendar {calendar.id}")
        return _success(calendar.to_dict(), 201)

    except ValueError as e:
        return _error(str(e), 401)
    except UnauthorizedError as e:
        logger.warning(f"Unauthorized calendar creation: {e}")
        return _error(str(e), 403)
    except ValidationError as e:
        return _error(f"Validation error: {str(e)}", 400)
    except Exception as e:
        logger.exception("Failed to create calendar")
        return _error("Failed to create calendar", 500)


@bp.get("/calendars/<calendar_id>")
@require_auth
def get_calendar(calendar_id: str):
    """
    GET /api/v1/calendar/calendars/<calendar_id>

    Get calendar details with authorization check.

    Returns:
        200 OK: {"success": true, "data": {...}}
        401 Unauthorized: Not authenticated
        403 Forbidden: Insufficient permissions
        404 Not Found: Calendar not found
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()

        calendar = CalendarService.get_calendar_by_id(user, calendar_id)

        return _success(calendar.to_dict())

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except Exception as e:
        logger.exception(f"Failed to get calendar {calendar_id}")
        return _error("Failed to retrieve calendar", 500)


@bp.put("/calendars/<calendar_id>")
@require_auth
@sanitize_request_json()
def update_calendar(calendar_id: str):
    """
    PUT /api/v1/calendar/calendars/<calendar_id>

    Update calendar (partial updates supported).

    Request Body:
        {
            "display_name": "Updated Name",
            "description": "Updated description",
            "is_active": true
        }

    Returns:
        200 OK: {"success": true, "data": {...}}
        400 Bad Request: Invalid input
        401 Unauthorized: Not authenticated
        403 Forbidden: Insufficient permissions
        404 Not Found: Calendar not found
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        data = request.get_json() or {}

        if not data:
            return _error("No update data provided", 400)

        calendar = CalendarService.update_calendar(
            user=user,
            calendar_id=calendar_id,
            **data
        )

        logger.info(f"User {user['payroll_id']} updated calendar {calendar_id}")
        return _success(calendar.to_dict())

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except ValidationError as e:
        return _error(f"Validation error: {str(e)}", 400)
    except Exception as e:
        logger.exception(f"Failed to update calendar {calendar_id}")
        return _error("Failed to update calendar", 500)


# ============================================================================
# Event Endpoints
# ============================================================================

@bp.get("/events")
@require_auth
def list_events():
    """
    GET /api/v1/calendar/events

    List events in date range with authorization.

    Query Parameters:
        start (ISO 8601, required): Range start
        end (ISO 8601, required): Range end
        calendar_type (optional): Filter by calendar type
        limit (int, default 100, max 200): Results limit

    Returns:
        200 OK: {"success": true, "data": [...], "count": 42}
        400 Bad Request: Invalid parameters
        401 Unauthorized: Not authenticated
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()

        # Parse required date range
        start_str = request.args.get('start')
        end_str = request.args.get('end')

        if not start_str or not end_str:
            return _error("Missing required parameters: start and end", 400)

        try:
            start = _parse_iso_datetime(start_str)
            end = _parse_iso_datetime(end_str)
        except ValueError as e:
            return _error(str(e), 400)

        # Parse optional parameters
        calendar_type = request.args.get('calendar_type')
        limit = min(int(request.args.get('limit', 100)), 200)

        # Get authorized events
        events = CalendarEventService.list_events_in_range(
            user=user,
            start=start,
            end=end,
            calendar_type=calendar_type,
            limit=limit,
        )

        data = [event.to_dict() for event in events]
        logger.info(
            f"User {user['payroll_id']} listed {len(data)} events "
            f"from {start_str} to {end_str}"
        )

        return _success({"events": data, "count": len(data)})

    except ValueError as e:
        return _error(str(e), 400 if "format" in str(e).lower() else 401)
    except Exception as e:
        logger.exception("Failed to list events")
        return _error("Failed to retrieve events", 500)


@bp.post("/events")
@require_auth
@sanitize_request_json()
def create_event():
    """
    POST /api/v1/calendar/events

    Create a new calendar event.

    Request Body:
        {
            "calendar_type": "user|company|venue|work_area",
            "title": "Team Meeting",
            "start": "2025-11-19T10:00:00Z",
            "end": "2025-11-19T11:00:00Z",
            "description": "Weekly sync" (optional),
            "location": "Board Room" (optional),
            "guests": ["payroll_123"] (optional),
            "all_day": false (optional)
        }

    Required Fields:
        - calendar_type
        - title
        - start
        - end

    Returns:
        201 Created: {"success": true, "data": {...}}
        400 Bad Request: Invalid input
        401 Unauthorized: Not authenticated
        403 Forbidden: Insufficient permissions
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        data = request.get_json() or {}

        # Validate required fields
        required = ['calendar_type', 'title', 'start', 'end']
        missing = [f for f in required if not data.get(f)]
        if missing:
            return _error(f"Missing required fields: {', '.join(missing)}", 400)

        # Parse dates
        try:
            start = _parse_iso_datetime(data['start'])
            end = _parse_iso_datetime(data['end'])
        except ValueError as e:
            return _error(str(e), 400)

        # Extract optional fields
        optional_fields = {
            k: v for k, v in data.items()
            if k not in ['calendar_type', 'title', 'start', 'end']
        }

        # Create event
        event = CalendarEventService.create_event(
            user=user,
            calendar_type=data['calendar_type'],
            title=data['title'],
            start=start,
            end=end,
            **optional_fields
        )

        logger.info(
            f"User {user['payroll_id']} created {data['calendar_type']} event {event.id}"
        )
        return _success(event.to_dict(), 201)

    except ValueError as e:
        return _error(str(e), 401)
    except UnauthorizedError as e:
        logger.warning(f"Unauthorized event creation: {e}")
        return _error(str(e), 403)
    except ValidationError as e:
        return _error(f"Validation error: {str(e)}", 400)
    except Exception as e:
        logger.exception("Failed to create event")
        return _error("Failed to create event", 500)


@bp.get("/events/<event_id>")
@require_auth
def get_event(event_id: str):
    """
    GET /api/v1/calendar/events/<event_id>

    Get event details with authorization check.

    Returns:
        200 OK: {"success": true, "data": {...}}
        401 Unauthorized: Not authenticated
        403 Forbidden: Insufficient permissions
        404 Not Found: Event not found
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()

        event = CalendarEventService.get_event_by_id(user, event_id)

        return _success(event.to_dict())

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except Exception as e:
        logger.exception(f"Failed to get event {event_id}")
        return _error("Failed to retrieve event", 500)


@bp.put("/events/<event_id>")
@require_auth
@sanitize_request_json()
def update_event(event_id: str):
    """
    PUT /api/v1/calendar/events/<event_id>

    Update event (partial updates supported).

    Request Body:
        {
            "title": "Updated Title",
            "start": "2025-11-19T14:00:00Z",
            "status": "in_progress"
        }

    Returns:
        200 OK: {"success": true, "data": {...}}
        400 Bad Request: Invalid input
        401 Unauthorized: Not authenticated
        403 Forbidden: Insufficient permissions
        404 Not Found: Event not found
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        data = request.get_json() or {}

        if not data:
            return _error("No update data provided", 400)

        # Parse dates if provided
        if 'start' in data:
            try:
                data['start'] = _parse_iso_datetime(data['start'])
            except ValueError as e:
                return _error(str(e), 400)

        if 'end' in data:
            try:
                data['end'] = _parse_iso_datetime(data['end'])
            except ValueError as e:
                return _error(str(e), 400)

        event = CalendarEventService.update_event(
            user=user,
            event_id=event_id,
            **data
        )

        logger.info(f"User {user['payroll_id']} updated event {event_id}")
        return _success(event.to_dict())

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except ValidationError as e:
        return _error(f"Validation error: {str(e)}", 400)
    except Exception as e:
        logger.exception(f"Failed to update event {event_id}")
        return _error("Failed to update event", 500)


@bp.delete("/events/<event_id>")
@require_auth
def delete_event(event_id: str):
    """
    DELETE /api/v1/calendar/events/<event_id>

    Soft delete event with authorization check.

    Returns:
        200 OK: {"success": true, "data": {"message": "...", "deleted_id": "..."}}
        401 Unauthorized: Not authenticated
        403 Forbidden: Insufficient permissions
        404 Not Found: Event not found
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()

        CalendarEventService.delete_event(user, event_id)

        logger.info(f"User {user['payroll_id']} deleted event {event_id}")
        return _success({
            "message": "Event deleted successfully",
            "deleted_id": event_id
        })

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except Exception as e:
        logger.exception(f"Failed to delete event {event_id}")
        return _error("Failed to delete event", 500)


# ============================================================================
# Invitation Endpoints
# ============================================================================

@bp.post("/invitations")
@require_auth
@sanitize_request_json()
def create_invitation():
    """
    POST /api/v1/calendar/invitations

    Create invitation for event.

    Request Body:
        {
            "event_id": "event123",
            "guest_payroll_id": "payroll_456",
            "message": "Please join us" (optional)
        }

    Returns:
        201 Created: {"success": true, "data": {...}}
        400 Bad Request: Invalid input
        401 Unauthorized: Not authenticated
        403 Forbidden: Not organizer or cross-company
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        data = request.get_json() or {}

        event_id = data.get('event_id')
        guest_payroll_id = data.get('guest_payroll_id')

        if not event_id or not guest_payroll_id:
            return _error("Missing required fields: event_id, guest_payroll_id", 400)

        invitation = InvitationService.create_invitation(
            user=user,
            event_id=event_id,
            guest_payroll_id=guest_payroll_id,
            message=data.get('message'),
        )

        logger.info(
            f"User {user['payroll_id']} created invitation {invitation.id} "
            f"for guest {guest_payroll_id}"
        )
        return _success(invitation.to_dict(), 201)

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except InvalidStateError as e:
        return _error(str(e), 400)
    except Exception as e:
        logger.exception("Failed to create invitation")
        return _error("Failed to create invitation", 500)


@bp.post("/invitations/<invitation_id>/send")
@require_auth
def send_invitation(invitation_id: str):
    """
    POST /api/v1/calendar/invitations/<invitation_id>/send

    Send invitation (transition NEW → SENT).

    Returns:
        200 OK: {"success": true, "data": {...}}
        401 Unauthorized: Not authenticated
        403 Forbidden: Not organizer
        404 Not Found: Invitation not found
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()

        invitation = InvitationService.send_invitation(user, invitation_id)

        logger.info(f"User {user['payroll_id']} sent invitation {invitation_id}")
        return _success(invitation.to_dict())

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except InvalidStateError as e:
        return _error(str(e), 400)
    except Exception as e:
        logger.exception(f"Failed to send invitation {invitation_id}")
        return _error("Failed to send invitation", 500)


@bp.post("/invitations/<invitation_id>/accept")
@require_auth
@sanitize_request_json()
def accept_invitation(invitation_id: str):
    """
    POST /api/v1/calendar/invitations/<invitation_id>/accept

    Accept invitation (transition SENT → ACCEPTED).

    Request Body (optional):
        {
            "response_message": "Looking forward to it!"
        }

    Returns:
        200 OK: {"success": true, "data": {...}}
        401 Unauthorized: Not authenticated
        403 Forbidden: Not guest
        404 Not Found: Invitation not found
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        data = request.get_json() or {}

        invitation = InvitationService.accept_invitation(
            user=user,
            invitation_id=invitation_id,
            response_message=data.get('response_message'),
        )

        logger.info(f"User {user['payroll_id']} accepted invitation {invitation_id}")
        return _success(invitation.to_dict())

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except InvalidStateError as e:
        return _error(str(e), 400)
    except Exception as e:
        logger.exception(f"Failed to accept invitation {invitation_id}")
        return _error("Failed to accept invitation", 500)


@bp.post("/invitations/<invitation_id>/decline")
@require_auth
@sanitize_request_json()
def decline_invitation(invitation_id: str):
    """
    POST /api/v1/calendar/invitations/<invitation_id>/decline

    Decline invitation (transition SENT → DECLINED).

    Request Body (optional):
        {
            "response_message": "Sorry, unable to attend"
        }

    Returns:
        200 OK: {"success": true, "data": {...}}
        401 Unauthorized: Not authenticated
        403 Forbidden: Not guest
        404 Not Found: Invitation not found
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        data = request.get_json() or {}

        invitation = InvitationService.decline_invitation(
            user=user,
            invitation_id=invitation_id,
            response_message=data.get('response_message'),
        )

        logger.info(f"User {user['payroll_id']} declined invitation {invitation_id}")
        return _success(invitation.to_dict())

    except ValueError as e:
        return _error(str(e), 401)
    except NotFoundError as e:
        return _error(str(e), 404)
    except UnauthorizedError as e:
        return _error(str(e), 403)
    except InvalidStateError as e:
        return _error(str(e), 400)
    except Exception as e:
        logger.exception(f"Failed to decline invitation {invitation_id}")
        return _error("Failed to decline invitation", 500)


@bp.get("/invitations/received")
@require_auth
def list_received_invitations():
    """
    GET /api/v1/calendar/invitations/received

    List invitations received by current user.

    Query Parameters:
        status (optional): Filter by status (NEW/SENT/ACCEPTED/DECLINED/CANCELLED)

    Returns:
        200 OK: {"success": true, "data": [...]}
        401 Unauthorized: Not authenticated
        500 Internal Server Error: Server error
    """
    try:
        user = _get_current_user()
        status = request.args.get('status')

        invitations = InvitationService.list_invitations_for_guest(
            user=user,
            status=status,
        )

        data = [inv.to_dict() for inv in invitations]
        logger.info(f"User {user['payroll_id']} listed {len(data)} invitations")

        return _success(data)

    except ValueError as e:
        return _error(str(e), 401)
    except Exception as e:
        logger.exception("Failed to list invitations")
        return _error("Failed to retrieve invitations", 500)


# ============================================================================
# Registry Interface
# ============================================================================

def get_blueprint():
    """Expose blueprint for BlueprintRegistry auto-discovery."""
    return bp


__all__ = [
    "bp",
    "get_blueprint",
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
    "__version__",
]
