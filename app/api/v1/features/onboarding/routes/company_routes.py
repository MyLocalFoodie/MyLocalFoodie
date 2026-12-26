# ============================================================================
#    app/api/v1/features/onboarding/routes/company_routes.py
#           Company onboarding API routes
# ============================================================================

"""
Company Onboarding Routes

Handles company registration and admin user creation.

Endpoints:
- POST /api/v1/onboarding/company - Register new company
"""

import logging

from flask import request, jsonify
from ..bp import onboarding_bp
from ..services import CompanyOnboardingService, validate_acn, normalize_acn
from ..services.common import handle_onboarding_errors, raw_password, require_fields
from app.utils.validation.mongodb_sanitization import sanitize_request_json

logger = logging.getLogger(__name__)


@onboarding_bp.route("/company", methods=["POST"])
@handle_onboarding_errors
@sanitize_request_json(required=True)
def register_company():
    """
    Register a new company with admin user.

    Request JSON:
        {
            "company_name": "string" (2-100 chars),
            "director_name": "string" (2-100 chars),
            "acn": "string" (9 digits, format: "XXX XXX XXX"),
            "head_office": {
                "address": "string",
                "suburb": "string",
                "state": "string",
                "post_code": "string" (4 digits),
                "contact": {"phone": "string", "email": "email"} (optional)
            },
            "admin_user": {
                "first_name": "string",
                "last_name": "string",
                "email": "email",
                "phone": "string" (Australian number),
                "password": "string" (12+ chars)
            }
        }

    Returns:
        200: Company registered successfully
        400: Validation error
        409: Company with ACN already exists
        500: Server error

    Response JSON:
        {
            "company_id": "CNY-0001",
            "company_name": "Company Name",
            "admin_user_id": "CNY-0001-0001",
            "admin_payroll_id": "DA-000001",
            "admin_linking_id": "EMP-0001-0001-000001",
            "admin_email": "admin@email.com",
            "jwt_token": "eyJ...",
            "venue_id": "VEN-0001-01",
            "message": "Company onboarded successfully"
        }
    """
    data = request.get_json()
    require_fields(data, ("company_name", "director_name", "acn", "head_office", "admin_user"))
    require_fields(data["head_office"], ("address", "suburb", "state", "post_code"), "head office")
    require_fields(
        data["admin_user"], ("first_name", "last_name", "email", "phone", "password"), "admin user"
    )

    result = CompanyOnboardingService.onboard_company(
        company_name=data["company_name"],
        director_name=data["director_name"],
        acn=str(data["acn"]),
        head_office_address=data["head_office"],
        admin_user={**data["admin_user"], "password": raw_password("admin_user", "password")},
        request_ip=request.remote_addr,
    )
    return jsonify(result), 200


@onboarding_bp.route("/company/validate-acn", methods=["POST"])
@sanitize_request_json(required=True)
def validate_acn_endpoint():
    """
    Validate an ACN (Australian Company Number).

    Request JSON:
        {
            "acn": "string" (9 digits, with or without spaces)
        }

    Returns:
        200: ACN validation result
        400: Missing ACN
        500: Server error

    Response JSON:
        {
            "valid": true/false,
            "normalized": "XXX XXX XXX" (if valid),
            "message": "Validation message"
        }
    """
    try:
        data = request.get_json()

        if "acn" not in data:
            return jsonify({"error": "ACN is required"}), 400

        acn = data["acn"]

        try:
            normalized = normalize_acn(acn)
            is_valid = validate_acn(normalized)

            if is_valid:
                return jsonify({
                    "valid": True,
                    "normalized": normalized,
                    "message": "ACN is valid"
                }), 200
            else:
                return jsonify({
                    "valid": False,
                    "message": "Invalid ACN checksum"
                }), 200

        except ValueError as e:
            return jsonify({
                "valid": False,
                "message": str(e)
            }), 200

    except Exception as e:
        logger.error(f"Error in ACN validation: {e}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500
