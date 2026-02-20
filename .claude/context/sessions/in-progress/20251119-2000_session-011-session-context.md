# Session 011 Context - Calendar System Completion

**Date:** 2025-11-19
**Session:** 011
**Previous Session:** 010 (Calendar Core Implementation)
**Status:** Ready to Begin
**Priority:** P0 - Critical Path to Production
**Estimated Duration:** 6-10 hours (may require 2 sessions)

---

## Executive Summary

**Objective:** Complete the Calendar System to 90% production readiness by implementing comprehensive tests and securing API endpoints.

**Session 010 Achievements:**
- ✅ Calendar models (100%)
- ✅ RBAC access policy (100%)
- ✅ Calendar services (100%)
- ✅ Documentation (100%)

**Session 011 Goal:**
- Implement comprehensive test suite (90% coverage for access logic)
- Secure and update API blueprint endpoints
- Achieve 90% production readiness for Calendar System
- Bring overall project to 88% production readiness

---

## Session 011 Priorities

### P0 - Critical (Must Complete)

#### 1. RBAC Permission Tests (2-3 hours) ⭐ HIGHEST PRIORITY

**Location:** `tests/calendar/test_calendar_permissions.py`

**Objective:** Verify exact RBAC permission matrices for all 4 calendar types with 90% coverage.

**Test Cases Required:**

**Company Calendar Tests:**
- ✅ ADM-EXE-* users can read/write same company
- ✅ ADM-SRM-* users can read/write same company
- ✅ Other roles can read-only same company
- ✅ Different company users get no access
- ✅ Cross-company create/update/delete blocked

**Venue Calendar Tests:**
- ✅ ADM-EXE-*, ADM-SRM-* can read/write same venue
- ✅ FOH-EXE-*, FOH-SRM-* can read/write same venue
- ✅ BOH-EXE-*, BOH-SRM-* can read/write same venue
- ✅ GSH-EXE-*, GSH-SRM-* can read/write same venue
- ✅ Other roles same venue can read-only
- ✅ Different venue users get no access
- ✅ Different company users get no access

**Work Area Calendar Tests:**
- ✅ All executive and manager roles can read/write same work area
- ✅ Other roles same venue can read-only
- ✅ Different company users get no access

**User Calendar Tests:**
- ✅ Owner can read/write their calendar
- ✅ Executives with accepted invitation can read/write
- ✅ Non-executives with accepted invitation can read-only
- ✅ Users without invitation get no access
- ✅ Different company users get no access
- ✅ Invitation acceptance grants correct permissions

**Cross-Company Isolation Tests:**
- ✅ Query by company_id never returns other company events
- ✅ Invitation to different company blocked
- ✅ Event creation with different company_id blocked
- ✅ Update of other company event blocked
- ✅ Delete of other company event blocked

**Edge Cases:**
- ✅ Role prefix matching (ADM-EXE-001 matches ADM-EXE-*)
- ✅ Invalid role IDs handled correctly
- ✅ Missing company_id validation
- ✅ Null/empty field handling

**Test Structure:**
```python
# Fixture setup with multiple companies, venues, users
@pytest.fixture
def test_companies():
    """Create test companies, venues, work areas, users"""
    pass

@pytest.fixture
def test_events():
    """Create test events across all calendar types"""
    pass

# Permission tests
class TestCompanyCalendarPermissions:
    def test_admin_executive_can_write_company_calendar(self):
        pass

    def test_regular_user_can_read_only_company_calendar(self):
        pass

    def test_different_company_user_has_no_access(self):
        pass

class TestVenueCalendarPermissions:
    # Similar structure

class TestWorkAreaCalendarPermissions:
    # Similar structure

class TestUserCalendarPermissions:
    # Similar structure

class TestCrossCompanyIsolation:
    def test_query_never_returns_other_company_events(self):
        pass

    def test_invitation_to_different_company_blocked(self):
        pass
```

**Success Criteria:**
- All 40+ permission scenarios tested
- 100% pass rate
- Zero cross-company data leakage verified
- Code coverage: 95%+ for calendar_access.py

---

#### 2. Calendar Model Tests (1-2 hours)

**Location:** `tests/calendar/test_calendar_models.py`

**Objective:** Test model validation, methods, and data integrity.

**Test Cases Required:**

**ScopedDocument Tests:**
- ✅ All required fields enforced
- ✅ update_audit_fields() updates correctly
- ✅ Timestamps default to UTC
- ✅ Audit trail preserved on updates

