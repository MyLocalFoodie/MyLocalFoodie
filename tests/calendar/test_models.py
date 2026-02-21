# ============================================================================
#                   tests/calendar/test_models.py
#           Basic Unit Tests for Calendar Models
# ============================================================================
"""
Unit tests for calendar MongoEngine models.

Run with:
    pytest tests/calendar/test_models.py -v
"""

import pytest
import mongomock
from datetime import datetime, timezone, timedelta
from mongoengine import connect, disconnect

from app.models.calendar.calendar_models import (
    Calendar,
    CalendarEvent,
    Invitation,
    INVITATION_STATUS_NEW,
    INVITATION_STATUS_SENT,
    INVITATION_STATUS_ACCEPTED,
)


@pytest.fixture(scope='module')
def db_connection():
    """Setup test database connection."""
    disconnect()  # Disconnect any existing connections
    connect(
        'mongoenginetest',
        host='mongodb://localhost',
        alias='default',
        mongo_client_class=mongomock.MongoClient,
    )
    yield
    disconnect()


@pytest.fixture
def sample_user():
    """Sample user context."""
    return {
        'linking_id': 'link_001',
        'payroll_id': 'payroll_001',
        'company_id': 'comp_001',
        'company_name': 'Test Company',
        'venue_id': 'venue_001',
        'venue_name': 'Test Venue',
        'work_area_id': 'work_001',
        'work_area_name': 'Test Area',
        'role_id': 'ADM-EXE-001',
        'role_name': 'Administrator Executive',
    }


class TestCalendar:
    """Tests for Calendar model."""

    def test_create_calendar(self, db_connection, sample_user):
        """Test creating a calendar."""
        calendar = Calendar(
            calendar_type='user',
            display_name='Test Calendar',
            description='Test description',
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )

        calendar.save()

        assert calendar.id is not None
        assert calendar.calendar_type == 'user'
        assert calendar.display_name == 'Test Calendar'
        assert calendar.is_active is True

        calendar.delete()

    def test_calendar_to_dict(self, db_connection, sample_user):
        """Test calendar serialization."""
        calendar = Calendar(
            calendar_type='company',
            display_name='Company Calendar',
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )

        calendar.save()
        data = calendar.to_dict()

        assert isinstance(data, dict)
        assert data['calendar_type'] == 'company'
        assert data['display_name'] == 'Company Calendar'
        assert data['company_id'] == sample_user['company_id']
        assert 'id' in data
        assert 'created_at' in data

        calendar.delete()


class TestCalendarEvent:
    """Tests for CalendarEvent model."""

    def test_create_event(self, db_connection, sample_user):
        """Test creating a calendar event."""
        start = datetime.now(timezone.utc)
        end = start + timedelta(hours=1)

        event = CalendarEvent(
            calendar_type='user',
            title='Test Event',
            start=start,
            end=end,
            owner_payroll_id=sample_user['payroll_id'],
            organizer_payroll_id=sample_user['payroll_id'],
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )

        event.save()

        assert event.id is not None
        assert event.title == 'Test Event'
        assert event.start == start
        assert event.end == end
        assert event.deleted is False

        event.delete()

    def test_event_soft_delete(self, db_connection, sample_user):
        """Test soft delete functionality."""
        start = datetime.now(timezone.utc)
        end = start + timedelta(hours=1)

        event = CalendarEvent(
            calendar_type='company',
            title='Delete Test',
            start=start,
            end=end,
            organizer_payroll_id=sample_user['payroll_id'],
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )

        event.save()

        # Soft delete
        event.soft_delete(sample_user['payroll_id'])

        assert event.deleted is True
        assert event.deleted_at is not None
        assert event.deleted_by_payroll_id == sample_user['payroll_id']

        event.delete()

    def test_event_guests(self, db_connection, sample_user):
        """Test guest management."""
        start = datetime.now(timezone.utc)
        end = start + timedelta(hours=1)

        event = CalendarEvent(
            calendar_type='venue',
            title='Guest Test',
            start=start,
            end=end,
            organizer_payroll_id=sample_user['payroll_id'],
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )

        event.save()

        # Add guest
        event.add_guest('payroll_002')
        assert 'payroll_002' in event.guests

        # Remove guest
        event.remove_guest('payroll_002')
        assert 'payroll_002' not in event.guests

        event.delete()


class TestInvitation:
    """Tests for Invitation model."""

    def test_create_invitation(self, db_connection, sample_user):
        """Test creating an invitation."""
        # Create event first
        start = datetime.now(timezone.utc)
        end = start + timedelta(hours=1)

        event = CalendarEvent(
            calendar_type='user',
            title='Invitation Test Event',
            start=start,
            end=end,
            organizer_payroll_id=sample_user['payroll_id'],
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )
        event.save()

        # Create invitation
        invitation = Invitation(
            organizer_payroll_id=sample_user['payroll_id'],
            guest_payroll_id='payroll_002',
            event_id=str(event.id),
            status=INVITATION_STATUS_NEW,
            message='Please join us',
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )

        invitation.save()

        assert invitation.id is not None
        assert invitation.status == INVITATION_STATUS_NEW
        assert invitation.organizer_payroll_id == sample_user['payroll_id']
        assert invitation.guest_payroll_id == 'payroll_002'

        invitation.delete()
        event.delete()

    def test_invitation_transition(self, db_connection, sample_user):
        """Test invitation state transitions."""
        # Create event
        start = datetime.now(timezone.utc)
        end = start + timedelta(hours=1)

        event = CalendarEvent(
            calendar_type='user',
            title='Transition Test Event',
            start=start,
            end=end,
            organizer_payroll_id=sample_user['payroll_id'],
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )
        event.save()

        # Create invitation
        invitation = Invitation(
            organizer_payroll_id=sample_user['payroll_id'],
            guest_payroll_id='payroll_002',
            event_id=str(event.id),
            status=INVITATION_STATUS_NEW,
            **sample_user,
            created_by_payroll_id=sample_user['payroll_id'],
            updated_by_payroll_id=sample_user['payroll_id'],
        )
        invitation.save()

        # Transition NEW � SENT
        invitation.transition_to(INVITATION_STATUS_SENT, sample_user['payroll_id'])
        assert invitation.status == INVITATION_STATUS_SENT
        assert invitation.sent_at is not None

        # Transition SENT � ACCEPTED
        invitation.transition_to(INVITATION_STATUS_ACCEPTED, 'payroll_002')
        assert invitation.status == INVITATION_STATUS_ACCEPTED
        assert invitation.responded_at is not None

        invitation.delete()
        event.delete()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
