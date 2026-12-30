# ============================================================================
#                           tests/conftest.py
#               Pytest Configuration and Fixtures for MyLocalFoodie
# ============================================================================
"""
Pytest fixtures for calendar system testing.

Provides:
- Test database setup with mongomock
- Test companies, venues, users with various roles
- Test events across all calendar types
- User context fixtures for authorization testing
"""

import os
from uuid import uuid4

# Configure before importing application modules. Never inherit a live database.
_test_db = "food_test_" + uuid4().hex
os.environ.update(
    FLASK_ENV="testing",
    FLASK_SKIP_DOTENV="1",
    MONGODB_URI=f"mongodb://127.0.0.1:27017/{_test_db}",
    MONGODB_DBNAME=_test_db,
    MONGO_DBNAME=_test_db,
)

import pytest
import mongomock
from datetime import datetime, timedelta, timezone
from tests.support.database import connect_mock
from mongoengine import disconnect

# Import models
from app.models.calendar.calendar_models import (
    Calendar,
    CalendarEvent,
    Invitation,
)

# Import services
from app.services.calendar.calendar_services import UserContext


# ============================================================================
# Database Setup
# ============================================================================


@pytest.fixture(scope="function")
def db():
    """Create test database connection using mongomock."""
    # Disconnect any existing connections
    disconnect()

    # Connect to mongomock (in-memory MongoDB)
    connect_mock("test_calendar")

    yield

    # Cleanup
    disconnect()


# ============================================================================
# Company & Venue Fixtures
# ============================================================================


@pytest.fixture
def company_a():
    """Company A test data."""
    return {
        "company_id": "COMP-A-001",
        "company_name": "Company A Inc",
        "venue_id": "VEN-A-001",
        "venue_name": "Venue A1",
        "work_area_id": "WORK-A-001",
        "work_area_name": "Kitchen A1",
    }


@pytest.fixture
def company_b():
    """Company B test data."""
    return {
        "company_id": "COMP-B-001",
        "company_name": "Company B Corp",
        "venue_id": "VEN-B-001",
        "venue_name": "Venue B1",
        "work_area_id": "WORK-B-001",
        "work_area_name": "Kitchen B1",
    }


# ============================================================================
# User Context Fixtures (Various Roles)
# ============================================================================


@pytest.fixture
def admin_executive_a(company_a):
    """Admin Executive from Company A."""
    return UserContext(
        payroll_id="EMP-A-ADM-EXE-001",
        linking_id="LINK-A-001",
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id="ADM-EXE-001",
        role_name="Admin Executive",
        first_name="Admin",
        last_name="Executive",
    )


@pytest.fixture
def admin_supervisor_a(company_a):
    """Admin Supervisor from Company A."""
    return UserContext(
        payroll_id="EMP-A-ADM-SRM-001",
        linking_id="LINK-A-002",
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id="ADM-SRM-001",
        role_name="Admin Supervisor",
        first_name="Admin",
        last_name="Supervisor",
    )


@pytest.fixture
def foh_executive_a(company_a):
    """FOH Executive from Company A."""
    return UserContext(
        payroll_id="EMP-A-FOH-EXE-001",
        linking_id="LINK-A-003",
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id="FOH-EXE-001",
        role_name="FOH Executive",
        first_name="FOH",
        last_name="Executive",
    )


@pytest.fixture
def foh_supervisor_a(company_a):
    """FOH Supervisor from Company A."""
    return UserContext(
        payroll_id="EMP-A-FOH-SRM-001",
        linking_id="LINK-A-004",
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id="FOH-SRM-001",
        role_name="FOH Supervisor",
        first_name="FOH",
        last_name="Supervisor",
    )


@pytest.fixture
def boh_executive_a(company_a):
    """BOH Executive from Company A."""
    return UserContext(
        payroll_id="EMP-A-BOH-EXE-001",
        linking_id="LINK-A-005",
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id="BOH-EXE-001",
        role_name="BOH Executive",
        first_name="BOH",
        last_name="Executive",
    )