**Calendar Tests:**
- ✅ Valid calendar types accepted (company/venue/work_area/user)
- ✅ Invalid calendar types rejected
- ✅ to_dict() serialization correct
- ✅ All indexes created correctly

**CalendarEvent Tests:**
- ✅ Required fields enforced (title, start, end, calendar_type)
- ✅ End must be after start
- ✅ soft_delete() sets correct fields
- ✅ add_guest() / remove_guest() work correctly
- ✅ to_dict() serialization correct
- ✅ Deleted events filtered from queries
- ✅ All indexes created correctly

**Invitation Tests:**
- ✅ State machine transitions validated
- ✅ Valid transitions: NEW→SENT, SENT→ACCEPTED, etc.
- ✅ Invalid transitions blocked
- ✅ transition_to() updates timestamps correctly
- ✅ Organizer and guest are different users
- ✅ to_dict() serialization correct

**Edge Cases:**
- ✅ Long strings (title 200 chars, description 2000 chars)
- ✅ Unicode characters in text fields
- ✅ Timezone handling (UTC enforcement)
- ✅ Missing optional fields
- ✅ Null handling

**Success Criteria:**
- All model validations tested
- State machine fully verified
- Code coverage: 85%+ for calendar_models.py

---

#### 3. Calendar Service Tests (1-2 hours)

**Location:** `tests/calendar/test_calendar_services.py`

**Objective:** Test service methods with authorization enforcement.

**Test Cases Required:**

**CalendarService Tests:**

**get_user_authorized_events:**
- ✅ Returns user's personal events
- ✅ Returns company events (same company)
- ✅ Returns venue events (same venue)
- ✅ Returns work area events (same work area)
- ✅ Returns events where user is guest
- ✅ Returns events with accepted invitations
- ✅ Time window filtering works correctly
- ✅ Limit parameter respected
- ✅ Deleted events excluded
- ✅ Cross-company events excluded

**create_event:**
- ✅ Creates event with authorization check
- ✅ Sets all identity fields from user context
- ✅ Sets audit fields correctly
- ✅ Raises PermissionError if no write access
- ✅ Validates calendar type
- ✅ Validates date range (end > start)
- ✅ Validates required fields

**update_event:**
- ✅ Updates event with authorization check
- ✅ Updates audit fields
- ✅ Raises PermissionError if no write access
- ✅ Raises DoesNotExist if event not found
- ✅ Validates updated fields

**delete_event:**
- ✅ Soft deletes event with authorization check
- ✅ Sets deleted flags and audit fields
- ✅ Raises PermissionError if no write access
- ✅ Raises DoesNotExist if event not found

**InvitationService Tests:**

**send_invitation:**
- ✅ Creates invitation and transitions to SENT
- ✅ Adds guest to event
- ✅ Blocks cross-company invitations
- ✅ Validates event exists
- ✅ Sets all fields correctly

**respond_to_invitation:**
- ✅ Transitions to ACCEPTED when accept=True
- ✅ Transitions to DECLINED when accept=False
- ✅ Sets response message
- ✅ Updates responded_at timestamp
- ✅ Raises PermissionError if not the guest

**cancel_invitation:**
- ✅ Transitions to CANCELLED
- ✅ Removes guest from event
- ✅ Raises PermissionError if not organizer

**Success Criteria:**
- All service methods tested
- Authorization enforcement verified
- Code coverage: 90%+ for calendar_services.py

---

#### 4. Invitation Workflow Tests (1 hour)

**Location:** `tests/calendar/test_calendar_invitations.py`

**Objective:** Test complete invitation workflows end-to-end.

**Test Cases Required:**

**Complete Workflows:**
- ✅ Create event → send invitation → guest accepts → verify permissions
- ✅ Create event → send invitation → guest declines → verify no permissions
- ✅ Create event → send invitation → organizer cancels → verify guest removed
- ✅ Multiple invitations to same event
- ✅ Executive acceptance grants write access to user calendar
- ✅ Non-executive acceptance grants read-only access

**State Machine Tests:**
- ✅ All valid state transitions
- ✅ All invalid state transitions blocked
- ✅ Timestamps updated correctly for each transition
- ✅ Audit trail preserved

**Error Cases:**
- ✅ Invitation to non-existent event
- ✅ Invitation to different company user
- ✅ Duplicate invitations
- ✅ Response by wrong user
- ✅ Cancel by wrong user

