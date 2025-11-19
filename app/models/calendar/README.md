# Calendar Models

**Location:** `app/models/calendar/`
**Version:** 1.0.0
**Status:** Production Ready
**Session:** 010

---

## Overview

This package contains the MongoEngine models for the MyLocalFoodie Calendar System. All models inherit from `ScopedDocument` to ensure proper identity scoping, comprehensive audit trails, and zero cross-company data leakage.

---

## Models

### ScopedDocument (Abstract Base)

**File:** `calendar_models.py`
**Type:** Abstract Document (not stored directly)

Base class that all calendar entities inherit from. Enforces required identity and audit fields on every record.

**Required Identity Fields:**
```python
linking_id: str          # Primary organizational link
payroll_id: str          # User's payroll identifier
company_id: str          # Company identifier
company_name: str        # Company display name
venue_id: str            # Venue identifier
venue_name: str          # Venue display name
work_area_id: str        # Work area identifier
work_area_name: str      # Work area display name
role_id: str             # User's role (e.g., "ADM-EXE-001")
role_name: str           # Role display name
```

**Audit Fields:**
```python
created_at: datetime     # Creation timestamp (UTC)
updated_at: datetime     # Last update timestamp (UTC)
created_by_payroll_id: str   # Creator's payroll ID
updated_by_payroll_id: str   # Last updater's payroll ID
```

**Methods:**
- `update_audit_fields(user_payroll_id)`: Updates `updated_at` and `updated_by_payroll_id`

**Usage:**
```python
from app.models.calendar import ScopedDocument

# Never instantiate directly - inherit from it
class MyCalendarModel(ScopedDocument):
    meta = {"collection": "my_collection"}
    # Additional fields...
```

---

### Calendar

**File:** `calendar_models.py`
**Collection:** `calendars`
**Type:** Sub-calendar entities

Represents the four types of calendars in the system.

**Calendar Types:**
- `company`: Company-wide calendar (scoped to `company_id`)
- `venue`: Venue-specific calendar (scoped to `company_id` + `venue_id`)
- `work_area`: Work area calendar (scoped to `company_id` + `work_area_id`)
- `user`: Personal calendar (scoped to `payroll_id`)

**Fields:**
```python
calendar_type: str       # Type (company/venue/work_area/user)
display_name: str        # Display name (e.g., "Peter G" for user)
description: str         # Optional description
is_active: bool          # Active status (default: True)
```

**Indexes:**
- `calendar_type`
- `company_id`
- `{company_id, calendar_type}` (compound)
- `{company_id, venue_id}` (compound)
- `{company_id, work_area_id}` (compound)
- `payroll_id`

**Methods:**
- `to_dict()`: Serialize to dictionary for API responses

**Usage:**
```python
from app.models.calendar import Calendar

# Create a user calendar
user_calendar = Calendar(
    calendar_type="user",
    display_name="Peter G",
    # ... ScopedDocument fields
)
user_calendar.save()

# Query calendars
company_calendars = Calendar.objects(
    calendar_type="company",
    company_id="COMP-001"
)
```

---

### CalendarEvent

**File:** `calendar_models.py`
**Collection:** `calendar_events`
**Type:** Main event model with multi-level permissions

Represents calendar events, meetings, shifts, and appointments with comprehensive authorization support.

**Key Fields:**

**Identity:**
```python
calendar_type: str       # Type (company/venue/work_area/user)
owner_payroll_id: str    # Owner (for user calendars)
organizer_payroll_id: str # Organizer/creator
```

**Event Details:**
```python
title: str               # Event title (required, max 200 chars)
description: str         # Description (max 2000 chars)
start: datetime          # Start time (UTC, required)
end: datetime            # End time (UTC, required)
all_day: bool            # All-day event flag
location: str            # Location (max 500 chars)
notes: str               # Additional notes (max 2000 chars)
```

**Guests & Invitations:**
```python
guests: List[str]        # Guest payroll IDs
invite_required: bool    # Whether invitations are required
```

**Visibility & Status:**
```python
is_public: bool          # Public visibility
is_private: bool         # Private event
status: str              # scheduled | in_progress | completed | cancelled
```

