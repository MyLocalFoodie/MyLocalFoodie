# ============================================================================
#              tests/calendar/test_calendar_permissions.py
#                   Calendar RBAC Permission Tests
# ============================================================================
"""
Comprehensive RBAC permission tests for calendar system.

Tests all permission matrices for:
- Company calendars
- Venue calendars
- Work area calendars
- User calendars
- Cross-company isolation

Target: 95%+ coverage for calendar_access.py
"""

import pytest
from datetime import datetime, timedelta, timezone

from app.api.v1.features.calendar.services.calendar_access import (
    can_user_write_to_calendar,
    can_user_read_calendar,
    PermissionResult,
    role_has_prefix,
    COMPANY_RW_PREFIXES,
    VENUE_RW_PREFIXES,
    WORK_AREA_RW_PREFIXES,
    USER_EXECUTIVE_PREFIXES,
)


# ============================================================================
# Helper Function Tests
# ============================================================================


class TestRoleHasPrefix:
    """Test role_has_prefix helper function."""

    def test_admin_executive_prefix_match(self):
        """Test admin executive prefix matching."""
        assert role_has_prefix("ADM-EXE-001", ("ADM-EXE-",)) is True
        assert role_has_prefix("ADM-EXE-999", ("ADM-EXE-",)) is True

    def test_admin_supervisor_prefix_match(self):
        """Test admin supervisor prefix matching."""
        assert role_has_prefix("ADM-SRM-001", ("ADM-SRM-",)) is True

    def test_multiple_prefix_match(self):
        """Test matching against multiple prefixes."""
        prefixes = ("ADM-EXE-", "ADM-SRM-", "FOH-EXE-")
        assert role_has_prefix("ADM-EXE-001", prefixes) is True
        assert role_has_prefix("ADM-SRM-002", prefixes) is True
        assert role_has_prefix("FOH-EXE-003", prefixes) is True

    def test_no_prefix_match(self):
        """Test role that doesn't match any prefix."""
        assert role_has_prefix("REG-USR-001", ("ADM-EXE-",)) is False

    def test_none_role_id(self):
        """Test None role_id returns False."""
        assert role_has_prefix(None, ("ADM-EXE-",)) is False

    def test_empty_role_id(self):
        """Test empty role_id returns False."""
        assert role_has_prefix("", ("ADM-EXE-",)) is False


# ============================================================================
# Company Calendar Permission Tests
# ============================================================================


