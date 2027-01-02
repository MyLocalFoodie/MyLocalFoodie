"""Compatibility exports for the shared calendar access policy."""
from app.api.v1.features.calendar.services.calendar_access_services import (
    CalendarAccessPolicy, PermissionResult, can_user_write_to_calendar,
    can_user_read_calendar, SERVICE_NAMESPACE,
    SERVICE_EXPORTS, SERVICE_PRIORITY, __all__,
)
