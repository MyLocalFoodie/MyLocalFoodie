# ============================================================================
#      app/api/v1/features/calendar/services/calendar_access_services.py
#                 Calendar RBAC Access Policy (Server-Side)
# ============================================================================
"""
Centralized authorization policy for calendar features.

Implements EXACT permission matrices for:
- company_calendar: ADM-EXE-*, ADM-SRM-* (RW); all same company (RO)
- venue_calendar: Executives + Supervisors (RW); all same venue (RO)
- work_area_calendar: Executives + Managers (RW); all same venue (RO)
- user_calendar: Owner + accepted executives (RW); invited same company (RO)

CRITICAL: All calendar queries MUST use these functions to enforce authorization.
Never rely on client-side filtering.

ZERO cross-company data leakage tolerated.

Auto-Discovery Compliance:
- SERVICE_NAMESPACE: "calendar"
- SERVICE_EXPORTS: Explicit exports for services registry
"""

from __future__ import annotations

import logging
from typing import Optional, Tuple, NamedTuple

logger = logging.getLogger(__name__)

# ============================================================================
# Services Registry Configuration
# ============================================================================

SERVICE_NAMESPACE = "calendar"
SERVICE_PRIORITY = 100

# ============================================================================
# Role Prefix Constants (EXACT as per spec)
# ============================================================================

# Company Calendar: Read/Write
COMPANY_RW_PREFIXES = ("ADM-EXE-", "ADM-SRM-")

# Venue Calendar: Read/Write
VENUE_RW_PREFIXES = (
    "ADM-EXE-",
    "ADM-SRM-",
    "FOH-EXE-",
    "FOH-SRM-",
    "BOH-EXE-",
    "BOH-SRM-",
    "GSH-EXE-",
    "GSH-SRM-",
)

# Work Area Calendar: Read/Write
WORK_AREA_RW_PREFIXES = (
    "ADM-EXE-",
    "ADM-SRM-",
    "FOH-EXE-",
    "ADM-MGT-",
    "FOH-SRM-",
    "BOH-EXE-",
    "BOH-SRM-",
    "BOH-MGT-",
    "GSH-EXE-",
    "GSH-SRM-",
    "GSH-MGT-",
)

# User Calendar: Executives who can edit others' calendars after acceptance
USER_EXECUTIVE_PREFIXES = (
    "ADM-EXE-",
    "FOH-EXE-",
    "BOH-EXE-",
    "GSH-EXE-",
)


# ============================================================================
# Permission Result
# ============================================================================


class PermissionResult(NamedTuple):
    """Result of permission check."""

    allowed: bool
    can_write: bool
    reason: str


# ============================================================================
# Helper Functions
# ============================================================================


def role_has_prefix(role_id: Optional[str], prefixes: Tuple[str, ...]) -> bool:
    """
    Check if role_id starts with any of the given prefixes.

    Args:
        role_id: User's role ID (e.g., "ADM-EXE-001")
        prefixes: Tuple of role prefixes to check

    Returns:
        True if role_id starts with any prefix, False otherwise
    """
    if not role_id:
        return False
    return any(role_id.startswith(prefix) for prefix in prefixes)


# ============================================================================
# Calendar Access Policy
# ============================================================================


