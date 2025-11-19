# Calendar Services

**Location:** `app/api/v1/features/calendar/services/`
**Version:** 1.0.0
**Status:** Production Ready
**Session:** 010

---

## Overview

This package contains the business logic and authorization services for the MyLocalFoodie Calendar System. All services enforce server-side authorization using RBAC (Role-Based Access Control) with exact permission matrices.

**Core Principle:** Never rely on client-side filtering. All authorization is enforced at this service layer.

---

## Modules

### calendar_access_services.py

**Purpose:** Centralized RBAC authorization policy for calendar operations.

**Naming Convention:** Follows `*_services.py` pattern for auto-discovery by services registry.

**Exports:**
- `CalendarAccessPolicy`: Main authorization class with permission check methods
- `PermissionResult`: Named tuple for access decisions (allowed, can_write, reason)
- `can_user_write_to_calendar()`: Convenience function for write permission checks
- `can_user_read_calendar()`: Convenience function for read permission checks
- `role_has_prefix()`: Helper to check role prefixes

**Lines of Code:** 480

**Key Features:**
- Exact permission matrices for all 4 calendar types
- Zero cross-company data leakage
- Explicit read/write permission separation
- Role prefix-based authorization

---

### calendar_services.py

**Purpose:** Business logic and CRUD operations with authorization enforcement.

**Exports:**
- `UserContext`: User identity wrapper for authorization checks
- `CalendarService`: Event CRUD operations with authorization
- `InvitationService`: Invitation workflow operations

**Lines of Code:** 490

**Key Features:**
- All operations enforce authorization before execution
- Time-windowed event queries
- Invitation state machine workflows
- Comprehensive error handling
- Structured logging

---

## RBAC Permission Matrices

### Company Calendar

**Scope:** `company_id`
**Display:** `company_name`

| Role Prefix | Permission | Conditions |
|-------------|------------|------------|
| `ADM-EXE-*` | Read/Write | Same `company_id` |
| `ADM-SRM-*` | Read/Write | Same `company_id` |
| All others | Read-Only | Same `company_id` |
| Different company | No Access | — |

### Venue Calendar

**Scope:** `company_id` + `venue_id`
**Display:** `venue_name`

| Role Prefix | Permission | Conditions |
|-------------|------------|------------|
| `ADM-EXE-*`, `ADM-SRM-*` | Read/Write | Same `venue_id` |
| `FOH-EXE-*`, `FOH-SRM-*` | Read/Write | Same `venue_id` |
| `BOH-EXE-*`, `BOH-SRM-*` | Read/Write | Same `venue_id` |
| `GSH-EXE-*`, `GSH-SRM-*` | Read/Write | Same `venue_id` |
| All others | Read-Only | Same `venue_id` |
| Different company | No Access | — |

### Work Area Calendar

**Scope:** `company_id` + `work_area_id`
**Display:** `work_area_name`

| Role Prefix | Permission | Conditions |
|-------------|------------|------------|
| `ADM-EXE-*`, `ADM-SRM-*`, `ADM-MGT-*` | Read/Write | Same `work_area_id` |
| `FOH-EXE-*`, `FOH-SRM-*` | Read/Write | Same `work_area_id` |
| `BOH-EXE-*`, `BOH-SRM-*`, `BOH-MGT-*` | Read/Write | Same `work_area_id` |
| `GSH-EXE-*`, `GSH-SRM-*`, `GSH-MGT-*` | Read/Write | Same `work_area_id` |
| All others (same venue) | Read-Only | Same `venue_id` |
| Different company | No Access | — |

### User Calendar

**Scope:** `payroll_id`
**Display:** `first_name + last_initial` (e.g., "Peter G")

| User | Permission | Conditions |
|------|------------|------------|
| Owner (`payroll_id` match) | Read/Write | — |
| Executives with accepted invitation | Read/Write | `ADM-EXE-*`, `FOH-EXE-*`, `BOH-EXE-*`, `GSH-EXE-*` |
| Invited users (same company, invitation accepted) | Read-Only | Same `company_id` |
| Different company | No Access | — |

---

## API Reference

### UserContext

