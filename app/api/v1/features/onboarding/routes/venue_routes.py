# ============================================================================
#      app/api/v1/features/onboarding/routes/venue_routes.py
#                   Venue onboarding API routes
# ============================================================================

"""
Venue Onboarding Routes

Handles venue creation for existing companies.

Endpoints:
- POST /api/v1/onboarding/venue - Add venue to company

Authorization: Requires Senior Management or Executive role
"""

import logging
from flask import request, jsonify, g
from ..bp import onboarding_bp
from ..services import VenueOnboardingService
from ..services.common import (
    get_company_manager,
    handle_onboarding_errors,
    require_fields,
    require_same_company,
)
from app.utils.auth.decorators import require_auth
from app.utils.validation.mongodb_sanitization import sanitize_request_json

logger = logging.getLogger(__name__)


@onboarding_bp.route("/venue", methods=["POST"])
@require_auth
@handle_onboarding_errors
@sanitize_request_json(required=True)
def add_venue():
    """
    Add a new venue to an existing company.

    Requires authentication and Senior/Executive Management role.

    Request JSON:
        {
            "company_id": "CNY-0001",
            "venue_name": "string",
            "location": {
                "address": "string",
                "suburb": "string",
                "state": "string",
                "post_code": "string"
            },
            "work_areas": [
                {"name": "Kitchen"},
                {"name": "Bar"}
            ],
            "venue_manager_id": "EMP-0001-0001-000001"
        }

    Returns:
        200: Venue created successfully
        400: Validation error
        403: Unauthorized
        500: Server error
    """
    data = request.get_json()
    manager = get_company_manager(g.user)
    require_fields(data, ("company_id", "venue_name", "location", "work_areas", "venue_manager_id"))
    require_same_company(manager, data["company_id"])
    require_fields(data["location"], ("address", "suburb", "state", "post_code"), "location")

    result = VenueOnboardingService.onboard_venue(
        company_id=data["company_id"],
        venue_name=data["venue_name"],
        location_address=data["location"],
        work_areas=data["work_areas"],
        venue_manager_id=data["venue_manager_id"],
        request_by=manager.payroll_id,
        request_ip=request.remote_addr,
    )
    return jsonify(result), 200