@pytest.fixture
def regular_user_a(company_a):
    """Regular user from Company A (no special permissions)."""
    return UserContext(
        payroll_id="EMP-A-REG-001",
        linking_id="LINK-A-006",
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id="REG-USR-001",
        role_name="Regular User",
        first_name="Regular",
        last_name="User",
    )


@pytest.fixture
def user_company_b(company_b):
    """User from Company B (for cross-company testing)."""
    return UserContext(
        payroll_id="EMP-B-ADM-EXE-001",
        linking_id="LINK-B-001",
        company_id=company_b["company_id"],
        company_name=company_b["company_name"],
        venue_id=company_b["venue_id"],
        venue_name=company_b["venue_name"],
        work_area_id=company_b["work_area_id"],
        work_area_name=company_b["work_area_name"],
        role_id="ADM-EXE-002",
        role_name="Admin Executive",
        first_name="Admin",
        last_name="Executive B",
    )


# ============================================================================
# Calendar Fixtures
# ============================================================================


@pytest.fixture
def company_calendar_a(db, admin_executive_a, company_a):
    """Company-level calendar for Company A."""
    calendar = Calendar(
        calendar_type="company",
        display_name=f"{company_a['company_name']} Calendar",
        description="Company-wide events and announcements",
        is_active=True,
        linking_id=admin_executive_a.linking_id,
        payroll_id=admin_executive_a.payroll_id,
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id=admin_executive_a.role_id,
        role_name=admin_executive_a.role_name,
        created_by_payroll_id=admin_executive_a.payroll_id,
        updated_by_payroll_id=admin_executive_a.payroll_id,
    )
    calendar.save()
    return calendar


@pytest.fixture
def venue_calendar_a(db, admin_executive_a, company_a):
    """Venue-level calendar for Company A."""
    calendar = Calendar(
        calendar_type="venue",
        display_name=f"{company_a['venue_name']} Calendar",
        description="Venue-specific events",
        is_active=True,
        linking_id=admin_executive_a.linking_id,
        payroll_id=admin_executive_a.payroll_id,
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id=admin_executive_a.role_id,
        role_name=admin_executive_a.role_name,
        created_by_payroll_id=admin_executive_a.payroll_id,
        updated_by_payroll_id=admin_executive_a.payroll_id,
    )
    calendar.save()
    return calendar


@pytest.fixture
def work_area_calendar_a(db, admin_executive_a, company_a):
    """Work area calendar for Company A."""
    calendar = Calendar(
        calendar_type="work_area",
        display_name=f"{company_a['work_area_name']} Calendar",
        description="Work area specific events",
        is_active=True,
        linking_id=admin_executive_a.linking_id,
        payroll_id=admin_executive_a.payroll_id,
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id=admin_executive_a.role_id,
        role_name=admin_executive_a.role_name,
        created_by_payroll_id=admin_executive_a.payroll_id,
        updated_by_payroll_id=admin_executive_a.payroll_id,
    )
    calendar.save()
    return calendar


@pytest.fixture
def user_calendar_a(db, regular_user_a, company_a):
    """User-level calendar for regular user in Company A."""
    calendar = Calendar(
        calendar_type="user",
        display_name=f"{regular_user_a.first_name}'s Calendar",
        description="Personal calendar",
        is_active=True,
        linking_id=regular_user_a.linking_id,
        payroll_id=regular_user_a.payroll_id,
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id=regular_user_a.role_id,
        role_name=regular_user_a.role_name,
        created_by_payroll_id=regular_user_a.payroll_id,
        updated_by_payroll_id=regular_user_a.payroll_id,
    )
    calendar.save()
    return calendar


# ============================================================================
# Event Fixtures
# ============================================================================


