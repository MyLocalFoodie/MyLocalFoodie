# Events Models

## Overview
Calendar event models for Le Repertoire scheduling and event management functionality.

## Models

### Event
Main event model for calendar functionality.

**Collection:** `events`

**Fields:**
- `title` (StringField, required, max 200) - Event title
- `description` (StringField, max 1000) - Event description
- `event_date` (DateTimeField, required) - Event date and time
- `event_time` (StringField, max 20) - Optional time string (e.g., "14:00")
- `category` (StringField, required) - Event category (see EventCategory enum)
- `created_by` (StringField) - User ID who created the event
- `venue_id` (StringField) - Optional venue association
- `created_at` (DateTimeField) - Creation timestamp
- `updated_at` (DateTimeField) - Last update timestamp

**Event Categories:**
- `meeting` - Team meetings, one-on-ones
- `milestone` - Project milestones, achievements
- `deadline` - Important deadlines
- `training` - Training sessions, workshops
- `event` - General events
- `reminder` - Reminders and notifications
- `general` - Default category

**Indexes:**
- `event_date` - For date-based queries
- `-created_at` - For recent events (descending)
- Compound: `[event_date, category]`

**Methods:**
- `to_dict()` - Serialize to dictionary for API responses
- `find_upcoming(limit, category)` - Class method to find upcoming events
- `find_by_date_range(from_date, to_date, category)` - Class method for date range queries

## Usage

### Creating Events
```python
from app.models.events import Event, EventCategory
from datetime import datetime, timedelta

# Create a meeting event
event = Event(
    title="Team Standup",
    description="Daily team sync",
    event_date=datetime.utcnow() + timedelta(days=1),
    event_time="09:00",
    category=EventCategory.MEETING.value,
    created_by="USR-DK123456"
)
event.save()
```

### Querying Events
```python
# Find upcoming events
upcoming = Event.find_upcoming(limit=10)

# Filter by category
meetings = Event.find_upcoming(limit=5, category="meeting")

# Date range query
from_date = datetime(2025, 11, 1)
to_date = datetime(2025, 11, 30)
november_events = Event.find_by_date_range(from_date, to_date)
```

### API Serialization
```python
event = Event.objects.first()
event_dict = event.to_dict()
# Returns:
# {
#     "id": "...",
#     "title": "Team Standup",
#     "description": "Daily team sync",
#     "event_date": "2025-11-18T09:00:00",
#     "event_time": "09:00",
#     "category": "meeting",
#     "created_by": "USR-DK123456",
#     "venue_id": None,
#     "created_at": "2025-11-17T15:00:00",
#     "updated_at": "2025-11-17T15:00:00"
# }
```

## Registry Integration
The Event model auto-registers with the ModelRegistry during app startup:

```python
from app.models.events import register_models

# Called in app factory
register_models(app)
```

## API Endpoints
See `app/api/calendar/` for event API endpoints:
- `GET /api/calendar/events` - List upcoming events
- `POST /api/calendar/events` - Create new event (future)
- `PUT /api/calendar/events/<id>` - Update event (future)
- `DELETE /api/calendar/events/<id>` - Delete event (future)

## Validation
Event data is validated in the `clean()` method:
- Title: 1-200 characters, alphanumeric with allowed punctuation
- Category: Must be one of EventCategory enum values
- Description: Whitespace normalized

## Notes
- All datetime fields use UTC timestamps
- Frontend should handle timezone conversion for display
- Event time is stored as string for flexibility
- Compound index on `[event_date, category]` optimizes common queries
- `strict=False` allows extra MongoDB fields for future extensions
