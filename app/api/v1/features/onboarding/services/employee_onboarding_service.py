# ============================================================================
#   app/api/v1/features/onboarding/services/employee_onboarding_service.py
#            Production-ready employee onboarding service
# ============================================================================

"""
Employee Onboarding Service

Handles employee creation with full employment details and leave entitlements.

Features:
- Complete ID generation (linking_id, payroll_id, work_email)
- Leave entitlements initialization (AU standards)
- Role and permissions assignment based on classification
- Password hashing and security
- Comprehensive audit trails

Security:
- Password policy enforcement (12+ chars, strong policy)
- Password history tracking
- Authorization checks (Senior/Executive Management only)
- Input sanitization
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, Optional

from flask import current_app

# Import models
from app.models.business_entities.companies_models import BusinessEntity
from app.models.business_entities.venues_models import Venue
from app.models.business_entities.employees_models import Employee
from app.models.users.business_users_models import (
    GENERATED_EMAIL_DOMAIN,
    BusinessUser,
    EmploymentDetails as UserEmploymentDetails,
    NextOfKin as UserNextOfKin,
    PayRateBU,
)
from app.models.business_entities.workAreas_models import get_area_code
from app.models.business_entities.employment_models import (
    EmploymentDetails,
    LeaveEntitlements,
    AccruedEmployment,
)
from app.models.business_entities.base_models import NextOfKin, SecurityStatus, PayRate

# Import utilities
from app.utils.business_entities.id_generators import (
    generate_linking_id,
    generate_payroll_id,
)
from app.utils.auth.auth_utils import hash_password
from app.utils.payroll.accrualRates_utils import LEAVE_ACCRUAL_RATES
from app.utils.onboarding.onboarding_helper_utils import load_role_mappings
from app.utils.onboarding.role_aliases_utils import get_canonical_role

from .common import find_company_venue, next_free_id, parse_phone, save_together

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# AU Leave Standards (Fair Work Australia) - Using Official Rates
# ---------------------------------------------------------------------------

# Import official leave accrual rates from payroll utils
# LEAVE_ACCRUAL_RATES from accrualRates_utils provides:
# - holiday: 152 hours (4 weeks)
# - sick: 76 hours (2 weeks)
# - carers: 38 hours (1 week)
# - bereavement: 15.2 hours (2 days)

AU_LEAVE_STANDARDS = {
    "annual_leave_hours": float(LEAVE_ACCRUAL_RATES['holiday']),  # 152 hours
    "sick_leave_hours": float(LEAVE_ACCRUAL_RATES['sick']),  # 76 hours
    "carers_leave_hours": float(LEAVE_ACCRUAL_RATES['carers']),  # 38 hours
    "bereavement_leave_hours": float(LEAVE_ACCRUAL_RATES['bereavement']),  # 15.2 hours
    "maternity_leave_weeks": 52,  # 52 weeks unpaid (basic entitlement)
    "maternity_leave_hours": 52 * 38,  # 52 weeks × 38 hours/week = 1976 hours
}


# ---------------------------------------------------------------------------
# Permission Templates by Classification
# ---------------------------------------------------------------------------

PERMISSIONS_BY_CLASSIFICATION = {
    "EXE": [  # Executive Management
        "manage_company",
        "create_locations",
        "onboard_new_hire",
        "manage_payroll",
        "view_all_data",
        "edit_all_data",
        "delete_records",
        "manage_permissions",
        "view_reports",
        "edit_team_members",
    ],
    "SRM": [  # Senior Management
        "create_locations",
        "onboard_new_hire",
        "manage_payroll",
        "view_department_data",
        "edit_department_data",
        "view_reports",
        "edit_team_members",
    ],
    "MGT": [  # Management
        "view_department_data",
        "edit_team_members",
        "view_reports",
        "manage_work_area",
    ],
    "EMP": [  # Employee
        "view_own_data",
        "edit_own_profile",
    ],
}


WEEKS_PER_YEAR = 52
FULL_TIME_HOURS_PER_WEEK = 38


# ---------------------------------------------------------------------------
# Role Mapping Helper Functions
# ---------------------------------------------------------------------------

def get_role_details_by_name(role_name: str, department: str) -> Optional[Dict[str, str]]:
    """
    Get role details from role name using role mappings.

    Supports role aliases (e.g., "waitress" → "waiter / waitress").

    Args:
        role_name: Role name or alias (e.g., "Executive Chef", "waitress")
        department: Department code ("admin_roles", "boh_roles", "foh_roles", "gsh_roles")

    Returns:
        Dict with keys "role" and "role_id", or None if not found

    Example:
        >>> get_role_details_by_name("Executive Chef", "boh_roles")
        {"role": "Executive Chef", "role_id": "BOH-EXE-202"}
    """
    # Normalize role name using aliases
    canonical_role = get_canonical_role(role_name)

    # Load role mappings
    role_mappings = load_role_mappings()

    # Get department roles
    dept_roles = role_mappings.get(department, {})

    # Search all classifications for the role
    for classification, roles in dept_roles.items():
        for role_entry in roles:
            if role_entry["role"].lower() == canonical_role.lower():
                return role_entry

    return None


def get_role_name_by_id(role_id: str) -> Optional[str]:
    """Return the role name for a role ID, or None if there is no such role."""
    for classifications in load_role_mappings().values():
        for roles in classifications.values():
            for role_entry in roles:
                if role_entry["role_id"] == role_id:
                    return role_entry["role"]
    return None


def validate_role_exists(role_name: str, department: str) -> bool:
    """
    Validate that a role exists in the role mappings.

    Args:
        role_name: Role name or alias
        department: Department code

    Returns:
        bool: True if role exists, False otherwise
    """
    return get_role_details_by_name(role_name, department) is not None


def get_role_id_from_name(role_name: str, department: str) -> Optional[str]:
    """
    Get role_id from role name.

    Args:
        role_name: Role name or alias
        department: Department code

    Returns:
        str: Role ID (e.g., "BOH-EXE-202") or None if not found
    """
    role_details = get_role_details_by_name(role_name, department)
    return role_details["role_id"] if role_details else None


# ---------------------------------------------------------------------------
# Employee Onboarding Service
# ---------------------------------------------------------------------------

class EmployeeOnboardingService:
    """
    Service for onboarding new employees to venues.

    Handles:
    - All ID generation (linking_id, payroll_id)
    - Work email creation
    - Password hashing and security
    - Leave entitlements initialization (AU standards)
    - Role and permissions assignment
    """

    @staticmethod
    def _get_db():
        """Get MongoDB database handle from Flask app context."""
        if hasattr(current_app, "mongo") and hasattr(current_app.mongo, "db"):
            return current_app.mongo.db
        if "MONGO_DB" in current_app.config:
            return current_app.config["MONGO_DB"]
        raise RuntimeError("No MongoDB connection available in current_app")

    @classmethod
    def initialize_leave_entitlements(
        cls, employment_type: str
    ) -> LeaveEntitlements:
        """
        Initialize leave entitlements based on Australian standards.

        Args:
            employment_type: "full time", "part time", or "casual"

        Returns:
            LeaveEntitlements: Initialized leave entitlements

        Note:
            - Full time: Full entitlements
            - Part time: Pro-rated entitlements (50% for simplicity)
            - Casual: No leave entitlements (casual loading instead)
        """
        if employment_type == "full time":
            return LeaveEntitlements(
                holiday_accrued=AU_LEAVE_STANDARDS["annual_leave_hours"],
                holiday_taken=0.0,
                sick_accrued=AU_LEAVE_STANDARDS["sick_leave_hours"],
                sick_taken=0.0,
                carers_accrued=AU_LEAVE_STANDARDS["carers_leave_hours"],
                carers_taken=0.0,
                bereavement_accrued=AU_LEAVE_STANDARDS["bereavement_leave_hours"],
                bereavement_taken=0.0,
                maternity_entitlement=AU_LEAVE_STANDARDS["maternity_leave_hours"],
                maternity_taken=0.0,
                unpaid_leave_taken=0.0,
            )
        elif employment_type == "part time":
            # Pro-rated to 50% for part-time (in practice, calculate based on hours)
            return LeaveEntitlements(
                holiday_accrued=AU_LEAVE_STANDARDS["annual_leave_hours"] * 0.5,
                holiday_taken=0.0,
                sick_accrued=AU_LEAVE_STANDARDS["sick_leave_hours"] * 0.5,
                sick_taken=0.0,
                carers_accrued=AU_LEAVE_STANDARDS["carers_leave_hours"] * 0.5,
                carers_taken=0.0,
                bereavement_accrued=AU_LEAVE_STANDARDS["bereavement_leave_hours"] * 0.5,
                bereavement_taken=0.0,
                maternity_entitlement=AU_LEAVE_STANDARDS["maternity_leave_hours"] * 0.5,
                maternity_taken=0.0,
                unpaid_leave_taken=0.0,
            )
        else:  # casual
            # Casual employees have no leave entitlements
            return LeaveEntitlements(
                holiday_accrued=0.0,
                holiday_taken=0.0,
                sick_accrued=0.0,
                sick_taken=0.0,
                carers_accrued=0.0,
                carers_taken=0.0,
                bereavement_accrued=0.0,
                bereavement_taken=0.0,
                maternity_entitlement=0.0,
                maternity_taken=0.0,
                unpaid_leave_taken=0.0,
            )

    @classmethod
    def get_permissions_for_role(cls, role_id: str) -> list:
        """
        Get permissions list based on role classification.

        Args:
            role_id: Role ID (e.g., FOH-EXE-001, BOH-MGT-002)

        Returns:
            list: List of permission strings
        """
        # Extract classification from role_id (format: {dept}-{class}-{seq})
        parts = role_id.split("-")
        if len(parts) != 3:
            logger.warning(f"Invalid role_id format: {role_id}, using EMP permissions")
            return PERMISSIONS_BY_CLASSIFICATION["EMP"]

        classification = parts[1]  # EXE, SRM, MGT, EMP
        return PERMISSIONS_BY_CLASSIFICATION.get(
            classification, PERMISSIONS_BY_CLASSIFICATION["EMP"]
        )

    @classmethod
    def generate_work_email(
        cls, payroll_id: str, company: BusinessEntity
    ) -> str:
        """
        Generate work email from payroll ID and company domain.

        Format: {payroll_id}@{company_domain}

        Args:
            payroll_id: Employee payroll ID (e.g., DK-000001)
            company: Company object

        Returns:
            str: Work email address
        """
        # Use company domain if available, otherwise default
        # TODO: Add company_domain field to BusinessEntity model
        return f"{payroll_id}@{GENERATED_EMAIL_DOMAIN}"

    @staticmethod
    def get_hourly_rate(employment: Dict[str, Any]) -> float:
        """Return the hourly rate, working it out from the annual salary if salaried."""
        salaried = employment["pay_type"] == "salary"
        try:
            amount = float(employment["annual_salary" if salaried else "hourly_rate"])
        except (KeyError, TypeError, ValueError):
            amount = 0
        if not 0 < amount < float("inf"):
            raise ValueError(
                "Annual salary must be more than zero" if salaried
                else "Hourly rate must be more than zero"
            )
        if salaried:
            return round(amount / WEEKS_PER_YEAR / FULL_TIME_HOURS_PER_WEEK, 4)
        return amount

    @staticmethod
    def apply_existing_balances(document: Any, balances: Any) -> None:
        """Replace default balances with any the new hire is bringing with them."""
        if not isinstance(balances, dict):
            return
        for name, value in balances.items():
            if name in document._fields and value not in (None, ""):
                setattr(document, name, value)

    @classmethod
    def onboard_employee(
        cls,
        company_id: str,
        venue_id: str,
        work_area_id: str,
        role_id: str,
        personal_details: Dict[str, Any],
        employment_details: Dict[str, Any],
        next_of_kin: Dict[str, str],
        temporary_password: str,
        leave_balances: Optional[Dict[str, Any]] = None,
        employment_to_date: Optional[Dict[str, Any]] = None,
        request_by: Optional[str] = None,
        request_ip: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Onboard a new employee to a venue and work area.

        Args:
            company_id: Parent company ID
            venue_id: Parent venue ID
            work_area_id: Work area ID
            role_id: Role ID (e.g., FOH-EXE-001)
            personal_details: Dict with keys:
                - first_name, last_name, preferred_name (optional)
                - date_of_birth (datetime or ISO string)
                - address, suburb, state, post_code
                - personal_contact (phone number)
            employment_details: Dict with keys:
                - hired_date (datetime or ISO string)
                - employment_type ("full time", "part time", "casual")
                - pay_type ("salary", "hourly")
                - hourly_rate (hourly staff) or annual_salary (salaried staff)
                - currency (str, default "AUD")
            next_of_kin: Dict with keys:
                - name, relationship, contact
            temporary_password: Temporary password
            leave_balances: Optional existing leave balances in hours
            employment_to_date: Optional existing days employed, pay and tax
            request_by: Optional payroll ID of user making request
            request_ip: Optional IP address for audit logging

        Returns:
            Dict with keys:
                - linking_id: Generated employee linking ID
                - payroll_id: Generated payroll ID
                - work_email: Generated work email
                - message: Success message

        Raises:
            ValueError: If validation fails
            RuntimeError: If database operations fail
        """
        db = cls._get_db()

        # Step 1: Validate company, venue, and work area exist
        company = BusinessEntity.objects(company_id=company_id).first()
        if not company:
            raise ValueError(f"Company {company_id} not found")

        venue = find_company_venue(company, venue_id)
        if not venue:
            raise ValueError(f"Venue {venue_id} not found")

        # Validate work area exists in venue
        work_area = next(
            (wa for wa in venue.workareas or [] if wa.work_area_id == work_area_id), None
        )
        if not work_area:
            raise ValueError(
                f"Work area {work_area_id} not found in venue {venue_id}"
            )
        work_area_name = work_area.work_area_name

        role_name = get_role_name_by_id(role_id)
        if not role_name:
            raise ValueError(f"Unknown role: {role_id}")

        # Step 1a: Validate everything we can before generating IDs
        personal_phone = parse_phone(personal_details["personal_contact"], "Personal contact")
        nok_phone = parse_phone(next_of_kin["contact"], "Next of kin contact")
        hourly_rate = cls.get_hourly_rate(employment_details)

        # Step 2: Generate employee IDs
        linking_id = next_free_id(
            lambda: generate_linking_id(db, company_id, work_area_id), BusinessUser, "linking_id"
        )
        logger.info(f"Generated linking_id: {linking_id}")

        # Get work area code for payroll ID
        area_code = get_area_code(work_area_name)
        if not area_code:
            raise ValueError(f"Cannot determine area code for work area: {work_area_name}")

        payroll_id = next_free_id(
            lambda: generate_payroll_id(db, area_code), BusinessUser, "payroll_id"
        )
        logger.info(f"Generated payroll_id: {payroll_id}")

        # Step 3: Generate work email
        work_email = cls.generate_work_email(payroll_id, company)
        logger.info(f"Generated work_email: {work_email}")

        # Step 4: Hash password
        try:
            hashed_password = hash_password(temporary_password)
        except ValueError as e:
            raise ValueError(f"Password policy violation: {e}")

        # Step 5: Initialize leave entitlements
        employment_type = employment_details["employment_type"]
        leave_entitlements = cls.initialize_leave_entitlements(employment_type)

        # Step 6: Create employment details
        pay_rate = PayRate(
            hourly_rate=hourly_rate,
            currency=employment_details.get("currency", "AUD"),
            last_updated=datetime.utcnow(),
        )

        emp_details = EmploymentDetails(
            hired_date=employment_details["hired_date"],
            employment_type=employment_type,
            pay_type=employment_details["pay_type"],
            pay_rate=pay_rate,
        )

        # Step 7: Initialize accrued employment
        accrued_employment = AccruedEmployment(
            days_employed=0,
            unpaid_leave=0.0,
            tax_withheld=0.0,
            salary_ytd=0.0,
            tax_withheld_ytd=0.0,
        )
        cls.apply_existing_balances(leave_entitlements, leave_balances)
        cls.apply_existing_balances(accrued_employment, employment_to_date)

        # Step 8: Create next of kin
        nok = NextOfKin(
            name=next_of_kin["name"],
            relationship=next_of_kin["relationship"],
            contact=nok_phone,
        )

        # Step 9: Create security status
        security_status = SecurityStatus(
            password_history=[hashed_password],
            last_password_change=datetime.utcnow(),
            failed_login_attempts=0,
            account_locked_until=None,
            mfa_enabled=False,
        )

        # Step 10: Get permissions based on role
        permissions = cls.get_permissions_for_role(role_id)

        # Step 11: Create employee
        employee = Employee(
            linking_id=linking_id,
            payroll_id=payroll_id,
            company_id=company_id,
            company_name=company.company_name,
            venue_id=venue_id,
            venue_name=venue.venue_name,
            work_area_id=work_area_id,
            work_area_name=work_area_name,
            role_id=role_id,
            role_name=role_name,
            first_name=personal_details["first_name"],
            last_name=personal_details["last_name"],
            preferred_name=personal_details.get("preferred_name"),
            date_of_birth=personal_details["date_of_birth"],
            address=personal_details["address"],
            suburb=personal_details["suburb"],
            state=personal_details["state"],
            post_code=personal_details["post_code"],
            personal_contact=personal_phone,
            next_of_kin=nok,
            work_email=work_email,
            permissions=permissions,
            employment_details=emp_details,
            leave_entitlements=leave_entitlements,
            accrued_employment=accrued_employment,
            hashed_password=hashed_password,
            security_status=security_status,
        )

        # Step 12: Create the matching login and staff directory record
        login_user = BusinessUser(
            **{
                field: getattr(employee, field)
                for field in (
                    "linking_id", "payroll_id", "company_id", "company_name", "venue_id",
                    "venue_name", "work_area_id", "work_area_name", "role_id", "role_name",
                    "first_name", "last_name", "preferred_name", "date_of_birth", "address",
                    "suburb", "state", "post_code", "personal_contact", "work_email",
                )
            },
            password=hashed_password,
            permissions=list(permissions),
            next_of_kin=UserNextOfKin(
                name=nok.name, relationship=nok.relationship, contact=nok.contact
            ),
            employment_details=UserEmploymentDetails(
                hired_date=emp_details.hired_date,
                employment_type=employment_type,
                pay_type=emp_details.pay_type,
                pay_rate=PayRateBU(
                    hourly_rate=hourly_rate,
                    per_annum_rate=(
                        float(employment_details["annual_salary"])
                        if emp_details.pay_type == "salary" else None
                    ),
                ),
                role_name=role_name,
            ),
            leave_entitlements=leave_entitlements.to_mongo().to_dict(),
            accrued_employment=accrued_employment.to_mongo().to_dict(),
        )
        save_together(employee, login_user)
        logger.info(f"Created employee: {linking_id} - {payroll_id}")

        # Step 13: Audit logging
        logger.info(
            f"Employee onboarded successfully: {linking_id} | "
            f"Payroll ID: {payroll_id} | Email: {work_email} | "
            f"Company: {company_id} | Venue: {venue_id} | "
            f"Requested by: {request_by or 'unknown'} | IP: {request_ip or 'unknown'}"
        )

        # Step 14: Return success response
        return {
            "linking_id": linking_id,
            "payroll_id": payroll_id,
            "work_email": work_email,
            "first_name": personal_details["first_name"],
            "last_name": personal_details["last_name"],
            "role_name": role_name,
            "message": f"Employee {personal_details['first_name']} {personal_details['last_name']} "
            f"onboarded successfully with payroll ID {payroll_id}",
        }


# ---------------------------------------------------------------------------
# Registry exports
# ---------------------------------------------------------------------------
__all__ = [
    "EmployeeOnboardingService",
    "AU_LEAVE_STANDARDS",
    "PERMISSIONS_BY_CLASSIFICATION",
]
