# ============================================================================
#                   app/services/calendar_access.py
#           Calendar RBAC Access Policy - Exact Permission Matrices
# ============================================================================
"""
Centralized RBAC (Role-Based Access Control) for calendar operations.

Implements EXACT permission matrices for sub-calendars:
- company_calendar: Executives (RW), all company users (RO)
- venue_calendar: Executives + Supervisors (RW), all venue users (RO)
- work_area_calendar: Executives + Managers (RW), all venue users (RO)
- user_calendar: Owner + accepted executives (RW), invited users (RO)

ALL authorization checks happen server-side. Never rely on client filtering.

Security Principles:
1. Never return cross-company data
2. Always check user context (company_id, venue_id, role_id)
3. Log all authorization decisions (debug level)
4. Fail closed (deny by default)
"""

from __future__ import annotations

import logging
from typing import Optional, Dict, Any
from enum import Enum

logger = logging.getLogger(__name__)


# ============================================================================
# Permission Enums
# ============================================================================

class Permission(str, Enum):
    """Permission levels for calendar access."""
    READ_WRITE = "RW"
    READ_ONLY = "RO"
    NO_ACCESS = "NONE"


# ============================================================================
# Role Prefix Constants (EXACT per requirements)
# ============================================================================

# Company Calendar: RW access
COMPANY_RW_PREFIXES = (
    "ADM-EXE-",  # Admin Executive
    "ADM-SRM-",  # Admin Senior Management
)

# Venue Calendar: RW access
VENUE_RW_PREFIXES = (
    "ADM-EXE-",  # Admin Executive
    "ADM-SRM-",  # Admin Senior Management
    "FOH-EXE-",  # Front of House Executive
    "FOH-SRM-",  # Front of House Senior Management
    "BOH-EXE-",  # Back of House Executive
    "BOH-SRM-",  # Back of House Senior Management
    "GSH-EXE-",  # Guest Services/Hospitality Executive
    "GSH-SRM-",  # Guest Services/Hospitality Senior Management
)

# Work Area Calendar: RW access
WORK_AREA_RW_PREFIXES = (
    "ADM-EXE-",  # Admin Executive
    "ADM-SRM-",  # Admin Senior Management
    "FOH-EXE-",  # Front of House Executive
    "ADM-MGT-",  # Admin Management
    "FOH-SRM-",  # Front of House Senior Management
    "BOH-EXE-",  # Back of House Executive
    "BOH-SRM-",  # Back of House Senior Management
    "BOH-MGT-",  # Back of House Management
    "GSH-EXE-",  # Guest Services/Hospitality Executive
    "GSH-SRM-",  # Guest Services/Hospitality Senior Management
    "GSH-MGT-",  # Guest Services/Hospitality Management
)

# User Calendar: Executive RW access (for accepted invitations)
USER_EXEC_PREFIXES = (
    "ADM-EXE-",  # Admin Executive
    "FOH-EXE-",  # Front of House Executive
    "BOH-EXE-",  # Back of House Executive
    "GSH-EXE-",  # Guest Services/Hospitality Executive
)


# ============================================================================
# Helper Functions
# ============================================================================

def role_prefix_any(role_id: Optional[str], prefixes: tuple[str, ...]) -> bool:
    """
    Check if role_id starts with any of the given prefixes.

    Args:
        role_id: User's role ID (e.g., "ADM-EXE-001")
        prefixes: Tuple of prefixes to check (e.g., ("ADM-EXE-", "ADM-SRM-"))

    Returns:
        True if role matches any prefix, False otherwise
    """
    if not role_id or not isinstance(role_id, str):
        return False
    return any(role_id.startswith(prefix) for prefix in prefixes)


# ============================================================================
# CalendarAccessPolicy
# ============================================================================

