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
from datetime import datetime

from flask import request, jsonify
from ..bp import onboarding_bp
from ..services import CompanyOnboardingService, validate_acn, normalize_acn
from app.utils.validation.mongodb_sanitization import sanitize_request_json

logger = logging.getLogger(__name__)


@onboarding_bp.route("/company", methods=["POST"])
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
                "post_code": "string" (4 digits)
            },
            "admin_user": {
                "first_name": "string",
                "last_name": "string",
                "email": "email",
                "phone": "string" (E.164 format),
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
            "admin_email": "admin@email.com",
            "jwt_token": "eyJ...",
            "venue_id": "VEN-0001-01",
            "message": "Company onboarded successfully"
        }
    """
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ["company_name", "director_name", "acn", "head_office", "admin_user"]
        missing = [f for f in required_fields if f not in data]
        if missing:
            return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

        # Validate head office
        required_ho_fields = ["address", "suburb", "state", "post_code"]
        missing_ho = [f for f in required_ho_fields if f not in data.get("head_office", {})]
        if missing_ho:
            return jsonify({"error": f"Missing head office fields: {', '.join(missing_ho)}"}), 400

        # Validate admin user
        required_admin_fields = ["first_name", "last_name", "email", "phone", "password"]
        missing_admin = [f for f in required_admin_fields if f not in data.get("admin_user", {})]
        if missing_admin:
            return jsonify({"error": f"Missing admin user fields: {', '.join(missing_admin)}"}), 400

        # Get request IP for audit
        request_ip = request.remote_addr

        # Call service
        result = CompanyOnboardingService.onboard_company(
            company_name=data["company_name"],
            director_name=data["director_name"],
            acn=data["acn"],
            head_office_address=data["head_office"],
            admin_user=data["admin_user"],
            request_ip=request_ip,
        )

        return jsonify(result), 200

    except ValueError as e:
        logger.warning(f"Validation error in company registration: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Error in company registration: {e}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500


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
