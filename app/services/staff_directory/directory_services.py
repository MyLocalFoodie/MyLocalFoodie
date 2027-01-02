"""
Staff Directory Services
Business logic for employee directory operations.

Auto-Discovery Compliance:
- SERVICE_NAMESPACE: "staff_directory"
- SERVICE_EXPORTS: Explicit exports for services registry
"""

from typing import Any, Dict, List, Optional, Tuple
import logging

from app.modules.auth import VENUE, Access
from app.utils.auth.auth_utils import USERS_COLLECTION, _get_db

logger = logging.getLogger(__name__)

# ============================================================================
# Services Registry Configuration
# ============================================================================

SERVICE_NAMESPACE = "staff_directory"
SERVICE_PRIORITY = 100


# Who can see whom is in app/modules/auth/permissions_system_module.py. These tiers choose which
# columns the directory shows, and onboarding uses them too.
# Middle part of a role_id (e.g. BOH-EXE-207) -> access tier.
# Every other code (DPM, SDM, EMP) gets the default, most restricted view.
ROLE_TIERS = {
    'EXE': 'Executive Management',
    'SRM': 'Senior Management',
    'MGT': 'Management',
}
COMPANY_WIDE_TIERS = ('Executive Management', 'Senior Management')

# Fields are allow-listed so credentials, bank and tax details never leave the DB.
DIRECTORY_FIELDS = (
    'payroll_id', 'first_name', 'last_name', 'preferred_name', 'role_id',
    'role_name', 'venue_name', 'work_area_name', 'status', 'work_email',
    'personal_contact',
)
PROFILE_FIELDS = DIRECTORY_FIELDS + (
    'company_name', 'date_of_birth', 'address', 'suburb', 'state', 'post_code',
    'next_of_kin', 'employment_details.hired_date',
    'employment_details.employment_type', 'employment_details.department',
    'employment_details.hours_per_week', 'leave_entitlements',
)
PAY_FIELDS = ('employment_details.pay_type', 'employment_details.pay_rate')


def get_role_tier(role_id: Optional[str]) -> str:
    """Map a role_id to its access tier ('default' if unknown)."""
    parts = (role_id or '').split('-')
    return ROLE_TIERS.get(parts[1], 'default') if len(parts) == 3 else 'default'


class DirectoryService:
    """
    Service class for staff directory operations.

    Every read is limited to the viewer's own company.
    """

    def __init__(self):
        """Initialize the directory service."""
        self.users = _get_db()[USERS_COLLECTION]

    def get_viewer(self, payroll_id: Optional[str]) -> Optional[Dict[str, Any]]:
        """Load the signed-in user's current company, work area and role tier."""
        if not payroll_id:
            return None
        viewer = self.users.find_one(
            {'payroll_id': payroll_id},
            {'_id': 0, 'payroll_id': 1, 'company_id': 1, 'work_area_id': 1, 'role_id': 1,
             'venue_id': 1, 'other_venue_ids': 1}
        )
        if not viewer or not viewer.get('company_id'):
            return None
        viewer['tier'] = get_role_tier(viewer.get('role_id'))
        viewer['access'] = Access(viewer)
        return viewer

    def get_directory(self, viewer: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        List the employees a viewer may see: the whole company for executive and
        senior management, the venues they lead for Head Chefs, Venue Managers and the
        like (VENUE_LEADERS in app/modules/auth), otherwise only the
        viewer's own work area.
        """
        query = self._reach(viewer)
        if not viewer['access'].can('staff.see'):
            if not viewer.get('work_area_id'):
                return []
            query['work_area_id'] = viewer['work_area_id']

        return list(
            self.users.find(query, self._projection(DIRECTORY_FIELDS, viewer))
            .sort([('last_name', 1), ('first_name', 1)])
        )

    def get_profile(
        self,
        viewer: Dict[str, Any],
        payroll_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get one employee the viewer may see, or None."""
        return self.users.find_one(
            {'payroll_id': payroll_id, **self._reach(viewer)},
            self._projection(PROFILE_FIELDS, viewer)
        )

    @staticmethod
    def _reach(viewer: Dict[str, Any]) -> Dict[str, Any]:
        """The viewer's company, or only the venues they lead in it."""
        query = {'company_id': viewer['company_id']}
        if viewer['access'].scope('staff.see') == VENUE:
            query['venue_id'] = {'$in': viewer['access'].venues}
        return query

    @staticmethod
    def _projection(fields: Tuple[str, ...], viewer: Dict[str, Any]) -> Dict[str, int]:
        """Build a projection; pay fields are for executive management only."""
        if viewer['access'].can('staff.see_pay'):
            fields = fields + PAY_FIELDS
        return {'_id': 0, **{field: 1 for field in fields}}


# ============================================================================
# Services Registry Exports
# ============================================================================

# Services registry explicit exports
SERVICE_EXPORTS = {
    "DirectoryService": DirectoryService,
}