**Purpose:** Wrapper for user identity used in authorization checks.

**Constructor:**
```python
UserContext(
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
)
```

**Class Method:**
```python
@classmethod
def from_current_user(cls, current_user) -> UserContext
```

**Usage:**
```python
from flask import current_user
from app.api.v1.features.calendar.services import UserContext

# Convert Flask's current_user to UserContext
user_ctx = UserContext.from_current_user(current_user)
```

---

### CalendarService

**Purpose:** Event CRUD operations with authorization enforcement.

#### `get_user_authorized_events(user, start=None, end=None, limit=100)`

Get all events authorized for user across all calendars.

**Parameters:**
- `user` (UserContext): User context
- `start` (datetime, optional): Start date filter (UTC)
- `end` (datetime, optional): End date filter (UTC)
- `limit` (int, optional): Max results (default: 100)

**Returns:** `List[CalendarEvent]`

**Queries:**
- User's personal calendar (owner)
- Company calendar (same company)
- Venue calendar (same venue)
- Work area calendar (same work area)
- Events where user is a guest
- Events with accepted invitations

**Example:**
```python
from datetime import datetime, timedelta, timezone
from app.api.v1.features.calendar.services import CalendarService

# Get next 30 days of events
start = datetime.now(timezone.utc)
end = start + timedelta(days=30)

events = CalendarService.get_user_authorized_events(
    user=user_ctx,
    start=start,
    end=end,
)

print(f"Found {len(events)} events")
for event in events:
    print(f"- {event.title} at {event.start}")
```

#### `create_event(user, calendar_type, title, start, end, **kwargs)`

Create a calendar event with authorization check.

**Parameters:**
- `user` (UserContext): User context
- `calendar_type` (str): Type (company/venue/work_area/user)
- `title` (str): Event title
- `start` (datetime): Start time (UTC)
- `end` (datetime): End time (UTC)
- `description` (str, optional): Event description
- `location` (str, optional): Event location
- `guests` (List[str], optional): Guest payroll IDs
- Additional keyword arguments for other CalendarEvent fields

**Returns:** `CalendarEvent`

**Raises:**
- `PermissionError`: If user cannot write to calendar
- `ValueError`: If validation fails (invalid type, dates, etc.)

**Example:**
```python
from datetime import datetime, timedelta, timezone
from app.api.v1.features.calendar.services import CalendarService

# Create a team meeting
start = datetime(2025, 11, 20, 14, 0, 0, tzinfo=timezone.utc)
end = start + timedelta(hours=1)

meeting = CalendarService.create_event(
    user=user_ctx,
    calendar_type="venue",
    title="Team Meeting",
    start=start,
    end=end,
    description="Weekly ops sync",
    location="Conference Room A",
    guests=["EMP-001", "EMP-002"],
)

print(f"Created event: {meeting.id}")
```

#### `update_event(user, event_id, **update_fields)`

Update an event with authorization check.

**Parameters:**
- `user` (UserContext): User context
- `event_id` (str): Event ID to update
- `**update_fields`: Fields to update

**Returns:** `CalendarEvent`

**Raises:**
- `DoesNotExist`: If event not found
- `PermissionError`: If user cannot write to event

**Example:**
```python
# Update event title and status
updated_event = CalendarService.update_event(
    user=user_ctx,
    event_id=str(event.id),
    title="Updated Meeting Title",
    status="in_progress",
    notes="Agenda finalized",
)
```

#### `delete_event(user, event_id)`

Soft delete an event with authorization check.

**Parameters:**
- `user` (UserContext): User context
- `event_id` (str): Event ID to delete

**Returns:** None

**Raises:**
- `DoesNotExist`: If event not found
- `PermissionError`: If user cannot delete event

**Example:**
```python
# Soft delete event
CalendarService.delete_event(
    user=user_ctx,
    event_id=str(event.id),
)

# Event is marked as deleted, not physically removed
```

---

### InvitationService

**Purpose:** Invitation workflow operations with state machine validation.

#### `send_invitation(user, event_id, guest_payroll_id, message="")`

Send an invitation to an event.

