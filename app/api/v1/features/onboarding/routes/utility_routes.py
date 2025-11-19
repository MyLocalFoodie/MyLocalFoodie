# ============================================================================
#    app/api/v1/features/onboarding/routes/utility_routes.py
#                 Onboarding Utility API Routes
# ============================================================================

"""
Onboarding Utility Routes

Provides utility endpoints for onboarding forms to fetch reference data
and generate IDs.

Endpoints:
- GET /api/v1/onboarding/roles - Get all role mappings (PUBLIC)
- GET /api/v1/onboarding/companies - Get companies for user (AUTH)
- GET /api/v1/onboarding/venues - Get venues for company (AUTH)
- GET /api/v1/onboarding/work-areas - Get work areas for venue (AUTH)
- POST /api/v1/onboarding/generate-employee-ids - Generate employee IDs (AUTH)
"""

import logging
from flask import request, jsonify, current_app, g
from ..bp import onboarding_bp
from app.utils.auth.decorators import require_auth
from app.utils.validation.mongodb_sanitization import sanitize_request_args, sanitize_request_json

logger = logging.getLogger(__name__)


# ============================================================================
# GET /roles - Public endpoint for role mappings
# ============================================================================

@onboarding_bp.route("/roles", methods=["GET"])
def get_roles():
    """
    Return all role mappings for employee onboarding form.

    This is a PUBLIC endpoint (no authentication required) as role mappings
    are standard reference data.

    Returns:
        200: List of role mappings
        500: Server error

    Response JSON:
        {
            "BOH": {
                "BOH-EMP-001": {
                    "role_name": "Line Cook",
                    "description": "Prepares food items"
                },
                ...
            },
            "FOH": {...},
            ...
        }
    """
    from app.utils.onboarding.onboarding_helper_utils import load_role_mappings

    try:
        logger.debug("Loading role mappings for onboarding form")
        role_mappings = load_role_mappings()

        if not role_mappings:
            logger.warning("Role mappings returned empty")
            return jsonify({"error": "No role mappings available"}), 500

        logger.debug(f"Loaded {len(role_mappings)} role categories")
        return jsonify(role_mappings), 200

    except Exception as e:
        logger.error(f"Error loading roles: {e}", exc_info=True)
        return jsonify({"error": "Failed to load roles"}), 500


# ============================================================================
# GET /companies - Get companies for authenticated user
# ============================================================================

@onboarding_bp.route("/companies", methods=["GET"])
@require_auth
@sanitize_request_args(["user_id"])
def get_companies():
    """
    Return companies accessible by the authenticated user.

    Requires authentication. In production, this should filter companies
    based on user permissions.

    Query Parameters:
        user_id (optional): User ID for filtering (future use)

    Returns:
        200: List of companies
        401: Unauthorized
        500: Server error

    Response JSON:
        [
            {
                "company_id": "CNY-0001",
                "company_name": "My Restaurant Group"
            },
            ...
        ]
    """
    from app.models.business_entities.companies_models import BusinessEntity

    try:
        current_user = g.current_user
        logger.debug(f"Fetching companies for user: {current_user.get('payroll_id', 'unknown')}")

        # Fetch all companies (in production, filter by user access)
        # TODO: Add user-based filtering when permissions system is implemented
        companies = BusinessEntity.objects.only('company_id', 'company_name').all()

        result = [{
            'company_id': c.company_id,
            'company_name': c.company_name
        } for c in companies]

        logger.debug(f"Found {len(result)} companies")
        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Error fetching companies: {e}", exc_info=True)
        return jsonify({"error": "Failed to fetch companies"}), 500


# ============================================================================
# GET /venues - Get venues for a company
# ============================================================================

@onboarding_bp.route("/venues", methods=["GET"])
@require_auth
@sanitize_request_args(["user_id", "company_id"])
def get_venues():
    """
    Return venues for a specified company.

    Requires authentication and company_id parameter.

    Query Parameters:
        company_id (required): Company ID to fetch venues for
        user_id (optional): User ID for audit logging

    Returns:
        200: List of venues
        400: Missing company_id
        401: Unauthorized
        500: Server error

    Response JSON:
        [
            {
                "venue_id": "VEN-0001-01",
                "venue_name": "Downtown Location"
            },
            ...
        ]
    """
    from app.models.business_entities.venues_models import Venue

    try:
        company_id = request.args.get('company_id')

        if not company_id:
            logger.warning("GET /venues called without company_id")
            return jsonify({"error": "company_id parameter is required"}), 400

        logger.debug(f"Fetching venues for company: {company_id}")

        # Fetch venues for the specified company
        venues = Venue.objects(company_id=company_id).only('venue_id', 'venue_name').all()

        result = [{
            'venue_id': v.venue_id,
            'venue_name': v.venue_name
        } for v in venues]

        logger.debug(f"Found {len(result)} venues for company {company_id}")
        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Error fetching venues: {e}", exc_info=True)
        return jsonify({"error": "Failed to fetch venues"}), 500


