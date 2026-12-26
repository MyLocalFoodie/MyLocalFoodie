# ============================================================================
#     app/api/v1/features/onboarding/services/company_onboarding_service.py
#              Production-ready company onboarding service
# ============================================================================

"""
Company Onboarding Service

Handles company registration and admin user creation for the onboarding system.

Features:
- ACN (Australian Company Number) validation with checksum
- Atomic company ID generation
- Admin user creation with Executive permissions
- JWT token generation for immediate login
- Comprehensive audit trails
- Zero breaking changes to existing code

Security:
- Password hashing with BCrypt
- Input sanitization
- Atomic operations to prevent race conditions
- Complete audit logging
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from flask import current_app

# Import models
from app.models.business_entities.companies_models import BusinessEntity
from app.models.business_entities.venues_models import Venue
from app.models.business_entities.base_models import ContactInfo
from app.models.business_entities.locations_models import HeadOffice, VenueLocation
from app.models.business_entities.workAreas_models import WorkArea, get_area_code
from app.models.users.business_users_models import BusinessUser

# Import utilities
from app.utils.business_entities.id_generators import (
    generate_company_id,
    generate_venue_id,
    generate_work_area_id,
    generate_linking_id,
    generate_payroll_id,
)
from app.utils.auth.auth_utils import hash_password, generate_token
from app.utils.validation.input_validators import (
    validate_email,
    ValidationError as InputValidationError,
)
from app.utils.onboarding.acn_validator_helper_utils import validate_acn

from .common import next_free_id, parse_phone, save_together

logger = logging.getLogger(__name__)

# The company's first user runs everything, so they get the top access tier.
ADMIN_ROLE_ID = "ADM-EXE-001"
ADMIN_ROLE_NAME = "Executive Administrator"
ADMIN_WORK_AREA = "Administration"
NO_LEAVE = {
    f"{kind}_{state}": 0
    for kind in ("holiday", "sick", "carers", "bereavement")
    for state in ("accrued", "taken")
} | {"maternity_entitlement": 0, "maternity_taken": 0, "unpaid_leave_taken": 0}
NO_EARNINGS = {
    "days_employed": 0, "unpaid_leave": 0, "tax_withheld": 0,
    "salary_ytd": 0, "tax_withheld_ytd": 0,
}


# ---------------------------------------------------------------------------
# ACN Normalization (utility function)
# ---------------------------------------------------------------------------


def normalize_acn(acn: str) -> str:
    """
    Normalize ACN to standard format: XXX XXX XXX.

    Args:
        acn: ACN string (with or without spaces)

    Returns:
        str: Normalized ACN in format "XXX XXX XXX"

    Raises:
        ValueError: If ACN is invalid
    """
    if not acn:
        raise ValueError("ACN is required")

    clean_acn = acn.replace(" ", "")

    if len(clean_acn) != 9 or not clean_acn.isdigit():
        raise ValueError("ACN must be 9 digits (numbers only)")

    return f"{clean_acn[:3]} {clean_acn[3:6]} {clean_acn[6:9]}"


# ---------------------------------------------------------------------------
# Company Onboarding Service
# ---------------------------------------------------------------------------

class CompanyOnboardingService:
    """
    Service for onboarding new companies to the system.

    Handles:
    - ACN validation
    - Company creation with unique ID generation
    - Admin user creation with Executive role
    - Head office venue creation
    - JWT token generation for immediate login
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
    def onboard_company(
        cls,
        company_name: str,
        director_name: str,
        acn: str,
        head_office_address: Dict[str, str],
        admin_user: Dict[str, Any],
        request_ip: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Onboard a new company with admin user and head office.

        Args:
            company_name: Company name (2-100 chars)
            director_name: Director's full name (2-100 chars)
            acn: Australian Company Number (9 digits)
            head_office_address: Head office address dict with keys:
                - address: Street address
                - suburb: Suburb
                - state: State (AU states only)
                - post_code: Postcode (4 digits)
                - contact: Optional {phone, email}; defaults to the admin's
            admin_user: Admin user details dict with keys:
                - first_name: First name
                - last_name: Last name
                - email: Email address
                - phone: Australian phone number
                - password: Password (12+ chars, strong policy)
            request_ip: Optional IP address for audit logging

        Returns:
            Dict with keys:
                - company_id: Generated company ID (CNY-XXXX)
                - company_name: Company name
                - admin_user_id: Company-level admin ID (CNY-XXXX-XXXX)
                - admin_payroll_id: Payroll ID the admin signs in with
                - admin_linking_id: Employee linking ID, used as venue manager ID
                - admin_email: Admin email
                - jwt_token: JWT token for immediate login
                - venue_id: Head office venue ID
                - message: Success message

        Raises:
            ValueError: If validation fails or ACN already exists
            RuntimeError: If database operations fail
        """
        db = cls._get_db()

        # Step 1: Validate and normalize ACN
        try:
            normalized_acn = normalize_acn(acn)
        except ValueError as e:
            logger.warning(f"ACN normalization failed: {e}")
            raise

        if not validate_acn(normalized_acn):
            raise ValueError(f"Invalid ACN checksum: {acn}")

        # Step 2: Check for duplicate ACN
        existing = BusinessEntity.objects(ACN=normalized_acn).first()
        if existing:
            raise ValueError(f"Company with ACN {normalized_acn} already exists")

        # Step 3: Validate contact details and password before creating anything
        admin_phone = parse_phone(admin_user["phone"], "Administrator phone")
        try:
            admin_email = validate_email(admin_user["email"])
            contact = head_office_address.get("contact") or {}
            office_email = validate_email(contact.get("email") or admin_email)
        except InputValidationError as e:
            raise ValueError(str(e)) from e
        office_phone = parse_phone(contact.get("phone") or admin_phone, "Head office phone")
        if BusinessUser.objects(work_email__iexact=admin_email).first():
            raise ValueError("An account with this administrator email already exists")
        try:
            hashed_password = hash_password(admin_user["password"])
        except ValueError as e:
            raise ValueError(f"Password policy violation: {e}") from e

        # Step 4: Generate IDs
        company_id = next_free_id(lambda: generate_company_id(db), BusinessEntity, "company_id")
        admin_user_id = f"{company_id}-0001"
        venue_id = next_free_id(lambda: generate_venue_id(db, company_id), Venue, "venue_id")
        work_area_id = next_free_id(
            lambda: generate_work_area_id(db, venue_id), Venue, "workareas__work_area_id"
        )
        linking_id = next_free_id(
            lambda: generate_linking_id(db, company_id, work_area_id), BusinessUser, "linking_id"
        )
        area_code = get_area_code(ADMIN_WORK_AREA)
        payroll_id = next_free_id(
            lambda: generate_payroll_id(db, area_code), BusinessUser, "payroll_id"
        )

        # Step 5: Build the head office venue, company and admin user
        address = {k: head_office_address[k] for k in ("address", "suburb", "state", "post_code")}
        venue_name = f"{company_name} - Head Office"
        head_office_venue = Venue(
            venue_id=venue_id,
            venue_name=venue_name,
            venue_manager_id=linking_id,
            venue_manager_name=f"{admin_user['first_name']} {admin_user['last_name']}",
            location=VenueLocation(**address),
            workareas=[WorkArea(work_area_id=work_area_id, work_area_name=ADMIN_WORK_AREA)],
        )
        company = BusinessEntity(
            company_id=company_id,
            company_name=company_name,
            director_name=director_name,
            ACN=normalized_acn,
            admin_user_id=admin_user_id,
            head_office=HeadOffice(
                **address, contact=ContactInfo(phone=office_phone, email=office_email)
            ),
            venues=[head_office_venue],
        )
        admin_business_user = BusinessUser(
            linking_id=linking_id,
            payroll_id=payroll_id,
            company_id=company_id,
            company_name=company_name,
            venue_id=venue_id,
            venue_name=venue_name,
            work_area_id=work_area_id,
            work_area_name=ADMIN_WORK_AREA,
            role_id=ADMIN_ROLE_ID,
            role_name=ADMIN_ROLE_NAME,
            first_name=admin_user["first_name"],
            last_name=admin_user["last_name"],
            **address,
            work_email=admin_email,
            personal_contact=admin_phone,
            password=hashed_password,
            leave_entitlements=dict(NO_LEAVE),
            accrued_employment=dict(NO_EARNINGS),
            permissions=[
                "manage_company",
                "create_locations",
                "onboard_new_hire",
                "manage_payroll",
                "view_all_data",
                "edit_all_data",
                "delete_records",
                "manage_permissions",
            ],
        )
        save_together(head_office_venue, company, admin_business_user)

        # Step 6: Generate a token so the form can add venues straight away
        jwt_token = generate_token(admin_business_user.to_dict())

        # Step 7: Audit logging
        logger.info(
            f"Company onboarded successfully: {company_id} | "
            f"Admin: {payroll_id} | IP: {request_ip or 'unknown'}"
        )

        # Step 8: Return success response
        return {
            "company_id": company_id,
            "company_name": company_name,
            "admin_user_id": admin_user_id,
            "admin_payroll_id": payroll_id,
            "admin_linking_id": linking_id,
            "admin_email": admin_email,
            "jwt_token": jwt_token,
            "venue_id": venue_id,
            "message": f"Company {company_name} onboarded successfully with admin user {payroll_id}",
        }


# ---------------------------------------------------------------------------
# Registry exports
# ---------------------------------------------------------------------------
__all__ = [
    "CompanyOnboardingService",
    "validate_acn",
    "normalize_acn",
]