**Parameters:**
- `user` (UserContext): Organizer context
- `event_id` (str): Event ID
- `guest_payroll_id` (str): Guest's payroll ID
- `message` (str, optional): Invitation message

**Returns:** `Invitation`

**Raises:**
- `DoesNotExist`: If event not found
- `PermissionError`: If not authorized
- `ValueError`: If guest in different company

**Rules:**
- Guest must be in same company as organizer
- Invitation transitions to SENT state
- Guest is added to event's guest list

**Example:**
```python
from app.api.v1.features.calendar.services import InvitationService

# Send invitation
invitation = InvitationService.send_invitation(
    user=user_ctx,
    event_id=str(meeting.id),
    guest_payroll_id="EMP-003",
    message="Please join our weekly team meeting",
)

print(f"Invitation sent: {invitation.id}")
```

#### `respond_to_invitation(user, invitation_id, accept, response_message="")`

Respond to an invitation (accept or decline).

**Parameters:**
- `user` (UserContext): Guest context
- `invitation_id` (str): Invitation ID
- `accept` (bool): True to accept, False to decline
- `response_message` (str, optional): Response message

**Returns:** `Invitation`

**Raises:**
- `DoesNotExist`: If invitation not found
- `PermissionError`: If user is not the guest

**Rules:**
- Only the invited guest can respond
- Transitions to ACCEPTED or DECLINED state
- Response timestamp is recorded

**Example:**
```python
# Accept invitation
invitation = InvitationService.respond_to_invitation(
    user=guest_ctx,
    invitation_id=str(invitation.id),
    accept=True,
    response_message="Happy to attend!",
)

# Decline invitation
invitation = InvitationService.respond_to_invitation(
    user=guest_ctx,
    invitation_id=str(invitation.id),
    accept=False,
    response_message="Sorry, I have a conflict",
)
```

#### `cancel_invitation(user, invitation_id)`

Cancel an invitation (organizer only).

**Parameters:**
- `user` (UserContext): Organizer context
- `invitation_id` (str): Invitation ID

**Returns:** `Invitation`

**Raises:**
- `DoesNotExist`: If invitation not found
- `PermissionError`: If user is not the organizer

**Rules:**
- Only the organizer can cancel
- Transitions to CANCELLED state
- Guest is removed from event

**Example:**
```python
# Cancel invitation
invitation = InvitationService.cancel_invitation(
    user=user_ctx,
    invitation_id=str(invitation.id),
)
```

---

## Complete Workflow Example

```python
from datetime import datetime, timedelta, timezone
from flask import current_user
from app.api.v1.features.calendar.services import (
    UserContext,
    CalendarService,
    InvitationService,
)

# 1. Create user context from Flask's current_user
user_ctx = UserContext.from_current_user(current_user)

# 2. Create a team meeting on venue calendar
start = datetime.now(timezone.utc) + timedelta(days=7)
end = start + timedelta(hours=1)

meeting = CalendarService.create_event(
    user=user_ctx,
    calendar_type="venue",
    title="Product Launch Planning",
    start=start,
    end=end,
    description="Discuss Q1 product launch strategy",
    location="Main Conference Room",
)

# 3. Send invitations to team members
guests = ["EMP-101", "EMP-102", "EMP-103"]

for guest_id in guests:
    invitation = InvitationService.send_invitation(
        user=user_ctx,
        event_id=str(meeting.id),
        guest_payroll_id=guest_id,
        message="Your input is valuable for our launch planning",
    )
    print(f"Sent invitation to {guest_id}: {invitation.id}")

# 4. Guest accepts (simulate another user)
guest_ctx = UserContext(
    payroll_id="EMP-101",
    linking_id=user_ctx.linking_id,
    company_id=user_ctx.company_id,
    company_name=user_ctx.company_name,
    venue_id=user_ctx.venue_id,
    venue_name=user_ctx.venue_name,
    work_area_id=user_ctx.work_area_id,
    work_area_name=user_ctx.work_area_name,
    role_id="FOH-MGT-001",
    role_name="Front of House Manager",
)

InvitationService.respond_to_invitation(
    user=guest_ctx,
    invitation_id=str(invitation.id),
    accept=True,
    response_message="Looking forward to it!",
)

# 5. Query all authorized events for next 30 days
start_date = datetime.now(timezone.utc)
end_date = start_date + timedelta(days=30)

events = CalendarService.get_user_authorized_events(
    user=user_ctx,
    start=start_date,
    end=end_date,
)

print(f"Found {len(events)} upcoming events")
for event in events:
    print(f"- {event.title} ({event.calendar_type}) at {event.start}")
```