**Success Criteria:**
- All workflows tested end-to-end
- State machine fully verified
- Code coverage: 95%+ for invitation logic

---

#### 5. Secure Blueprint Endpoints (2-3 hours)

**Location:** `app/api/v1/features/calendar/bp.py`

**Objective:** Update existing blueprint with security and new endpoints.

**Required Changes:**

**Add Security Decorators:**
```python
from app.utils.decorators import require_auth
from app.utils.validation.mongodb_sanitization import (
    sanitize_request_json,
    sanitize_form_data,
)

# Update all existing endpoints
@bp.route("/events", methods=["GET"])
@require_auth
def list_events():
    # Use CalendarService instead of direct model access
    pass

@bp.route("/events", methods=["POST"])
@require_auth
@sanitize_request_json()
def create_event():
    # Use CalendarService.create_event()
    pass

@bp.route("/events/<event_id>", methods=["GET"])
@require_auth
def get_event(event_id):
    # Add authorization check
    pass

@bp.route("/events/<event_id>", methods=["PUT"])
@require_auth
@sanitize_request_json()
def update_event(event_id):
    # Use CalendarService.update_event()
    pass

@bp.route("/events/<event_id>", methods=["DELETE"])
@require_auth
def delete_event(event_id):
    # Use CalendarService.delete_event()
    pass
```

**Add New Endpoints:**
```python
# Invitation endpoints
@bp.route("/events/<event_id>/invite", methods=["POST"])
@require_auth
@sanitize_request_json()
def invite_to_event(event_id):
    # Use InvitationService.send_invitation()
    pass

@bp.route("/invitations/<invitation_id>/accept", methods=["POST"])
@require_auth
def accept_invitation(invitation_id):
    # Use InvitationService.respond_to_invitation(accept=True)
    pass

@bp.route("/invitations/<invitation_id>/decline", methods=["POST"])
@require_auth
def decline_invitation(invitation_id):
    # Use InvitationService.respond_to_invitation(accept=False)
    pass

@bp.route("/invitations/<invitation_id>", methods=["DELETE"])
@require_auth
def cancel_invitation(invitation_id):
    # Use InvitationService.cancel_invitation()
    pass

# Calendar list endpoint
@bp.route("/calendars", methods=["GET"])
@require_auth
def list_calendars():
    # Return list of calendars user can access
    # Check permissions for each calendar type
    pass
```

**Integration Requirements:**
- Import UserContext, CalendarService, InvitationService
- Create UserContext.from_current_user(current_user)
- Replace all direct model access with service calls
- Add proper error handling (try/except blocks)
- Return consistent JSON response format
- Add CSRF protection for forms (if any)

**Success Criteria:**
- All endpoints require authentication
- All endpoints use service layer (not direct model access)
- Input sanitization on all JSON/form endpoints
- Proper error responses (400, 403, 404, 500)
- Consistent response format

---

#### 6. API Endpoint Tests (1-2 hours)

**Location:** `tests/calendar/test_calendar_routes.py`

**Objective:** Test API endpoints with authentication and authorization.

**Test Cases Required:**

**Authentication Tests:**
- ✅ All endpoints require authentication
- ✅ Unauthenticated requests return 401
- ✅ Invalid tokens return 401

**Event Endpoints:**
- ✅ GET /events returns authorized events only
- ✅ POST /events creates event with authorization
- ✅ GET /events/<id> returns event if authorized
- ✅ PUT /events/<id> updates event if authorized
- ✅ DELETE /events/<id> soft deletes if authorized
- ✅ Cross-company access blocked (403)

**Invitation Endpoints:**
- ✅ POST /events/<id>/invite sends invitation
- ✅ POST /invitations/<id>/accept accepts invitation
- ✅ POST /invitations/<id>/decline declines invitation
- ✅ DELETE /invitations/<id> cancels invitation
- ✅ Only guest can accept/decline
- ✅ Only organizer can cancel

**Calendar List Endpoint:**
- ✅ GET /calendars returns accessible calendars
- ✅ Permissions indicated correctly (can_write)

**Input Validation:**
- ✅ Invalid JSON returns 400
- ✅ Missing required fields returns 400
- ✅ Invalid date formats returns 400
- ✅ Invalid calendar types returns 400

**Success Criteria:**
- All endpoints tested
- Authentication enforced
- Authorization verified
- Input validation tested
- Code coverage: 85%+ for bp.py