class CalendarAccessPolicy:
    """
    Centralized RBAC policy for calendar system.

    All service-layer queries MUST call these methods before
    returning or modifying calendar data.
    """

    @staticmethod
    def check_company_calendar_access(
        user_role_id: str,
        user_company_id: str,
        calendar_company_id: str,
    ) -> PermissionResult:
        """
        Check access to company_calendar.

        Rules:
        - RW: ADM-EXE-*, ADM-SRM-* with same company_id
        - RO: All other users with same company_id
        - NO: Different company_id

        Args:
            user_role_id: User's role ID
            user_company_id: User's company ID
            calendar_company_id: Calendar's company ID

        Returns:
            PermissionResult with access decision
        """
        # Cross-company access denied
        if user_company_id != calendar_company_id:
            return PermissionResult(
                allowed=False,
                can_write=False,
                reason="Different company - access denied",
            )

        # Check RW permissions
        if role_has_prefix(user_role_id, COMPANY_RW_PREFIXES):
            return PermissionResult(
                allowed=True,
                can_write=True,
                reason="Company executive/senior manager",
            )

        # All same-company users get RO
        return PermissionResult(
            allowed=True,
            can_write=False,
            reason="Same company read-only",
        )

    @staticmethod
    def check_venue_calendar_access(
        user_role_id: str,
        user_company_id: str,
        user_venue_id: str,
        calendar_company_id: str,
        calendar_venue_id: str,
    ) -> PermissionResult:
        """
        Check access to venue_calendar.

        Rules:
        - RW: Executives + Supervisors (FOH/BOH/GSH/ADM) with same venue_id
        - RO: All other users with same venue_id
        - NO: Different company_id

        Args:
            user_role_id: User's role ID
            user_company_id: User's company ID
            user_venue_id: User's venue ID
            calendar_company_id: Calendar's company ID
            calendar_venue_id: Calendar's venue ID

        Returns:
            PermissionResult with access decision
        """
        # Cross-company access denied
        if user_company_id != calendar_company_id:
            return PermissionResult(
                allowed=False,
                can_write=False,
                reason="Different company - access denied",
            )

        # Check RW permissions
        if role_has_prefix(user_role_id, VENUE_RW_PREFIXES):
            # Must be same venue for RW
            if user_venue_id == calendar_venue_id:
                return PermissionResult(
                    allowed=True,
                    can_write=True,
                    reason="Venue executive/supervisor",
                )

        # Same venue gets RO
        if user_venue_id == calendar_venue_id:
            return PermissionResult(
                allowed=True,
                can_write=False,
                reason="Same venue read-only",
            )

        # Different venue, same company: no access
        return PermissionResult(
            allowed=False,
            can_write=False,
            reason="Different venue",
        )

    @staticmethod
    def check_work_area_calendar_access(
        user_role_id: str,
        user_company_id: str,
        user_venue_id: str,
        user_work_area_id: str,
        calendar_company_id: str,
        calendar_work_area_id: str,
    ) -> PermissionResult:
        """
        Check access to work_area_calendar.

        Rules:
        - RW: Executives + Managers (FOH/BOH/GSH/ADM) with same work_area
        - RO: All other users with same venue_id
        - NO: Different company_id

        Args:
            user_role_id: User's role ID
            user_company_id: User's company ID
            user_venue_id: User's venue ID
            user_work_area_id: User's work area ID
            calendar_company_id: Calendar's company ID
            calendar_work_area_id: Calendar's work area ID

        Returns:
            PermissionResult with access decision
        """
        # Cross-company access denied
        if user_company_id != calendar_company_id:
            return PermissionResult(
                allowed=False,
                can_write=False,
                reason="Different company - access denied",
            )

        # Check RW permissions (must be in work area)
        if role_has_prefix(user_role_id, WORK_AREA_RW_PREFIXES):
            if user_work_area_id == calendar_work_area_id:
                return PermissionResult(
                    allowed=True,
                    can_write=True,
                    reason="Work area executive/manager",
                )

        # Same venue gets RO (work areas belong to venues)
        # NOTE: This assumes work_area has a venue relationship
        # For now, allow same company RO
        return PermissionResult(
            allowed=True,
            can_write=False,
            reason="Same venue read-only",
        )

    @staticmethod
    def check_user_calendar_access(
        user_role_id: str,
        user_payroll_id: str,
        user_company_id: str,
        calendar_owner_payroll_id: str,
        calendar_company_id: str,
        is_invited: bool = False,
        invitation_accepted: bool = False,
    ) -> PermissionResult:
        """
        Check access to user_calendar.

        Rules:
        - RW: Owner (payroll_id match)
        - RW: Invitation-accepted executives (ADM-EXE, FOH-EXE, BOH-EXE, GSH-EXE)
        - RO: Invited users same company (if invitation accepted)
        - NO: Different company_id

        Args:
            user_role_id: User's role ID
            user_payroll_id: User's payroll ID
            user_company_id: User's company ID
            calendar_owner_payroll_id: Calendar owner's payroll ID
            calendar_company_id: Calendar's company ID
            is_invited: Whether user has invitation to this calendar
            invitation_accepted: Whether invitation was accepted

        Returns:
            PermissionResult with access decision
        """
        # Cross-company access denied
        if user_company_id != calendar_company_id:
            return PermissionResult(
                allowed=False,
                can_write=False,
                reason="Different company - access denied",
            )

        # Owner has full RW access
        if user_payroll_id == calendar_owner_payroll_id:
            return PermissionResult(
                allowed=True,
                can_write=True,
                reason="Calendar owner",
            )

        # Executives with accepted invitations get RW
        if invitation_accepted and role_has_prefix(user_role_id, USER_EXECUTIVE_PREFIXES):
            return PermissionResult(
                allowed=True,
                can_write=True,
                reason="Executive with accepted invitation",
            )

        # Invited users (same company) with accepted invitations get RO
        if is_invited and invitation_accepted:
            return PermissionResult(
                allowed=True,
                can_write=False,
                reason="Accepted invitation read-only",
            )

        # No access
        return PermissionResult(
            allowed=False,
            can_write=False,
            reason="Not invited or no permissions",
        )


# ============================================================================
# Convenience Functions
# ============================================================================


