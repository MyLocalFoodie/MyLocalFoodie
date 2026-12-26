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
- GET /api/v1/onboarding/managers - Get possible venue managers (AUTH)
- POST /api/v1/onboarding/generate-employee-ids - Generate employee IDs (AUTH)
"""

import logging
from flask import request, jsonify, current_app, g
from ..bp import onboarding_bp
from ..services.common import (
    NotAllowedError,
    find_company_venue,
    get_company_manager,
    handle_onboarding_errors,
    require_same_company,
)
from ..services.venue_onboarding_service import VENUE_MANAGER_ROLES
from app.utils.auth.decorators import require_auth
from app.utils.validation.mongodb_sanitization import sanitize_request_args, sanitize_request_json

logger = logging.getLogger(__name__)


def _own_company(company_id):
    """Return the signed-in manager and their company, refusing any other company."""
    from app.models.business_entities.companies_models import BusinessEntity

    if not company_id:
        raise ValueError("company_id parameter is required")
    manager = get_company_manager(g.user)
    require_same_company(manager, company_id)
    company = BusinessEntity.objects(company_id=company_id).first()
    if not company:
        raise ValueError("Company not found")
    return manager, company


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
            "boh_roles": {
                "Employee": [{"role": "Commis Chef", "role_id": "BOH-EMP-201"}, ...],
                ...
            },
            "foh_roles": {...},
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
@handle_onboarding_errors
@sanitize_request_args(["user_id"])
def get_companies():
    """
    Return the signed-in user's own company.

    Requires senior or executive management.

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

    manager = get_company_manager(g.user)
    companies = BusinessEntity.objects(company_id=manager.company_id)
    return jsonify([
        {"company_id": c.company_id, "company_name": c.company_name} for c in companies
    ]), 200


# ============================================================================
# GET /venues - Get venues for a company
# ============================================================================

@onboarding_bp.route("/venues", methods=["GET"])
@require_auth
@handle_onboarding_errors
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
    _, company = _own_company(request.args.get("company_id"))
    return jsonify([
        {"venue_id": v.venue_id, "venue_name": v.venue_name}
        for v in (company.venues or [])
    ]), 200


# ============================================================================
# GET /work-areas - Get work areas for a venue
# ============================================================================

@onboarding_bp.route("/work-areas", methods=["GET"])
@require_auth
@handle_onboarding_errors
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
                "work_area_name": "Kitchen"
            },
            ...
        ]
    """
    venue_id = request.args.get("venue_id")
    if not venue_id:
        return jsonify({"error": "venue_id parameter is required"}), 400

    manager = get_company_manager(g.user)
    _, company = _own_company(manager.company_id)
    venue = find_company_venue(company, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found"}), 404

    return jsonify([
        {"work_area_id": wa.work_area_id, "work_area_name": wa.work_area_name}
        for wa in (venue.workareas or [])
    ]), 200


# ============================================================================
# GET /managers - People who can manage a new venue
# ============================================================================

@onboarding_bp.route("/managers", methods=["GET"])
@require_auth
@handle_onboarding_errors
def get_managers():
    """
    Return the staff in the user's company who can be set as a venue manager.

    Response JSON:
        [{"linking_id": "EMP-0001-0001-000001", "name": "Ann Lee", "role_name": "..."}, ...]
    """
    from app.models.users.business_users_models import BusinessUser

    manager = get_company_manager(g.user)
    staff = BusinessUser.objects(
        company_id=manager.company_id, status__ne="inactive", role_id=VENUE_MANAGER_ROLES
    )
    return jsonify([
        {
            "linking_id": u.linking_id,
            "name": f"{u.first_name} {u.last_name}",
            "role_name": u.role_name,
        }
        for u in staff
    ]), 200


# ============================================================================
# POST /generate-employee-ids - Generate linking_id and payroll_id
# ============================================================================

@onboarding_bp.route("/generate-employee-ids", methods=["POST"])
@require_auth
@handle_onboarding_errors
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
            "linking_id": "EMP-0001-0001-000001",
            "payroll_id": "DK-000001"
        }
    """
    from app.utils.business_entities.id_generators import generate_linking_id, generate_payroll_id
    from app.models.business_entities.workAreas_models import get_area_code

    try:
        data = request.json
        company_id = data.get('company_id')
        work_area_id = data.get('work_area_id')
        work_area_name = data.get('work_area_name')

        require_same_company(get_company_manager(g.user), company_id)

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

        if db is None:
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

    except NotAllowedError:
        raise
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
    "get_managers",
    "generate_employee_ids",
]