class CalendarAccessPolicy:
    """
    Central RBAC policy for calendar operations.

    Enforces EXACT permission matrices as specified:
    - company_calendar: Executives (RW), company users (RO)
    - venue_calendar: Executives + Supervisors (RW), venue users (RO)
    - work_area_calendar: Executives + Managers (RW), venue users (RO)
    - user_calendar: Owner + accepted executives (RW), invited users (RO)
    """

    @staticmethod
    def check_company_calendar_permission(
        user: Dict[str, Any],
        calendar_company_id: str,
    ) -> Permission:
        """
        Check permission for company_calendar.

        Rules:
        - RW: role_id in [ADM-EXE-*, ADM-SRM-*]
        - RO: all other users with same company_id
        - NONE: different company_id

        Args:
            user: User context dict (must have: company_id, role_id)
            calendar_company_id: Calendar's company_id

        Returns:
            Permission level (RW/RO/NONE)
        """
        user_company_id = user.get("company_id")
        user_role_id = user.get("role_id")

        # Cross-company access: DENY
        if user_company_id != calendar_company_id:
            logger.debug(
                f"Company calendar access denied: cross-company "
                f"(user={user_company_id}, calendar={calendar_company_id})"
            )
            return Permission.NO_ACCESS

        # Same company: Check role
        if role_prefix_any(user_role_id, COMPANY_RW_PREFIXES):
            logger.debug(f"Company calendar RW granted to {user_role_id}")
            return Permission.READ_WRITE

        # Same company, non-executive: Read-only
        logger.debug(f"Company calendar RO granted to {user_role_id}")
        return Permission.READ_ONLY

    @staticmethod
    def check_venue_calendar_permission(
        user: Dict[str, Any],
        calendar_company_id: str,
        calendar_venue_id: str,
    ) -> Permission:
        """
        Check permission for venue_calendar.

        Rules:
        - RW: role_id in [ADM-EXE-*, ADM-SRM-*, FOH-EXE-*, FOH-SRM-*,
                          BOH-EXE-*, BOH-SRM-*, GSH-EXE-*, GSH-SRM-*]
        - RO: all other users with same venue_id
        - NONE: different company_id

        Args:
            user: User context dict (must have: company_id, venue_id, role_id)
            calendar_company_id: Calendar's company_id
            calendar_venue_id: Calendar's venue_id

        Returns:
            Permission level (RW/RO/NONE)
        """
        user_company_id = user.get("company_id")
        user_venue_id = user.get("venue_id")
        user_role_id = user.get("role_id")

        # Cross-company access: DENY
        if user_company_id != calendar_company_id:
            logger.debug(
                f"Venue calendar access denied: cross-company "
                f"(user={user_company_id}, calendar={calendar_company_id})"
            )
            return Permission.NO_ACCESS

        # Check RW roles
        if role_prefix_any(user_role_id, VENUE_RW_PREFIXES):
            logger.debug(f"Venue calendar RW granted to {user_role_id}")
            return Permission.READ_WRITE

        # Same venue: Read-only
        if user_venue_id == calendar_venue_id:
            logger.debug(
                f"Venue calendar RO granted to {user_role_id} "
                f"(same venue: {user_venue_id})"
            )
            return Permission.READ_ONLY

        # Different venue, same company: No access
        logger.debug(
            f"Venue calendar access denied: different venue "
            f"(user={user_venue_id}, calendar={calendar_venue_id})"
        )
        return Permission.NO_ACCESS

    @staticmethod
    def check_work_area_calendar_permission(
        user: Dict[str, Any],
        calendar_company_id: str,
        calendar_venue_id: str,
        calendar_work_area_id: str,
    ) -> Permission:
        """
        Check permission for work_area_calendar.

        Rules:
        - RW: role_id in [ADM-EXE-*, ADM-SRM-*, FOH-EXE-*, ADM-MGT-*, FOH-SRM-*,
                          BOH-EXE-*, BOH-SRM-*, BOH-MGT-*, GSH-EXE-*, GSH-SRM-*, GSH-MGT-*]
        - RO: all other users with same venue_id
        - NONE: different company_id

        Args:
            user: User context dict (must have: company_id, venue_id, work_area_id, role_id)
            calendar_company_id: Calendar's company_id
            calendar_venue_id: Calendar's venue_id
            calendar_work_area_id: Calendar's work_area_id

        Returns:
            Permission level (RW/RO/NONE)
        """
        user_company_id = user.get("company_id")
        user_venue_id = user.get("venue_id")
        user_role_id = user.get("role_id")

        # Cross-company access: DENY
        if user_company_id != calendar_company_id:
            logger.debug(
                f"Work area calendar access denied: cross-company "
                f"(user={user_company_id}, calendar={calendar_company_id})"
            )
            return Permission.NO_ACCESS

        # Check RW roles
        if role_prefix_any(user_role_id, WORK_AREA_RW_PREFIXES):
            logger.debug(f"Work area calendar RW granted to {user_role_id}")
            return Permission.READ_WRITE

        # Same venue: Read-only (NOTE: Requirement says "same venue", not "same work_area")
        if user_venue_id == calendar_venue_id:
            logger.debug(
                f"Work area calendar RO granted to {user_role_id} "
                f"(same venue: {user_venue_id})"
            )
            return Permission.READ_ONLY

        # Different venue, same company: No access
        logger.debug(
            f"Work area calendar access denied: different venue "
            f"(user={user_venue_id}, calendar={calendar_venue_id})"
        )
        return Permission.NO_ACCESS

    @staticmethod
    def check_user_calendar_permission(
        user: Dict[str, Any],
        calendar_company_id: str,
        calendar_owner_payroll_id: str,
        user_has_accepted_invite: bool = False,
    ) -> Permission:
        """
        Check permission for user_calendar.

        Rules:
        - RW: the owner (payroll_id matches) OR
              invitation-accepted users with role_id in [ADM-EXE-*, FOH-EXE-*, BOH-EXE-*, GSH-EXE-*]
        - RO: users in same company_id who received/accepted an invite
        - NONE: different company_id OR no invite

        Args:
            user: User context dict (must have: company_id, payroll_id, role_id)
            calendar_company_id: Calendar's company_id
            calendar_owner_payroll_id: Calendar owner's payroll_id
            user_has_accepted_invite: Whether user has accepted invite to this calendar

        Returns:
            Permission level (RW/RO/NONE)
        """
        user_company_id = user.get("company_id")
        user_payroll_id = user.get("payroll_id")
        user_role_id = user.get("role_id")

        # Cross-company access: DENY
        if user_company_id != calendar_company_id:
            logger.debug(
                f"User calendar access denied: cross-company "
                f"(user={user_company_id}, calendar={calendar_company_id})"
            )
            return Permission.NO_ACCESS

        # Owner: Full RW access
        if user_payroll_id == calendar_owner_payroll_id:
            logger.debug(f"User calendar RW granted to owner {user_payroll_id}")
            return Permission.READ_WRITE

        # Accepted invite + Executive role: RW access
        if user_has_accepted_invite and role_prefix_any(user_role_id, USER_EXEC_PREFIXES):
            logger.debug(
                f"User calendar RW granted to executive {user_payroll_id} "
                f"(accepted invite)"
            )
            return Permission.READ_WRITE

        # Accepted invite (non-executive): RO access
        if user_has_accepted_invite:
            logger.debug(
                f"User calendar RO granted to {user_payroll_id} "
                f"(accepted invite, non-executive)"
            )
            return Permission.READ_ONLY

        # Same company, no invite: No access
        logger.debug(
            f"User calendar access denied: no invite "
            f"(user={user_payroll_id}, owner={calendar_owner_payroll_id})"
        )
        return Permission.NO_ACCESS

    @staticmethod
    def can_read(permission: Permission) -> bool:
        """Check if permission allows read access."""
        return permission in [Permission.READ_WRITE, Permission.READ_ONLY]

    @staticmethod
    def can_write(permission: Permission) -> bool:
        """Check if permission allows write access."""
        return permission == Permission.READ_WRITE

    @staticmethod
    def get_permission_for_calendar(
        user: Dict[str, Any],
        calendar: Dict[str, Any],
        user_has_accepted_invite: bool = False,
    ) -> Permission:
        """
        Get permission level for a calendar based on type.

        Args:
            user: User context dict
            calendar: Calendar dict (must have: calendar_type, company_id, etc.)
            user_has_accepted_invite: Whether user has accepted invite (for user calendars)

        Returns:
            Permission level (RW/RO/NONE)
        """
        calendar_type = calendar.get("calendar_type")

        if calendar_type == "company":
            return CalendarAccessPolicy.check_company_calendar_permission(
                user=user,
                calendar_company_id=calendar.get("company_id"),
            )

        elif calendar_type == "venue":
            return CalendarAccessPolicy.check_venue_calendar_permission(
                user=user,
                calendar_company_id=calendar.get("company_id"),
                calendar_venue_id=calendar.get("venue_id"),
            )

        elif calendar_type == "work_area":
            return CalendarAccessPolicy.check_work_area_calendar_permission(
                user=user,
                calendar_company_id=calendar.get("company_id"),
                calendar_venue_id=calendar.get("venue_id"),
                calendar_work_area_id=calendar.get("work_area_id"),
            )

        elif calendar_type == "user":
            return CalendarAccessPolicy.check_user_calendar_permission(
                user=user,
                calendar_company_id=calendar.get("company_id"),
                calendar_owner_payroll_id=calendar.get("payroll_id"),
                user_has_accepted_invite=user_has_accepted_invite,
            )

        else:
            logger.warning(f"Unknown calendar type: {calendar_type}")
            return Permission.NO_ACCESS