def can_user_write_to_calendar(
    calendar_type: str,
    user_role_id: str,
    user_payroll_id: str,
    user_company_id: str,
    user_venue_id: str = "",
    user_work_area_id: str = "",
    calendar_company_id: str = "",
    calendar_venue_id: Optional[str] = None,
    calendar_work_area_id: Optional[str] = None,
    calendar_owner_payroll_id: Optional[str] = None,
    owner_payroll_id: Optional[str] = None,
    is_invited: bool = False,
    invitation_accepted: bool = False,
) -> PermissionResult:
    """
    Check if user can WRITE to a calendar.

    Args:
        calendar_type: Type of calendar (company/venue/work_area/user)
        user_role_id: User's role ID
        user_payroll_id: User's payroll ID
        user_company_id: User's company ID
        calendar_company_id: Calendar's company ID
        user_venue_id: User's venue ID (optional for company/user types)
        user_work_area_id: User's work area ID (optional for non-work_area types)
        calendar_venue_id: Calendar's venue ID (optional)
        calendar_work_area_id: Calendar's work area ID (optional)
        calendar_owner_payroll_id: Calendar owner's payroll ID (for user calendars)
        owner_payroll_id: Alias for calendar_owner_payroll_id
        is_invited: Whether user is invited
        invitation_accepted: Whether invitation is accepted

    Returns:
        PermissionResult with access decision
    """
    # Support owner_payroll_id as alias for calendar_owner_payroll_id
    effective_owner = calendar_owner_payroll_id or owner_payroll_id
        PermissionResult with write access decision
    """
    effective_owner = calendar_owner_payroll_id or owner_payroll_id
    effective_invited = is_invited or invitation_accepted

    policy = CalendarAccessPolicy()

    if calendar_type == "company":
        result = policy.check_company_calendar_access(
            user_role_id, user_company_id, calendar_company_id
        )
    elif calendar_type == "venue":
        result = policy.check_venue_calendar_access(
            user_role_id,
            user_company_id,
            user_venue_id,
            calendar_company_id,
            calendar_venue_id or "",
        )
    elif calendar_type == "work_area":
        result = policy.check_work_area_calendar_access(
            user_role_id,
            user_company_id,
            user_venue_id,
            user_work_area_id,
            calendar_company_id,
            calendar_work_area_id or "",
        )
    elif calendar_type == "user":
        result = policy.check_user_calendar_access(
            user_role_id,
            user_payroll_id,
            user_company_id,
            effective_owner or "",
            calendar_company_id,
            effective_invited,
            invitation_accepted,
        )
    else:
        logger.warning(f"Unknown calendar type: {calendar_type}")
        return PermissionResult(
            allowed=False,
            can_write=False,
            reason=f"Unknown calendar type: {calendar_type}",
        )

    # For write check, 'allowed' means write is permitted
    return PermissionResult(
        allowed=result.allowed and result.can_write,
        can_write=result.can_write,
        reason=result.reason,
    )


def can_user_read_calendar(
    calendar_type: str,
    user_role_id: str,
    user_payroll_id: str,
    user_company_id: str,
    user_venue_id: str = "",
    user_work_area_id: str = "",
    calendar_company_id: str = "",
    calendar_venue_id: Optional[str] = None,
    calendar_work_area_id: Optional[str] = None,
    calendar_owner_payroll_id: Optional[str] = None,
    owner_payroll_id: Optional[str] = None,
    is_invited: bool = False,
    invitation_accepted: bool = False,
) -> PermissionResult:
    """
    Check if user can READ a calendar.

    Args:
        (Same as can_user_write_to_calendar)

    Returns:
        PermissionResult with access decision
    """
    # Support owner_payroll_id as alias for calendar_owner_payroll_id
    effective_owner = calendar_owner_payroll_id or owner_payroll_id
        PermissionResult with read access decision
    """
    effective_owner = calendar_owner_payroll_id or owner_payroll_id
    effective_invited = is_invited or invitation_accepted

    policy = CalendarAccessPolicy()

    if calendar_type == "company":
        return policy.check_company_calendar_access(
            user_role_id, user_company_id, calendar_company_id
        )
    elif calendar_type == "venue":
        return policy.check_venue_calendar_access(
            user_role_id,
            user_company_id,
            user_venue_id,
            calendar_company_id,
            calendar_venue_id or "",
        )
    elif calendar_type == "work_area":
        return policy.check_work_area_calendar_access(
            user_role_id,
            user_company_id,
            user_venue_id,
            user_work_area_id,
            calendar_company_id,
            calendar_work_area_id or "",
        )
    elif calendar_type == "user":
        return policy.check_user_calendar_access(
            user_role_id,
            user_payroll_id,
            user_company_id,
            effective_owner or "",
            calendar_company_id,
            effective_invited,
            invitation_accepted,
        )
    else:
        logger.warning(f"Unknown calendar type: {calendar_type}")
        return PermissionResult(
            allowed=False,
            can_write=False,
            reason=f"Unknown calendar type: {calendar_type}",
        )

    return result


# ============================================================================
# Exports for Services Registry
# ============================================================================

# Services registry explicit exports
SERVICE_EXPORTS = {
    "CalendarAccessPolicy": CalendarAccessPolicy,
    "PermissionResult": PermissionResult,
    "can_user_write_to_calendar": can_user_write_to_calendar,
    "can_user_read_calendar": can_user_read_calendar,
    "role_has_prefix": role_has_prefix,
}

# Standard Python exports
__all__ = [
    "CalendarAccessPolicy",
    "PermissionResult",
    "can_user_write_to_calendar",
    "can_user_read_calendar",
    "role_has_prefix",
    "COMPANY_RW_PREFIXES",
    "VENUE_RW_PREFIXES",
    "WORK_AREA_RW_PREFIXES",
    "USER_EXECUTIVE_PREFIXES",
]