---

## Security Features

### Server-Side Authorization Only

**CRITICAL:** All authorization checks happen in this service layer. Never bypass these services and query models directly from API endpoints.

```python
# ✅ CORRECT - Uses service with authorization
from app.api.v1.features.calendar.services import CalendarService

events = CalendarService.get_user_authorized_events(user_ctx)

# ❌ WRONG - Direct model access bypasses authorization
from app.models.calendar import CalendarEvent

events = CalendarEvent.objects(company_id=user.company_id)  # Missing permission checks!
```

### Zero Cross-Company Data Leakage

All services enforce company isolation:
- Events filtered by `company_id`
- Invitations validated for same company
- Permission checks validate company match
- Cross-company operations explicitly blocked

### Comprehensive Logging

All operations are logged with structured data:
```python
logger.info(
    f"Created {calendar_type} event {event.id} by {user.payroll_id}: {title}"
)
logger.info(
    f"User {user.payroll_id} accepted invitation {invitation_id}"
)
```

### Audit Trail Integration

Services automatically update audit fields:
- `created_by_payroll_id` on create
- `updated_by_payroll_id` on update
- `deleted_by_payroll_id` on soft delete
- Timestamps in UTC

---

## Error Handling

### Common Exceptions

**PermissionError:**
```python
try:
    event = CalendarService.create_event(...)
except PermissionError as e:
    # User doesn't have write permission
    return jsonify({"error": str(e)}), 403
```

**DoesNotExist:**
```python
from mongoengine import DoesNotExist

try:
    event = CalendarService.update_event(...)
except DoesNotExist:
    # Event not found
    return jsonify({"error": "Event not found"}), 404
```

**ValueError:**
```python
try:
    event = CalendarService.create_event(...)
except ValueError as e:
    # Validation failed (invalid dates, calendar type, etc.)
    return jsonify({"error": str(e)}), 400
```

---

## Testing

Test files for these services:
- `tests/test_calendar_permissions.py`: RBAC permission matrix verification
- `tests/test_calendar_services.py`: Service method testing
- `tests/test_calendar_invitations.py`: Invitation workflow testing

---

## Performance Considerations

### Time Window Queries

Services use optimized queries with compound indexes:

```python
# Efficient query for time window
events = CalendarEvent.objects(
    company_id=user.company_id,
    deleted=False
).filter(
    Q(start__lt=end, end__gt=start)  # Overlapping time window
).order_by("start").limit(limit)
```

**Uses indexes:**
- `{company_id, start}`
- `{start, end}`

### Batch Operations

When sending multiple invitations, consider batching:

```python
# Create all invitations in a list
invitations = []
for guest_id in guest_ids:
    inv = InvitationService.send_invitation(
        user=user_ctx,
        event_id=event_id,
        guest_payroll_id=guest_id,
    )
    invitations.append(inv)

# All saves happened inside send_invitation()
# MongoDB operations were efficient
```

---

## Related Documentation

- **Models:** `app/models/calendar/README.md`
- **Architecture:** `app/api/v1/features/calendar/CALENDAR_ARCHITECTURE.md`
- **API Endpoints:** `app/api/v1/features/calendar/README.md`

---

## Version History

**1.0.0** (2025-11-19, Session 010)
- Initial implementation
- CalendarAccessPolicy with exact RBAC matrices
- CalendarService with full CRUD operations
- InvitationService with state machine workflows
- UserContext for authorization
- Comprehensive error handling and logging

---

## Support

For questions or issues:
1. Review the architecture documentation
2. Check the RBAC permission matrices above
3. Examine test files for usage examples
4. Ensure you're using `UserContext.from_current_user()` for Flask integration