---

### P1 - High Priority (If Time Permits)

#### 7. Database Indexing Script (30 minutes)

**Location:** `app/scripts/create_calendar_indexes.py`

**Objective:** Automated script to create all calendar indexes.

**Implementation:**
```python
#!/usr/bin/env python3
"""
Create calendar database indexes.

Run: python app/scripts/create_calendar_indexes.py
"""

from app.models.calendar import Calendar, CalendarEvent, Invitation
import logging

logger = logging.getLogger(__name__)

def create_indexes():
    """Create all calendar indexes."""
    # MongoEngine creates indexes from model meta
    # Force index creation
    Calendar.ensure_indexes()
    CalendarEvent.ensure_indexes()
    Invitation.ensure_indexes()

    logger.info("Created all calendar indexes")

if __name__ == "__main__":
    create_indexes()
```

---

#### 8. Fixtures and CLI (1-2 hours)

**Location:** `fixtures/calendar_seed.json` and Flask CLI

**Objective:** Demo data for testing and development.

**Fixture Data:**
- 2 companies
- 3 venues per company
- 2 work areas per venue
- 10 users across different roles
- 20 events across all calendar types
- 10 invitations with various states

**CLI Command:**
```python
# In app/api/v1/features/calendar/bp.py or separate commands.py

@bp.cli.command("load_demo")
def load_demo_data():
    """Load demo calendar data."""
    # Load fixtures/calendar_seed.json
    # Create companies, venues, work areas, users, events, invitations
    click.echo("Loaded calendar demo data")
```

---

### P2 - Lower Priority (Session 012)

#### 9. Templates (4-6 hours)

**Deferred to Session 012**

**Location:** `templates/components/calendar/`

**Files:**
- `_calendar.html`: Calendar grid with Tailwind + ARIA
- `_event_modal.html`: Event dialog

---

#### 10. JavaScript (2-3 hours)

**Deferred to Session 012**

**Location:** `static/calendar/calendar.js`

**Features:**
- Fetch events for calendar grid
- Create/update/delete events
- Send/accept/decline invitations
- Progressive enhancement

---

#### 11. Context Provider (1 hour)

**Deferred to Session 012**

**Location:** `app/context/calendar_context.py`

**Purpose:** Load calendar data for templates

---

## Known Issues & Improvements

### Issues from Session 010

#### 1. Import Path Consistency

**Current:**
```python
from app.models.calendar import Calendar
from app.api.v1.features.calendar.services import CalendarService
```

**Verify:** Import paths work correctly from all contexts (tests, blueprints, etc.)

#### 2. UserContext.from_current_user Compatibility

**Issue:** Need to verify Flask's `current_user` object has all required fields.

**Test:** Ensure `current_user` has:
- payroll_id
- linking_id
- company_id, company_name
- venue_id, venue_name
- work_area_id, work_area_name
- role_id, role_name
- first_name, last_name (optional)

**Action:** Add defensive checks in `from_current_user()` method.

#### 3. Error Messages

**Improvement:** Standardize error messages for consistency.

**Current:**
```python
raise PermissionError(f"User {user.payroll_id} cannot write to {calendar_type} calendar")
```

**Consider:** More user-friendly messages for API responses.

#### 4. Logging Levels

**Review:** Ensure appropriate logging levels (DEBUG, INFO, WARNING, ERROR).

**Current:** Most operations logged at INFO level.

**Consider:** Move some to DEBUG for production.

---

## Test Infrastructure Setup

### Prerequisites

**Install pytest and dependencies:**
```bash
pip install pytest pytest-cov pytest-flask mongoengine-pytest
```

**Create test configuration:**
```python
# tests/conftest.py

import pytest
from app import create_app
from mongoengine import connect, disconnect

@pytest.fixture(scope="session")
def app():
    """Create test Flask app."""
    app = create_app("testing")
    return app

@pytest.fixture(scope="function")
def db():
    """Create test database connection."""
    connect("test_calendar", host="mongomock://localhost")
    yield
    disconnect()

@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()
```

**Test directory structure:**
```
tests/
├── conftest.py
├── calendar/
│   ├── __init__.py
│   ├── test_calendar_models.py
│   ├── test_calendar_permissions.py
│   ├── test_calendar_services.py
│   ├── test_calendar_invitations.py
│   └── test_calendar_routes.py
└── fixtures/
    └── calendar_fixtures.py
```