# ============================================================================
# Convenience Functions
# ============================================================================

def user_can_read_calendar(
    user: Dict[str, Any],
    calendar: Dict[str, Any],
    user_has_accepted_invite: bool = False,
) -> bool:
    """
    Check if user has read access to calendar.

    Args:
        user: User context dict
        calendar: Calendar dict
        user_has_accepted_invite: Whether user has accepted invite (for user calendars)

    Returns:
        True if user can read, False otherwise
    """
    permission = CalendarAccessPolicy.get_permission_for_calendar(
        user=user,
        calendar=calendar,
        user_has_accepted_invite=user_has_accepted_invite,
    )
    return CalendarAccessPolicy.can_read(permission)


def user_can_write_calendar(
    user: Dict[str, Any],
    calendar: Dict[str, Any],
    user_has_accepted_invite: bool = False,
) -> bool:
    """
    Check if user has write access to calendar.

    Args:
        user: User context dict
        calendar: Calendar dict
        user_has_accepted_invite: Whether user has accepted invite (for user calendars)

    Returns:
        True if user can write, False otherwise
    """
    permission = CalendarAccessPolicy.get_permission_for_calendar(
        user=user,
        calendar=calendar,
        user_has_accepted_invite=user_has_accepted_invite,
    )
    return CalendarAccessPolicy.can_write(permission)


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    "Permission",
    "CalendarAccessPolicy",
    "user_can_read_calendar",
    "user_can_write_calendar",
    "role_prefix_any",
]