**Soft Delete:**
```python
deleted: bool            # Soft delete flag
deleted_at: datetime     # Deletion timestamp
deleted_by_payroll_id: str # Who deleted it
```

**Indexes (12 total):**
- `calendar_type`
- `owner_payroll_id`
- `organizer_payroll_id`
- `company_id`
- `{company_id, calendar_type}` (compound)
- `{company_id, start}` (compound - critical for queries)
- `{start, end}` (compound - time window queries)
- `{company_id, venue_id, start}` (compound)
- `{company_id, work_area_id, start}` (compound)
- `{owner_payroll_id, start}` (compound)
- `guests` (array index)
- `deleted`

**Methods:**
- `soft_delete(user_payroll_id)`: Soft delete the event
- `add_guest(guest_payroll_id)`: Add a guest to event
- `remove_guest(guest_payroll_id)`: Remove a guest from event
- `to_dict()`: Serialize to dictionary for API responses

**Usage:**
```python
from datetime import datetime, timedelta, timezone
from app.models.calendar import CalendarEvent

# Create a meeting
start = datetime(2025, 11, 20, 14, 0, 0, tzinfo=timezone.utc)
end = start + timedelta(hours=1)

meeting = CalendarEvent(
    calendar_type="venue",
    organizer_payroll_id="EMP-123",
    title="Team Meeting",
    description="Weekly sync",
    start=start,
    end=end,
    location="Conference Room A",
    guests=["EMP-456", "EMP-789"],
    # ... ScopedDocument fields
)
meeting.save()

# Query upcoming events
from mongoengine import Q

now = datetime.now(timezone.utc)
upcoming = CalendarEvent.objects(
    company_id="COMP-001",
    deleted=False
).filter(
    Q(end__gte=now)
).order_by("start").limit(10)

# Soft delete event
meeting.soft_delete(user_payroll_id="EMP-123")
meeting.save()
```

---

### Invitation

**File:** `calendar_models.py`
**Collection:** `invitations`
**Type:** Meeting invitation with state machine

Manages meeting invitations with a validated state machine workflow.

**State Machine:**
```
NEW → SENT → ACCEPTED/DECLINED
Any state → CANCELLED (by organizer)
```

**States:**
- `NEW`: Created but not sent
- `SENT`: Sent to guest
- `ACCEPTED`: Guest accepted
- `DECLINED`: Guest declined
- `CANCELLED`: Cancelled by organizer

**Fields:**
```python
organizer_payroll_id: str    # Who sends the invite
guest_payroll_id: str        # Who receives it
event_id: str                # Event reference (soft)
status: str                  # Invitation status
message: str                 # Organizer's message
response_message: str        # Guest's response
sent_at: datetime            # When sent
responded_at: datetime       # When responded
cancelled_at: datetime       # When cancelled
```

**Indexes (7 total):**
- `organizer_payroll_id`
- `guest_payroll_id`
- `event_id`
- `status`
- `{company_id, status}` (compound)
- `{guest_payroll_id, status}` (compound)
- `{organizer_payroll_id, status}` (compound)

**Methods:**
- `transition_to(new_status, user_payroll_id)`: Transition to new status with validation
- `to_dict()`: Serialize to dictionary for API responses

**Usage:**
```python
from app.models.calendar import (
    Invitation,
    INVITATION_STATUS_SENT,
    INVITATION_STATUS_ACCEPTED,
)

# Create invitation
invitation = Invitation(
    organizer_payroll_id="EMP-123",
    guest_payroll_id="EMP-456",
    event_id=str(event.id),
    message="Please join our meeting",
    # ... ScopedDocument fields
)

# Transition to SENT
invitation.transition_to(INVITATION_STATUS_SENT, "EMP-123")
invitation.save()

# Guest accepts
invitation.response_message = "Happy to attend!"
invitation.transition_to(INVITATION_STATUS_ACCEPTED, "EMP-456")
invitation.save()

# Query pending invitations
from app.models.calendar import INVITATION_STATUS_SENT

pending = Invitation.objects(
    guest_payroll_id="EMP-456",
    status=INVITATION_STATUS_SENT
)
```

---

## Import Examples

### Import All Models

```python
from app.models.calendar import (
    ScopedDocument,
    Calendar,
    CalendarEvent,
    Invitation,
)
```