---

## Testing Best Practices

### 1. Use Fixtures for Setup

```python
@pytest.fixture
def test_user():
    """Create test user with specific role."""
    return UserContext(
        payroll_id="EMP-001",
        linking_id="LINK-001",
        company_id="COMP-001",
        company_name="Test Company",
        venue_id="VEN-001",
        venue_name="Test Venue",
        work_area_id="WORK-001",
        work_area_name="Kitchen",
        role_id="ADM-EXE-001",
        role_name="Admin Executive",
    )
```

### 2. Test Isolation

Each test should be independent:
- Use fixtures to create test data
- Clean up after each test
- Don't rely on test execution order

### 3. Descriptive Test Names

```python
def test_admin_executive_can_create_company_calendar_event():
    """Test that admin executives can create events on company calendar."""
    pass

def test_regular_user_cannot_create_company_calendar_event():
    """Test that regular users cannot create events on company calendar."""
    pass
```

### 4. Test Categories

Use markers for test categories:
```python
@pytest.mark.permissions
def test_venue_calendar_permissions():
    pass

@pytest.mark.integration
def test_complete_invitation_workflow():
    pass
```

---

## Success Metrics

### Code Coverage Targets

**Overall Calendar System:** 70%
- calendar_models.py: 85%
- calendar_access.py: 95%
- calendar_services.py: 90%
- bp.py: 85%

### Test Counts

**Minimum Tests Required:**
- Permission tests: 40+
- Model tests: 25+
- Service tests: 30+
- Invitation tests: 15+
- Route tests: 20+

**Total:** 130+ tests

### Production Readiness

**After Session 011:**
- Calendar System: 90% production ready
- Overall Project: 88% production ready

**Remaining for 100%:**
- Frontend (templates + JS)
- Integration testing with UI
- Performance testing
- Load testing

---

## Session 011 Workflow

### Recommended Order

**Phase 1: Test Infrastructure (30 minutes)**
1. Set up test directory structure
2. Create conftest.py with fixtures
3. Install test dependencies
4. Verify pytest runs

**Phase 2: Permission Tests (2-3 hours)**
1. Create test_calendar_permissions.py
2. Write fixtures for companies, users, events
3. Implement company calendar permission tests
4. Implement venue calendar permission tests
5. Implement work area calendar permission tests
6. Implement user calendar permission tests
7. Implement cross-company isolation tests
8. Run tests, verify 100% pass rate

**Phase 3: Model Tests (1-2 hours)**
1. Create test_calendar_models.py
2. Test ScopedDocument
3. Test Calendar model
4. Test CalendarEvent model
5. Test Invitation state machine
6. Run tests, verify coverage

**Phase 4: Service Tests (1-2 hours)**
1. Create test_calendar_services.py
2. Test CalendarService methods
3. Test InvitationService methods
4. Test authorization enforcement
5. Run tests, verify coverage

**Phase 5: Invitation Workflow Tests (1 hour)**
1. Create test_calendar_invitations.py
2. Test complete workflows
3. Test edge cases
4. Run tests, verify coverage

**Phase 6: Secure Endpoints (2-3 hours)**
1. Update bp.py with security decorators
2. Integrate CalendarService and InvitationService
3. Add new invitation endpoints
4. Add calendars list endpoint
5. Update error handling

**Phase 7: Route Tests (1-2 hours)**
1. Create test_calendar_routes.py
2. Test authentication requirements
3. Test event endpoints
4. Test invitation endpoints
5. Test calendars endpoint
6. Run tests, verify coverage

**Phase 8: Review & Documentation (30 minutes)**
1. Run full test suite
2. Check code coverage reports
3. Update documentation if needed
4. Update session context

---

## Testing Commands

```bash
# Run all calendar tests
pytest tests/calendar/ -v

# Run with coverage
pytest tests/calendar/ --cov=app.models.calendar --cov=app.api.v1.features.calendar --cov-report=html

# Run specific test file
pytest tests/calendar/test_calendar_permissions.py -v

# Run specific test
pytest tests/calendar/test_calendar_permissions.py::TestCompanyCalendarPermissions::test_admin_executive_can_write -v

# Run with markers
pytest -m permissions -v
pytest -m integration -v
```

---

## Deliverables Checklist

### Code

