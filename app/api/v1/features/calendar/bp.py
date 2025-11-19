# app/api/v1/features/calendar/bp.py
# -*- coding: utf-8 -*-
"""
Calendar Events API Blueprint

Provides RESTful endpoints for managing calendar events:
- GET    /api/v1/calendar/events       - List events with filtering
- POST   /api/v1/calendar/events       - Create event
- GET    /api/v1/calendar/events/<id>  - Get single event
- PUT    /api/v1/calendar/events/<id>  - Update event
- DELETE /api/v1/calendar/events/<id>  - Delete event
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from flask import Blueprint, request, jsonify, current_app
from mongoengine import DoesNotExist, ValidationError

from app.models.calendar.calendar_models import CalendarEvent

logger = logging.getLogger(__name__)

# Registry metadata (for BlueprintRegistry auto-discovery)
__bpname__ = "feature_calendar"
__bpprefix__ = "/api/v1/calendar"
__bptag__ = "calendar"
__bpdescription__ = "Calendar events API for scheduling shifts, meetings, and deadlines"
__version__ = "1.0.0"

# Blueprint instance
bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


# ------------------------------------------------------------------ #
# Helper Functions
# ------------------------------------------------------------------ #

def _bad_request(msg: str, **extra):
    """400 Bad Request - Client error (invalid input)"""
    payload = {"success": False, "error": msg}
    if extra:
        payload.update(extra)
    return jsonify(payload), 400


def _not_found(msg: str = "Resource not found"):
    """404 Not Found - Resource does not exist"""
    return jsonify({"success": False, "error": msg}), 404


def _server_error(msg: str, exc: Optional[Exception] = None):
    """500 Internal Server Error - Server-side error"""
    payload = {"success": False, "error": msg}
    if exc is not None:
        logger.exception(msg)
        if current_app.debug:
            payload["debug"] = {
                "type": type(exc).__name__,
                "message": str(exc),
            }
    return jsonify(payload), 500


def _success(data, status_code=200):
    """Success response wrapper"""
    return jsonify({"success": True, "data": data}), status_code


def parse_iso_date(date_str: str) -> Optional[datetime]:
    """
    Parse ISO 8601 date string to datetime object.

    Args:
        date_str: ISO 8601 formatted date string (e.g., "2025-11-18T00:00:00Z")

    Returns:
        datetime object or None if empty

    Raises:
        ValueError: If date format is invalid
    """
    if not date_str:
        return None

    # Limit string length to prevent DoS
    if len(date_str) > 100:
        raise ValueError("Date string too long")

    try:
        # Python 3.7+ fromisoformat (handles 'Z' with replacement)
        return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    except Exception:
        raise ValueError(
            f"Invalid date format: {date_str}. "
            "Use ISO 8601 format (e.g., 2025-11-18T00:00:00Z)"
        )


# ------------------------------------------------------------------ #
# Routes
# ------------------------------------------------------------------ #

@bp.get("/events")
def list_events():
    """
    GET /api/v1/calendar/events

    List events with filtering and pagination.

    Query Parameters:
        - start_date (ISO 8601): Filter events starting on/after this date
        - end_date (ISO 8601): Filter events ending on/before this date
        - venue_id (string): Filter by venue
        - user_id (string): Filter by assigned user
        - event_type (string): Filter by event type
        - limit (int): Max results per page (default: 50, max: 200)
        - skip (int): Pagination offset (default: 0)

    Returns:
        200 OK: {
            "success": true,
            "data": [...],
            "count": 20,
            "total": 127,
            "limit": 50,
            "skip": 0
        }
        400 Bad Request: Invalid parameters
        500 Internal Server Error: Server error
    """
    try:
        # Parse pagination parameters
        try:
            limit = int(request.args.get("limit", 50))
            skip = int(request.args.get("skip", 0))
        except (TypeError, ValueError):
            return _bad_request("Invalid pagination parameters")

        # Enforce limits
        limit = max(1, min(limit, 200))  # Clamp between 1 and 200
        skip = max(0, skip)  # Non-negative only

        # Parse filter parameters
        query = {}

        # Date range filters
        start_date_str = request.args.get("start_date")
        if start_date_str:
            try:
                start_date = parse_iso_date(start_date_str)
                query["start_date__gte"] = start_date
            except ValueError as e:
                return _bad_request(str(e))

        end_date_str = request.args.get("end_date")
        if end_date_str:
            try:
                end_date = parse_iso_date(end_date_str)
                query["end_date__lte"] = end_date
            except ValueError as e:
                return _bad_request(str(e))

        # Other filters
        venue_id = request.args.get("venue_id")
        if venue_id:
            query["venue_id"] = venue_id

        user_id = request.args.get("user_id")
        if user_id:
            query["user_id"] = user_id

        event_type = request.args.get("event_type")
        if event_type:
            # Validate event_type
            valid_types = ["shift", "meeting", "deadline", "holiday", "maintenance", "other"]
            if event_type not in valid_types:
                return _bad_request(
                    f"Invalid event_type. Must be one of: {', '.join(valid_types)}"
                )
            query["event_type"] = event_type

        # Execute query
        events = CalendarEvent.objects(**query).skip(skip).limit(limit).order_by("start")
        total = CalendarEvent.objects(**query).count()

        # Serialize results
        data = [event.to_dict() for event in events]

        logger.info(
            f"Calendar API: Listed {len(data)} events (total: {total}, "
            f"limit: {limit}, skip: {skip}, filters: {query})"
        )

        return _success({
            "data": data,
            "count": len(data),
            "total": total,
            "limit": limit,
            "skip": skip,
        })

    except Exception as e:
        logger.exception("Calendar API: Failed to list events")
        return _server_error("Failed to retrieve events", exc=e)


@bp.post("/events")
def create_event():
    """
    POST /api/v1/calendar/events

    Create a new calendar event.

    Request Body:
        {
            "title": "Team Meeting",
            "description": "Weekly ops meeting",
            "start_date": "2025-11-18T10:00:00Z",
            "end_date": "2025-11-18T11:00:00Z",
            "event_type": "meeting",
            "venue_id": "venue123",
            "user_id": "user456"
        }

    Required Fields:
        - title (max 200 characters)
        - start_date (ISO 8601)
        - event_type (enum: shift, meeting, deadline, holiday, maintenance, other)

    Returns:
        201 Created: {"success": true, "data": {...}}
        400 Bad Request: Invalid input
        500 Internal Server Error: Server error
    """
    try:
        data = request.get_json(silent=True) or {}

        # Validate required fields
        if not data.get("title"):
            return _bad_request("Missing required field: title")

        if not data.get("start_date"):
            return _bad_request("Missing required field: start_date")

        if not data.get("event_type"):
            return _bad_request("Missing required field: event_type")

        # Validate title length
        if len(data.get("title", "")) > 200:
            return _bad_request("Field 'title' must be 200 characters or less")

        # Parse dates
        try:
            start_date = parse_iso_date(data.get("start_date"))
        except ValueError as e:
            return _bad_request(f"Invalid start_date: {str(e)}")

        end_date = None
        if data.get("end_date"):
            try:
                end_date = parse_iso_date(data.get("end_date"))
            except ValueError as e:
                return _bad_request(f"Invalid end_date: {str(e)}")

        # Validate date range
        if end_date and end_date <= start_date:
            return _bad_request("end_date must be after start_date")

        # Validate event_type
        valid_types = ["shift", "meeting", "deadline", "holiday", "maintenance", "other"]
        if data.get("event_type") not in valid_types:
            return _bad_request(
                f"Invalid event_type. Must be one of: {', '.join(valid_types)}"
            )

        # Validate status (if provided)
        if data.get("status"):
            valid_statuses = ["scheduled", "in_progress", "completed", "cancelled"]
            if data.get("status") not in valid_statuses:
                return _bad_request(
                    f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
                )

        # Create event
        event = CalendarEvent(
            title=data.get("title"),
            description=data.get("description"),
            start_date=start_date,
            end_date=end_date,
            all_day=data.get("all_day", False),
            event_type=data.get("event_type"),
            category=data.get("category"),
            venue_id=data.get("venue_id"),
            user_id=data.get("user_id"),
            created_by=data.get("created_by"),
            is_recurring=data.get("is_recurring", False),
            recurrence_rule=data.get("recurrence_rule"),
            status=data.get("status", "scheduled"),
        )

        # Save to database (MongoEngine validates)
        event.save()

        logger.info(f"Calendar API: Created event {event.id} - {event.title}")

        return _success(event.to_dict(), 201)

    except ValidationError as e:
        logger.warning(f"Calendar API: Validation error - {str(e)}")
        return _bad_request(f"Validation error: {str(e)}")
    except Exception as e:
        logger.exception("Calendar API: Failed to create event")
        return _server_error("Failed to create event", exc=e)


@bp.get("/events/<event_id>")
def get_event(event_id: str):
    """
    GET /api/v1/calendar/events/<event_id>

    Retrieve details for a specific event.

    Path Parameters:
        event_id: MongoDB ObjectId (24 hex characters)

    Returns:
        200 OK: {"success": true, "data": {...}}
        400 Bad Request: Invalid event ID format
        404 Not Found: Event not found
        500 Internal Server Error: Server error
    """
    try:
        # Validate ObjectId format
        if not event_id or len(event_id) != 24:
            return _bad_request("Invalid event ID format")

        # Query database
        event = CalendarEvent.objects(id=event_id).first()

        if not event:
            logger.debug(f"Calendar API: Event not found - {event_id}")
            return _not_found("Event not found")

        logger.debug(f"Calendar API: Retrieved event {event_id}")

        return _success(event.to_dict())

    except ValidationError:
        return _bad_request("Invalid event ID format")
    except DoesNotExist:
        return _not_found("Event not found")
    except Exception as e:
        logger.exception(f"Calendar API: Failed to get event {event_id}")
        return _server_error("Failed to retrieve event", exc=e)


@bp.put("/events/<event_id>")
def update_event(event_id: str):
    """
    PUT /api/v1/calendar/events/<event_id>

    Update an existing event (partial updates supported).

    Path Parameters:
        event_id: MongoDB ObjectId

    Request Body:
        {
            "title": "Updated Title",
            "status": "in_progress"
        }
        (Only fields to update need to be provided)

    Returns:
        200 OK: {"success": true, "data": {...}}
        400 Bad Request: Invalid input or event ID
        404 Not Found: Event not found
        500 Internal Server Error: Server error
    """
    try:
        # Validate ObjectId format
        if not event_id or len(event_id) != 24:
            return _bad_request("Invalid event ID format")

        # Query database
        event = CalendarEvent.objects(id=event_id).first()

        if not event:
            logger.debug(f"Calendar API: Event not found for update - {event_id}")
            return _not_found("Event not found")

        # Get update data
        data = request.get_json(silent=True) or {}

        if not data:
            return _bad_request("No update data provided")

        # Update fields (only if provided)
        if "title" in data:
            if len(data["title"]) > 200:
                return _bad_request("Field 'title' must be 200 characters or less")
            event.title = data["title"]

        if "description" in data:
            event.description = data["description"]

        if "start_date" in data:
            try:
                event.start_date = parse_iso_date(data["start_date"])
            except ValueError as e:
                return _bad_request(f"Invalid start_date: {str(e)}")

        if "end_date" in data:
            try:
                event.end_date = parse_iso_date(data["end_date"])
            except ValueError as e:
                return _bad_request(f"Invalid end_date: {str(e)}")

        # Validate date range
        if event.end_date and event.end_date <= event.start_date:
            return _bad_request("end_date must be after start_date")

        if "all_day" in data:
            event.all_day = data["all_day"]

        if "event_type" in data:
            valid_types = ["shift", "meeting", "deadline", "holiday", "maintenance", "other"]
            if data["event_type"] not in valid_types:
                return _bad_request(
                    f"Invalid event_type. Must be one of: {', '.join(valid_types)}"
                )
            event.event_type = data["event_type"]

        if "category" in data:
            event.category = data["category"]

        if "venue_id" in data:
            event.venue_id = data["venue_id"]

        if "user_id" in data:
            event.user_id = data["user_id"]

        if "is_recurring" in data:
            event.is_recurring = data["is_recurring"]

        if "recurrence_rule" in data:
            event.recurrence_rule = data["recurrence_rule"]

        if "status" in data:
            valid_statuses = ["scheduled", "in_progress", "completed", "cancelled"]
            if data["status"] not in valid_statuses:
                return _bad_request(
                    f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
                )
            event.status = data["status"]

        # Update timestamp
        event.updated_at = datetime.utcnow()

        # Save changes
        event.save()

        logger.info(f"Calendar API: Updated event {event_id}")

        return _success(event.to_dict())

    except ValidationError as e:
        logger.warning(f"Calendar API: Validation error - {str(e)}")
        return _bad_request(f"Validation error: {str(e)}")
    except DoesNotExist:
        return _not_found("Event not found")
    except Exception as e:
        logger.exception(f"Calendar API: Failed to update event {event_id}")
        return _server_error("Failed to update event", exc=e)


@bp.delete("/events/<event_id>")
def delete_event(event_id: str):
    """
    DELETE /api/v1/calendar/events/<event_id>

    Delete an event.

    Path Parameters:
        event_id: MongoDB ObjectId

    Returns:
        200 OK: {"success": true, "data": {...}}
        400 Bad Request: Invalid event ID format
        404 Not Found: Event not found
        500 Internal Server Error: Server error
    """
    try:
        # Validate ObjectId format
        if not event_id or len(event_id) != 24:
            return _bad_request("Invalid event ID format")

        # Query database
        event = CalendarEvent.objects(id=event_id).first()

        if not event:
            logger.debug(f"Calendar API: Event not found for deletion - {event_id}")
            return _not_found("Event not found")

        # Delete event
        event.delete()

        logger.info(f"Calendar API: Deleted event {event_id}")

        return _success({
            "message": "Event deleted successfully",
            "deleted_id": event_id
        })

    except ValidationError:
        return _bad_request("Invalid event ID format")
    except DoesNotExist:
        return _not_found("Event not found")
    except Exception as e:
        logger.exception(f"Calendar API: Failed to delete event {event_id}")
        return _server_error("Failed to delete event", exc=e)


# ------------------------------------------------------------------ #
# Registry interface
# ------------------------------------------------------------------ #

def get_blueprint():
    """Expose blueprint for BlueprintRegistry auto-discovery"""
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