### Import Invitation Status Constants

```python
from app.models.calendar import (
    INVITATION_STATUSES,
    INVITATION_STATUS_NEW,
    INVITATION_STATUS_SENT,
    INVITATION_STATUS_ACCEPTED,
    INVITATION_STATUS_DECLINED,
    INVITATION_STATUS_CANCELLED,
)
```

---

## Database Collections

The models create the following MongoDB collections:

- `calendars`: Sub-calendar entities
- `calendar_events`: Calendar events
- `invitations`: Meeting invitations

**All collections are in the same database as configured in `MONGODB_DBNAME`.**

---

## Security Considerations

### Cross-Company Isolation

**CRITICAL:** All queries MUST filter by `company_id` to prevent cross-company data leakage.

```python
# ✅ CORRECT - Filters by company
events = CalendarEvent.objects(
    company_id=user.company_id,
    deleted=False
)

# ❌ WRONG - No company filter (security vulnerability)
events = CalendarEvent.objects(deleted=False)
```

### Authorization

**Models provide data access only.** Authorization is enforced at the service layer using:
- `app/api/v1/features/calendar/services/calendar_access_services.py` (RBAC policy)
- `app/api/v1/features/calendar/services/calendar_services.py` (CRUD operations)

**Never query models directly from API endpoints.** Use `CalendarService` methods which enforce authorization.

**Services Registry Access:**
```python
from flask import current_app
from app.registries.services import get_services_registry

reg = get_services_registry(current_app)
CalendarService = reg.get_class("calendar.CalendarService")
```

### Audit Trails

All models inherit from `ScopedDocument` and automatically track:
- Who created the record (`created_by_payroll_id`)
- When it was created (`created_at`)
- Who last updated it (`updated_by_payroll_id`)
- When it was last updated (`updated_at`)

### Soft Delete

CalendarEvent uses soft delete to preserve audit history:
- Set `deleted=True` instead of calling `.delete()`
- Use `soft_delete(user_payroll_id)` method
- Track deletion with `deleted_at` and `deleted_by_payroll_id`

---

## Performance Considerations

### Indexes

All models have carefully designed indexes for common query patterns:

**Time Window Queries (most common):**
```python
# Uses index: {company_id, start}
events = CalendarEvent.objects(
    company_id="COMP-001",
    start__gte=start_date,
    start__lte=end_date
)
```

**Venue Events:**
```python
# Uses index: {company_id, venue_id, start}
events = CalendarEvent.objects(
    company_id="COMP-001",
    venue_id="VEN-001",
    start__gte=datetime.now(timezone.utc)
)
```

**User's Personal Events:**
```python
# Uses index: {owner_payroll_id, start}
events = CalendarEvent.objects(
    owner_payroll_id="EMP-123",
    start__gte=datetime.now(timezone.utc)
)
```

### Query Optimization

**Always:**
- Filter by `company_id` first (security + performance)
- Use time window filters when possible
- Limit result sets with `.limit()`
- Use `.only()` to fetch specific fields if full document not needed

**Example:**
```python
# Optimized query
events = CalendarEvent.objects(
    company_id="COMP-001",
    deleted=False,
    start__gte=start_date,
    start__lt=end_date
).only(
    "title", "start", "end", "calendar_type"
).order_by("start").limit(50)
```

---

## Testing

Test files for these models:
- `tests/test_calendar_models.py`: Model validation and methods
- `tests/test_calendar_permissions.py`: RBAC permission matrices (uses models)

---

## Related Documentation

- **Architecture:** `app/api/v1/features/calendar/CALENDAR_ARCHITECTURE.md`
- **Services:** `app/api/v1/features/calendar/services/README.md`
- **API Endpoints:** `app/api/v1/features/calendar/README.md`

---

## Version History

**1.0.0** (2025-11-19, Session 010)
- Initial implementation
- ScopedDocument base class
- Calendar, CalendarEvent, Invitation models
- Complete indexing strategy
- Soft delete support
- State machine for invitations

---

## Support

For questions or issues:
1. Review the architecture documentation
2. Check the service layer README
3. Examine test files for usage examples
4. Consult the main project documentation
