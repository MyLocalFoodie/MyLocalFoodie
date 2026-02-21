# ============================================================================
#       app/api/v1/features/calendar/services/__init__.py
#                   Calendar Services Package
# ============================================================================
"""
Calendar services package.

Exports:
- calendar_access_services: RBAC authorization policy
- calendar_services: Business logic and CRUD operations

Auto-Discovery Compliance:
- Both service modules follow *_services.py naming convention
- SERVICE_NAMESPACE = "calendar" for consistent registry keys
- SERVICE_EXPORTS for explicit registry auto-discovery
"""

from app.api.v1.features.calendar.services.calendar_access_services import (
    CalendarAccessPolicy,
    PermissionResult,
    can_user_write_to_calendar,
    can_user_read_calendar,
)

from app.api.v1.features.calendar.services.calendar_services import (
    UserContext,
    CalendarService,
    CalendarEventService,
    InvitationService,
    CalendarServiceError,
    UnauthorizedError,
    NotFoundError,
    InvalidStateError,
)

__all__ = [
    "CalendarAccessPolicy",
    "PermissionResult",
    "can_user_write_to_calendar",
    "can_user_read_calendar",
    "UserContext",
    "CalendarService",
    "CalendarEventService",
    "InvitationService",
    "CalendarServiceError",
    "UnauthorizedError",
    "NotFoundError",
    "InvalidStateError",
]