class TestCompanyCalendarPermissions:
    """Test RBAC for company-level calendars."""

    def test_admin_executive_can_write_company_calendar(
        self, company_a, admin_executive_a
    ):
        """Admin executives can read/write company calendar."""
        result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id=admin_executive_a.role_id,
            user_payroll_id=admin_executive_a.payroll_id,
            user_company_id=admin_executive_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_admin_supervisor_can_write_company_calendar(
        self, company_a, admin_supervisor_a
    ):
        """Admin supervisors can read/write company calendar."""
        result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id=admin_supervisor_a.role_id,
            user_payroll_id=admin_supervisor_a.payroll_id,
            user_company_id=admin_supervisor_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_foh_executive_can_read_only_company_calendar(
        self, company_a, foh_executive_a
    ):
        """FOH executives can only read company calendar."""
        write_result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id=foh_executive_a.role_id,
            user_payroll_id=foh_executive_a.payroll_id,
            user_company_id=foh_executive_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert write_result.allowed is False
        assert write_result.can_write is False

        read_result = can_user_read_calendar(
            calendar_type="company",
            user_role_id=foh_executive_a.role_id,
            user_payroll_id=foh_executive_a.payroll_id,
            user_company_id=foh_executive_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert read_result.allowed is True
        assert read_result.can_write is False

    def test_regular_user_can_read_only_company_calendar(
        self, company_a, regular_user_a
    ):
        """Regular users can only read company calendar."""
        write_result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert write_result.allowed is False

        read_result = can_user_read_calendar(
            calendar_type="company",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert read_result.allowed is True

    def test_different_company_user_no_access_company_calendar(
        self, company_a, user_company_b
    ):
        """Users from different company get no access."""
        write_result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert write_result.allowed is False
        assert "cross-company" in write_result.reason.lower()

        read_result = can_user_read_calendar(
            calendar_type="company",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert read_result.allowed is False


# ============================================================================
# Venue Calendar Permission Tests
# ============================================================================


class TestVenueCalendarPermissions:
    """Test RBAC for venue-level calendars."""

    def test_admin_executive_can_write_venue_calendar(
        self, company_a, admin_executive_a
    ):
        """Admin executives can read/write venue calendar."""
        result = can_user_write_to_calendar(
            calendar_type="venue",
            user_role_id=admin_executive_a.role_id,
            user_payroll_id=admin_executive_a.payroll_id,
            user_company_id=admin_executive_a.company_id,
            user_venue_id=admin_executive_a.venue_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_foh_executive_can_write_venue_calendar(self, company_a, foh_executive_a):
        """FOH executives can read/write venue calendar."""
        result = can_user_write_to_calendar(
            calendar_type="venue",
            user_role_id=foh_executive_a.role_id,
            user_payroll_id=foh_executive_a.payroll_id,
            user_company_id=foh_executive_a.company_id,
            user_venue_id=foh_executive_a.venue_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_foh_supervisor_can_write_venue_calendar(
        self, company_a, foh_supervisor_a
    ):
        """FOH supervisors can read/write venue calendar."""
        result = can_user_write_to_calendar(
            calendar_type="venue",
            user_role_id=foh_supervisor_a.role_id,
            user_payroll_id=foh_supervisor_a.payroll_id,
            user_company_id=foh_supervisor_a.company_id,
            user_venue_id=foh_supervisor_a.venue_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_boh_executive_can_write_venue_calendar(self, company_a, boh_executive_a):
        """BOH executives can read/write venue calendar."""
        result = can_user_write_to_calendar(
            calendar_type="venue",
            user_role_id=boh_executive_a.role_id,
            user_payroll_id=boh_executive_a.payroll_id,
            user_company_id=boh_executive_a.company_id,
            user_venue_id=boh_executive_a.venue_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_regular_user_can_read_only_venue_calendar(self, company_a, regular_user_a):
        """Regular users can only read venue calendar (same venue)."""
        write_result = can_user_write_to_calendar(
            calendar_type="venue",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            user_venue_id=regular_user_a.venue_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert write_result.allowed is False

        read_result = can_user_read_calendar(
            calendar_type="venue",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            user_venue_id=regular_user_a.venue_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert read_result.allowed is True

    def test_different_company_user_no_access_venue_calendar(
        self, company_a, user_company_b
    ):
        """Users from different company get no access to venue calendar."""
        result = can_user_read_calendar(
            calendar_type="venue",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            user_venue_id=user_company_b.venue_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is False


# ============================================================================
# Work Area Calendar Permission Tests
# ============================================================================


class TestWorkAreaCalendarPermissions:
    """Test RBAC for work area calendars."""

    def test_admin_executive_can_write_work_area_calendar(
        self, company_a, admin_executive_a
    ):
        """Admin executives can read/write work area calendar."""
        result = can_user_write_to_calendar(
            calendar_type="work_area",
            user_role_id=admin_executive_a.role_id,
            user_payroll_id=admin_executive_a.payroll_id,
            user_company_id=admin_executive_a.company_id,
            user_venue_id=admin_executive_a.venue_id,
            user_work_area_id=admin_executive_a.work_area_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_foh_executive_can_write_work_area_calendar(
        self, company_a, foh_executive_a
    ):
        """FOH executives can read/write work area calendar."""
        result = can_user_write_to_calendar(
            calendar_type="work_area",
            user_role_id=foh_executive_a.role_id,
            user_payroll_id=foh_executive_a.payroll_id,
            user_company_id=foh_executive_a.company_id,
            user_venue_id=foh_executive_a.venue_id,
            user_work_area_id=foh_executive_a.work_area_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_regular_user_can_read_only_work_area_calendar(
        self, company_a, regular_user_a
    ):
        """Regular users can only read work area calendar (same venue)."""
        write_result = can_user_write_to_calendar(
            calendar_type="work_area",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            user_venue_id=regular_user_a.venue_id,
            user_work_area_id=regular_user_a.work_area_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert write_result.allowed is False

        read_result = can_user_read_calendar(
            calendar_type="work_area",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            user_venue_id=regular_user_a.venue_id,
            user_work_area_id=regular_user_a.work_area_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert read_result.allowed is True

    def test_different_company_user_no_access_work_area_calendar(
        self, company_a, user_company_b
    ):
        """Users from different company get no access to work area calendar."""
        result = can_user_read_calendar(
            calendar_type="work_area",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            user_venue_id=user_company_b.venue_id,
            user_work_area_id=user_company_b.work_area_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is False


# ============================================================================
# User Calendar Permission Tests
# ============================================================================


class TestUserCalendarPermissions:
    """Test RBAC for user calendars."""

    def test_owner_can_write_own_calendar(self, company_a, regular_user_a):
        """Calendar owner can read/write their own calendar."""
        result = can_user_write_to_calendar(
            calendar_type="user",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=regular_user_a.payroll_id,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_admin_executive_can_write_user_calendar_with_acceptance(
        self, company_a, admin_executive_a, regular_user_a
    ):
        """Admin executives can write to user calendar after invitation accepted."""
        result = can_user_write_to_calendar(
            calendar_type="user",
            user_role_id=admin_executive_a.role_id,
            user_payroll_id=admin_executive_a.payroll_id,
            user_company_id=admin_executive_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=regular_user_a.payroll_id,
            invitation_accepted=True,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_foh_executive_can_write_user_calendar_with_acceptance(
        self, company_a, foh_executive_a, regular_user_a
    ):
        """FOH executives can write to user calendar after invitation accepted."""
        result = can_user_write_to_calendar(
            calendar_type="user",
            user_role_id=foh_executive_a.role_id,
            user_payroll_id=foh_executive_a.payroll_id,
            user_company_id=foh_executive_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=regular_user_a.payroll_id,
            invitation_accepted=True,
        )
        assert result.allowed is True
        assert result.can_write is True

    def test_regular_user_cannot_write_others_calendar_without_invitation(
        self, company_a, admin_executive_a, regular_user_a
    ):
        """Regular users cannot write to others' calendars without invitation."""
        result = can_user_write_to_calendar(
            calendar_type="user",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=admin_executive_a.payroll_id,
            invitation_accepted=False,
        )
        assert result.allowed is False

    def test_regular_user_can_read_user_calendar_with_accepted_invitation(
        self, company_a, admin_executive_a, regular_user_a
    ):
        """Regular users can read user calendar with accepted invitation."""
        result = can_user_read_calendar(
            calendar_type="user",
            user_role_id=regular_user_a.role_id,
            user_payroll_id=regular_user_a.payroll_id,
            user_company_id=regular_user_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=admin_executive_a.payroll_id,
            is_invited=True,
            invitation_accepted=True,
        )
        assert result.allowed is True
        assert result.can_write is False  # Read-only

    def test_different_company_user_no_access_user_calendar(
        self, company_a, user_company_b, regular_user_a
    ):
        """Users from different company get no access to user calendar."""
        result = can_user_read_calendar(
            calendar_type="user",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=regular_user_a.payroll_id,
            invitation_accepted=True,
        )
        assert result.allowed is False


# ============================================================================
# Cross-Company Isolation Tests
# ============================================================================


class TestCrossCompanyIsolation:
    """Test that cross-company access is always blocked."""

    def test_cross_company_company_calendar_blocked(
        self, company_a, user_company_b
    ):
        """Cross-company access to company calendar is blocked."""
        result = can_user_read_calendar(
            calendar_type="company",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is False
        assert "cross-company" in result.reason.lower()

    def test_cross_company_venue_calendar_blocked(
        self, company_a, user_company_b
    ):
        """Cross-company access to venue calendar is blocked."""
        result = can_user_read_calendar(
            calendar_type="venue",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            user_venue_id=user_company_b.venue_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is False

    def test_cross_company_work_area_calendar_blocked(
        self, company_a, user_company_b
    ):
        """Cross-company access to work area calendar is blocked."""
        result = can_user_read_calendar(
            calendar_type="work_area",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            user_venue_id=user_company_b.venue_id,
            user_work_area_id=user_company_b.work_area_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is False

    def test_cross_company_user_calendar_blocked(
        self, company_a, user_company_b, regular_user_a
    ):
        """Cross-company access to user calendar is blocked even with invitation."""
        result = can_user_read_calendar(
            calendar_type="user",
            user_role_id=user_company_b.role_id,
            user_payroll_id=user_company_b.payroll_id,
            user_company_id=user_company_b.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=regular_user_a.payroll_id,
            invitation_accepted=True,
        )
        assert result.allowed is False


# ============================================================================
# Edge Cases
# ============================================================================


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_none_role_id_denied(self, company_a):
        """None role_id is denied access."""
        result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id=None,
            user_payroll_id="EMP-001",
            user_company_id=company_a["company_id"],
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is False

    def test_empty_role_id_denied(self, company_a):
        """Empty role_id is denied access."""
        result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id="",
            user_payroll_id="EMP-001",
            user_company_id=company_a["company_id"],
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is False

    def test_invalid_calendar_type_denied(self, company_a, admin_executive_a):
        """Invalid calendar type is denied."""
        result = can_user_write_to_calendar(
            calendar_type="invalid_type",
            user_role_id=admin_executive_a.role_id,
            user_payroll_id=admin_executive_a.payroll_id,
            user_company_id=admin_executive_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert result.allowed is False
        assert "unknown" in result.reason.lower()

    def test_missing_company_id_denied(self, admin_executive_a):
        """Missing company_id is denied."""
        result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id=admin_executive_a.role_id,
            user_payroll_id=admin_executive_a.payroll_id,
            user_company_id=None,
            calendar_company_id="COMP-A-001",
            calendar_venue_id="VEN-A-001",
            calendar_work_area_id="WORK-A-001",
            owner_payroll_id=None,
        )
        assert result.allowed is False

    def test_permission_result_structure(self, company_a, admin_executive_a):
        """Test PermissionResult has all required fields."""
        result = can_user_write_to_calendar(
            calendar_type="company",
            user_role_id=admin_executive_a.role_id,
            user_payroll_id=admin_executive_a.payroll_id,
            user_company_id=admin_executive_a.company_id,
            calendar_company_id=company_a["company_id"],
            calendar_venue_id=company_a["venue_id"],
            calendar_work_area_id=company_a["work_area_id"],
            owner_payroll_id=None,
        )
        assert isinstance(result, PermissionResult)
        assert hasattr(result, "allowed")
        assert hasattr(result, "can_write")
        assert hasattr(result, "reason")
        assert isinstance(result.allowed, bool)
        assert isinstance(result.can_write, bool)
        assert isinstance(result.reason, str)
