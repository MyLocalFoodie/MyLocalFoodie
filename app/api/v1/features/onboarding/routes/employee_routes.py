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
from app.utils.auth.decorators import require_auth
from app.utils.validation.mongodb_sanitization import sanitize_request_json

logger = logging.getLogger(__name__)


@onboarding_bp.route("/employee", methods=["POST"])
@require_auth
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
            "work_area_name": "Kitchen",
            "role_id": "BOH-EMP-001",
            "role_name": "Line Cook",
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
                "hourly_rate": float,
                "currency": "AUD" (optional)
            },
            "next_of_kin": {
                "name": "string",
                "relationship": "string",
                "contact": "string"
            },
            "temporary_password": "string" (12+ chars)
        }

    Returns:
        200: Employee onboarded successfully
        400: Validation error
        403: Unauthorized
        500: Server error
    """
    try:
        data = request.get_json()
        current_user = g.current_user

        # Validate required fields
        required = [
            "company_id", "venue_id", "work_area_id", "work_area_name",
            "role_id", "role_name", "personal", "employment",
            "next_of_kin", "temporary_password"
        ]
        missing = [f for f in required if f not in data]
        if missing:
            return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

        # Parse dates
        personal = dict(data["personal"])
        employment = dict(data["employment"])

        # Convert date strings to datetime objects
        if isinstance(personal.get("date_of_birth"), str):
            personal["date_of_birth"] = datetime.fromisoformat(
                personal["date_of_birth"]
            )

        if isinstance(employment.get("hired_date"), str):
            employment["hired_date"] = datetime.fromisoformat(
                employment["hired_date"]
            )

        # Get request metadata
        request_by = current_user.get("payroll_id")
        request_ip = request.remote_addr

        # Call service
        result = EmployeeOnboardingService.onboard_employee(
            company_id=data["company_id"],
            venue_id=data["venue_id"],
            work_area_id=data["work_area_id"],
            work_area_name=data["work_area_name"],
            role_id=data["role_id"],
            role_name=data["role_name"],
            personal_details=personal,
            employment_details=employment,
            next_of_kin=data["next_of_kin"],
            temporary_password=data["temporary_password"],
            request_by=request_by,
            request_ip=request_ip,
        )

        return jsonify(result), 200

    except ValueError as e:
        logger.warning(f"Validation error in employee onboarding: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Error in employee onboarding: {e}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500