# ============================================================================
# GET /work-areas - Get work areas for a venue
# ============================================================================

@onboarding_bp.route("/work-areas", methods=["GET"])
@require_auth
@sanitize_request_args(["user_id", "venue_id"])
def get_work_areas():
    """
    Return work areas for a specified venue.

    Requires authentication and venue_id parameter.

    Query Parameters:
        venue_id (required): Venue ID to fetch work areas for
        user_id (optional): User ID for audit logging

    Returns:
        200: List of work areas
        400: Missing venue_id
        401: Unauthorized
        404: Venue not found
        500: Server error

    Response JSON:
        [
            {
                "work_area_id": "WAI-0001-0001",
                "name": "Kitchen"
            },
            ...
        ]
    """
    from app.models.business_entities.venues_models import Venue

    try:
        venue_id = request.args.get('venue_id')

        if not venue_id:
            logger.warning("GET /work-areas called without venue_id")
            return jsonify({"error": "venue_id parameter is required"}), 400

        logger.debug(f"Fetching work areas for venue: {venue_id}")

        # Fetch the venue with its work areas
        venue = Venue.objects(venue_id=venue_id).first()

        if not venue:
            logger.warning(f"Venue not found: {venue_id}")
            return jsonify({"error": "Venue not found"}), 404

        # Extract work areas from venue
        work_areas = [{
            'work_area_id': wa.work_area_id,
            'name': wa.name
        } for wa in (venue.workareas or [])]

        logger.debug(f"Found {len(work_areas)} work areas for venue {venue_id}")
        return jsonify(work_areas), 200

    except Exception as e:
        logger.error(f"Error fetching work areas: {e}", exc_info=True)
        return jsonify({"error": "Failed to fetch work areas"}), 500


# ============================================================================
# POST /generate-employee-ids - Generate linking_id and payroll_id
# ============================================================================

@onboarding_bp.route("/generate-employee-ids", methods=["POST"])
@require_auth
@sanitize_request_json(required=True)
def generate_employee_ids():
    """
    Generate linking_id and payroll_id for employee preview.

    This endpoint generates the employee IDs that will be used when the
    employee is actually created. Used for form preview functionality.

    Requires authentication.

    Request JSON:
        {
            "company_id": "CNY-0001",
            "work_area_id": "WAI-0001-0001",
            "work_area_name": "Kitchen"
        }

    Returns:
        200: Generated IDs
        400: Missing required fields or invalid work area
        401: Unauthorized
        500: Server error

    Response JSON:
        {
            "linking_id": "CNY-0001-0001",
            "payroll_id": "KIT-0001"
        }
    """
    from app.utils.business_entities.id_generators import generate_linking_id, generate_payroll_id
    from app.models.business_entities.workAreas_models import get_area_code

    try:
        data = request.json
        company_id = data.get('company_id')
        work_area_id = data.get('work_area_id')
        work_area_name = data.get('work_area_name')

        # Validate required fields
        if not all([company_id, work_area_id, work_area_name]):
            missing = []
            if not company_id: missing.append('company_id')
            if not work_area_id: missing.append('work_area_id')
            if not work_area_name: missing.append('work_area_name')

            logger.warning(f"POST /generate-employee-ids missing fields: {', '.join(missing)}")
            return jsonify({
                "error": f"Missing required fields: {', '.join(missing)}"
            }), 400

        logger.debug(f"Generating IDs for company={company_id}, work_area={work_area_id}")

        # Get database connection
        db = current_app.mongo.db if hasattr(current_app, 'mongo') else current_app.config.get("MONGO_DB")

        if not db:
            logger.error("Database connection not available")
            return jsonify({"error": "Database not available"}), 500

        # Generate linking_id
        linking_id = generate_linking_id(db, company_id, work_area_id)

        # Get area code from work area name
        area_code = get_area_code(work_area_name)

        if not area_code:
            logger.warning(f"Cannot determine area code for work area: {work_area_name}")
            return jsonify({
                "error": f"Cannot determine area code for work area: {work_area_name}"
            }), 400

        # Generate payroll_id
        payroll_id = generate_payroll_id(db, area_code)

        logger.info(f"Generated IDs - linking_id={linking_id}, payroll_id={payroll_id}")

        return jsonify({
            "linking_id": linking_id,
            "payroll_id": payroll_id
        }), 200

    except Exception as e:
        logger.error(f"Error generating employee IDs: {e}", exc_info=True)
        return jsonify({"error": "Failed to generate IDs"}), 500


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    "get_roles",
    "get_companies",
    "get_venues",
    "get_work_areas",
    "generate_employee_ids",
]
