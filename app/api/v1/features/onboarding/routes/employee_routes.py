# ============================================================================
#    app/api/v1/features/onboarding/routes/employee_routes.py
#                 Employee onboarding API routes
# ============================================================================

"""
Employee Onboarding Routes

Handles employee creation with full employment details.

Endpoints:
- POST /api/v1/onboarding/employee - Onboard new employee

Authorization: Requires Senior Management or Executive role
"""

import logging
from datetime import datetime
from flask import request, jsonify, g
from ..bp import onboarding_bp
from ..services import EmployeeOnboardingService
from ..services.common import (
    NotAllowedError,
    get_company_manager,
    handle_onboarding_errors,
    raw_password,
    require_fields,
    require_same_company,
)
from app.services.staff_directory.directory_services import get_role_tier
from app.utils.auth.decorators import require_auth
from app.utils.validation.mongodb_sanitization import sanitize_request_json

logger = logging.getLogger(__name__)


def _parse_date(value, label: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a valid date") from None


@onboarding_bp.route("/employee", methods=["POST"])
@require_auth
@handle_onboarding_errors
@sanitize_request_json(required=True)
def onboard_employee():
    """
    Onboard a new employee to a venue and work area.

    Requires authentication and Senior/Executive Management role.

    Request JSON:
        {
            "company_id": "CNY-0001",
            "venue_id": "VEN-0001-01",
            "work_area_id": "WAI-0001-0001",
            "role_id": "BOH-EMP-201",
            "personal": {
                "first_name": "string",
                "last_name": "string",
                "preferred_name": "string" (optional),
                "date_of_birth": "YYYY-MM-DD",
                "address": "string",
                "suburb": "string",
                "state": "string",
                "post_code": "string",
                "personal_contact": "string"
            },
            "employment": {
                "hired_date": "YYYY-MM-DD",
                "employment_type": "full time|part time|casual",
                "pay_type": "salary|hourly",
                "hourly_rate": float (hourly staff),
                "annual_salary": float (salaried staff),
                "currency": "AUD" (optional)
            },
            "next_of_kin": {
                "name": "string",
                "relationship": "string",
                "contact": "string"
            },
            "leave_balances": {"holiday_accrued": hours, ...} (optional),
            "employment_to_date": {"days_employed": int, ...} (optional),
            "temporary_password": "string" (12+ chars)
        }

    Returns:
        200: Employee onboarded successfully
        400: Validation error
        403: Unauthorized
        500: Server error
    """
    data = request.get_json()
    manager = get_company_manager(g.user)
    require_fields(data, (
        "company_id", "venue_id", "work_area_id", "role_id",
        "personal", "employment", "next_of_kin", "temporary_password",
    ))
    require_same_company(manager, data["company_id"])
    require_fields(data["personal"], (
        "first_name", "last_name", "date_of_birth", "address",
        "suburb", "state", "post_code", "personal_contact",
    ), "personal")
    require_fields(data["employment"], ("hired_date", "employment_type", "pay_type"), "employment")
    require_fields(data["next_of_kin"], ("name", "relationship", "contact"), "next of kin")
    if (
        get_role_tier(data["role_id"]) == "Executive Management"
        and get_role_tier(manager.role_id) != "Executive Management"
    ):
        raise NotAllowedError("Only executive management can add executive staff")

    result = EmployeeOnboardingService.onboard_employee(
        company_id=data["company_id"],
        venue_id=data["venue_id"],
        work_area_id=data["work_area_id"],
        role_id=data["role_id"],
        personal_details={
            **data["personal"],
            "date_of_birth": _parse_date(data["personal"]["date_of_birth"], "Date of birth"),
        },
        employment_details={
            **data["employment"],
            "hired_date": _parse_date(data["employment"]["hired_date"], "Hired date"),
        },
        next_of_kin=data["next_of_kin"],
        temporary_password=raw_password("temporary_password"),
        leave_balances=data.get("leave_balances"),
        employment_to_date=data.get("employment_to_date"),
        request_by=manager.payroll_id,
        request_ip=request.remote_addr,
    )
    return jsonify(result), 200