- [ ] test_calendar_permissions.py (40+ tests)
- [ ] test_calendar_models.py (25+ tests)
- [ ] test_calendar_services.py (30+ tests)
- [ ] test_calendar_invitations.py (15+ tests)
- [ ] test_calendar_routes.py (20+ tests)
- [ ] Updated bp.py with security
- [ ] New invitation endpoints in bp.py
- [ ] New calendars endpoint in bp.py
- [ ] conftest.py with fixtures

### Documentation

- [ ] Test coverage report
- [ ] Updated README if needed
- [ ] Session 011 summary

### Git

- [ ] All tests committed
- [ ] Updated bp.py committed
- [ ] Documentation committed
- [ ] Pushed to remote

---

## Estimated Timeline

**Total Time:** 8-12 hours

**Phase 1:** Test Infrastructure - 0.5 hours
**Phase 2:** Permission Tests - 2.5 hours
**Phase 3:** Model Tests - 1.5 hours
**Phase 4:** Service Tests - 1.5 hours
**Phase 5:** Invitation Tests - 1 hour
**Phase 6:** Secure Endpoints - 2.5 hours
**Phase 7:** Route Tests - 1.5 hours
**Phase 8:** Review & Documentation - 0.5 hours

**Buffer:** 1-2 hours for debugging and fixes

---

## Risk Mitigation

### Potential Issues

**1. Test Database Setup**
- Risk: MongoDB connection issues in tests
- Mitigation: Use mongomock for unit tests
- Fallback: Use separate test database

**2. Authentication in Tests**
- Risk: Mocking current_user for route tests
- Mitigation: Create test auth fixtures
- Fallback: Use flask_login test utilities

**3. Coverage Targets**
- Risk: May not reach 90% coverage in one session
- Mitigation: Focus on critical paths first
- Fallback: Document untested edge cases for later

**4. Time Constraints**
- Risk: May not complete all P0 tasks
- Mitigation: Prioritize permission and service tests
- Fallback: Defer route tests to next session if needed

---

## Post-Session 011 State

**Expected Production Readiness:**
- Calendar System: 90% (up from 60%)
- Overall Project: 88% (up from 85%)

**Expected Test Coverage:**
- calendar_access.py: 95%+
- calendar_services.py: 90%+
- calendar_models.py: 85%+
- bp.py: 85%+
- Overall calendar: 70%+

**Remaining for Production:**
- Frontend (templates + JS) - Session 012
- Integration testing - Session 012
- Performance optimization - Session 013
- Recipe search repair - Session 012

---

## Dependencies

**No new Python dependencies required.**

**Test dependencies (add to requirements.txt if not present):**
```
pytest>=8.3.4
pytest-cov>=4.1.0
pytest-flask>=1.3.0
mongomock>=4.1.2
```

---

## Notes for Developer

### Key Principles

1. **Security First:** All tests must verify authorization enforcement
2. **No Shortcuts:** Test every permission matrix scenario
3. **Zero Cross-Company Leakage:** Critical security requirement
4. **Service Layer Only:** Never bypass services in endpoints
5. **Comprehensive Coverage:** Better to have thorough tests than many shallow tests

### Common Pitfalls to Avoid

1. **Don't skip permission edge cases:** Role prefix matching, null values, etc.
2. **Don't mock authorization logic:** Test the real CalendarAccessPolicy
3. **Don't use same company for all tests:** Must test cross-company isolation
4. **Don't forget soft delete:** Deleted events should not appear in queries
5. **Don't bypass UserContext:** Always use from_current_user() pattern

### Quality Standards

- All tests must pass before commit
- Code coverage must meet targets
- No debug print statements in final code
- Proper error handling in all endpoints
- Consistent response format across all endpoints

---

## References

**Session 010 Deliverables:**
- app/models/calendar/calendar_models.py
- app/api/v1/features/calendar/services/calendar_access.py
- app/api/v1/features/calendar/services/calendar_services.py
- app/api/v1/features/calendar/CALENDAR_ARCHITECTURE.md
- app/models/calendar/README.md
- app/api/v1/features/calendar/services/README.md
- app/api/v1/features/calendar/README.md

**Related Documentation:**
- CLAUDE.md - Session management guidelines
- Project context (version 9.0)
- Session 010 summary

---

## Document Metadata

**Version:** 1.0
**Created:** 2025-11-19
**Session:** 011 (Preparation)
**Status:** Ready to Begin
**Priority:** P0 - Critical Path
**Estimated Duration:** 8-12 hours
**Target Outcome:** 90% Calendar Production Readiness