@pytest.fixture
def company_event_a(db, admin_executive_a, company_a):
    """Company-level event for Company A."""
    now = datetime.now(timezone.utc)
    event = CalendarEvent(
        calendar_type="company",
        owner_payroll_id=admin_executive_a.payroll_id,
        organizer_payroll_id=admin_executive_a.payroll_id,
        title="Company-Wide Meeting",
        description="All-hands meeting for Company A",
        start=now + timedelta(days=1),
        end=now + timedelta(days=1, hours=2),
        all_day=False,
        location="Main Office",
        notes="Mandatory attendance",
        guests=[],
        invite_required=False,
        is_public=True,
        is_private=False,
        status="confirmed",
        deleted=False,
        linking_id=admin_executive_a.linking_id,
        payroll_id=admin_executive_a.payroll_id,
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id=admin_executive_a.role_id,
        role_name=admin_executive_a.role_name,
        created_by_payroll_id=admin_executive_a.payroll_id,
        updated_by_payroll_id=admin_executive_a.payroll_id,
    )
    event.save()
    return event


@pytest.fixture
def venue_event_a(db, foh_executive_a, company_a):
    """Venue-level event for Company A."""
    now = datetime.now(timezone.utc)
    event = CalendarEvent(
        calendar_type="venue",
        owner_payroll_id=foh_executive_a.payroll_id,
        organizer_payroll_id=foh_executive_a.payroll_id,
        title="Venue Staff Meeting",
        description="Monthly venue review",
        start=now + timedelta(days=2),
        end=now + timedelta(days=2, hours=1),
        all_day=False,
        location="Venue A1",
        notes="",
        guests=[],
        invite_required=False,
        is_public=True,
        is_private=False,
        status="confirmed",
        deleted=False,
        linking_id=foh_executive_a.linking_id,
        payroll_id=foh_executive_a.payroll_id,
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id=foh_executive_a.role_id,
        role_name=foh_executive_a.role_name,
        created_by_payroll_id=foh_executive_a.payroll_id,
        updated_by_payroll_id=foh_executive_a.payroll_id,
    )
    event.save()
    return event


@pytest.fixture
def user_event_a(db, regular_user_a, company_a):
    """User-level event for regular user in Company A."""
    now = datetime.now(timezone.utc)
    event = CalendarEvent(
        calendar_type="user",
        owner_payroll_id=regular_user_a.payroll_id,
        organizer_payroll_id=regular_user_a.payroll_id,
        title="Personal Appointment",
        description="Doctor's appointment",
        start=now + timedelta(days=3),
        end=now + timedelta(days=3, hours=1),
        all_day=False,
        location="Medical Center",
        notes="",
        guests=[],
        invite_required=False,
        is_public=False,
        is_private=True,
        status="confirmed",
        deleted=False,
        linking_id=regular_user_a.linking_id,
        payroll_id=regular_user_a.payroll_id,
        company_id=company_a["company_id"],
        company_name=company_a["company_name"],
        venue_id=company_a["venue_id"],
        venue_name=company_a["venue_name"],
        work_area_id=company_a["work_area_id"],
        work_area_name=company_a["work_area_name"],
        role_id=regular_user_a.role_id,
        role_name=regular_user_a.role_name,
        created_by_payroll_id=regular_user_a.payroll_id,
        updated_by_payroll_id=regular_user_a.payroll_id,
    )
    event.save()
    return event


# ============================================================================
# Time Helper Fixtures
# ============================================================================


@pytest.fixture
def tomorrow():
    """Tomorrow's date in UTC."""
    return datetime.now(timezone.utc) + timedelta(days=1)


@pytest.fixture
def next_week():
    """Next week's date in UTC."""
    return datetime.now(timezone.utc) + timedelta(days=7)


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_database():
    """Drop only the random local database created for this pytest session."""
    yield
    from pymongo import MongoClient

    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=2000) as client:
        client.drop_database(_test_db)


@pytest.fixture
def mongo_database():
    """Function-scoped real MongoDB for operations mongomock cannot emulate."""
    from pymongo import MongoClient

    name = "food_integration_" + uuid4().hex
    with MongoClient("mongodb://127.0.0.1:27017", serverSelectionTimeoutMS=2000) as client:
        try:
            yield client[name]
        finally:
            client.drop_database(name)
