# -*- coding: utf-8 -*-
# ============================================================================
#                  app/routes/allergens/allergen_routes.py
#              Allergen Routes - Allergen Search & Management API
# ============================================================================
"""
Allergen application routes for allergen search API.

This module provides:
- Allergen search API endpoint (/api/allergens)
- Auto-discovered and registered by app.registries.routes.routes_registry

Route Structure:
    GET  /api/allergens    -> Allergen search API with filters
"""
import logging
import math
import re

from flask import Blueprint, request, jsonify, current_app

from app.utils.validation.mongodb_sanitization import sanitize_request_args

# ============================================================================
# Blueprint Metadata (for routes registry auto-discovery)
# ============================================================================

__bpname__ = "allergens"
__bpprefix__ = None  # Routes use explicit /api/allergens path
__bptag__ = "allergens"
__bpdescription__ = "Allergen routes - search API with severity and symptom filters"
__version__ = "1.0.0"

# ============================================================================
# Logger
# ============================================================================

logger = logging.getLogger(__name__)

# ============================================================================
# Blueprint Definition
# ============================================================================

allergen_bp = Blueprint(
    'allergens',
    __name__,
    url_prefix=None
)


# ============================================================================
# Internal helpers
# ============================================================================

def _get_collection():
    """Return the allergens PyMongo collection via current_app.mongo.db."""
    mongo_mgr = getattr(current_app, "mongo", None)
    if mongo_mgr is not None:
        db = getattr(mongo_mgr, "db", None)
        if db is not None:
            return db["allergens"]
    try:
        from app.config.mongo.mongoDB_config import get_database
        return get_database()["allergens"]
    except Exception as exc:
        logger.error("Failed to acquire database handle: %s", exc, exc_info=True)
        raise


def _safe_regex_contains(user_text: str) -> dict:
    """Build a safe case-insensitive contains regex filter (escapes user input)."""
    pattern = re.escape(user_text)
    return {"$regex": f".*{pattern}.*", "$options": "i"}


# ============================================================================
# Routes
# ============================================================================

@allergen_bp.route('/api/allergens', methods=['GET'])
@sanitize_request_args(['search_query', 'severity_filter', 'symptom', 'page', 'per_page'])
def get_allergens():
    """
    Fetch allergens from the database based on search parameters.

    Query Parameters:
        search_query: str    - fuzzy match on allergen ingredient names.
        severity_filter: str - filter by severity level (case-sensitive).
        symptom: str         - fuzzy match on symptom descriptions.
        page: int            - page number (default 1)
        per_page: int        - results per page (default 20, max 100)

    Response:
        {
          "items": [...],
          "page": 1,
          "per_page": 20,
          "pages": 5,
          "total": 84
        }
    """
    search_query = (request.args.get('search_query') or '').strip()
    severity_filter = (request.args.get('severity_filter') or request.args.get('severity') or '').strip()
    symptom_filter = (request.args.get('symptom') or '').strip()

    try:
        page = max(1, int(request.args.get('page', 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = min(100, max(1, int(request.args.get('per_page', 20))))
    except (TypeError, ValueError):
        per_page = 20

    try:
        coll = _get_collection()

        query_filters = []

        if search_query:
            query_filters.append({
                "ingredient": _safe_regex_contains(search_query)
            })

        if severity_filter:
            query_filters.append({
                "severity": severity_filter
            })

        if symptom_filter:
            query_filters.append({
                "symptoms": _safe_regex_contains(symptom_filter)
            })

        mongo_query = {"$and": query_filters} if query_filters else {}

        total = coll.count_documents(mongo_query)
        cursor = (
            coll.find(mongo_query)
            .sort("ingredient", 1)
            .skip((page - 1) * per_page)
            .limit(per_page)
        )

        allergens_list = []
        for allergen in cursor:
            allergen['_id'] = str(allergen['_id'])
            allergen['img_url'] = allergen.get('img_url') or '/static/img/ingredients_icon.png'
            allergens_list.append(allergen)

        pages = math.ceil(total / per_page) if per_page else 1

        return jsonify({
            "items": allergens_list,
            "page": page,
            "per_page": per_page,
            "pages": pages,
            "total": total,
        })

    except Exception as exc:
        logger.error("Allergen route search failed: %s", exc, exc_info=True)
        return jsonify({"error": "Failed to fetch allergens"}), 500


# ============================================================================
# Blueprint Export (for routes registry auto-discovery)
# ============================================================================

def get_blueprint() -> Blueprint:
    """
    Get the allergen blueprint for routes registry auto-registration.

    This function is called by app.registries.routes.routes_registry
    during auto-discovery to obtain the blueprint instance.

    Returns:
        Flask Blueprint instance configured with allergen routes
    """
    return allergen_bp


# ============================================================================
# Optional Post-Registration Hook
# ============================================================================

def register_blueprint(app):
    """
    Optional hook called after blueprint registration.

    This function is invoked by the routes registry after successfully
    registering the blueprint. Use for additional setup if needed.

    Args:
        app: Flask application instance
    """
    logger.info(f"Allergen routes registered: /api/allergens (search)")


# ============================================================================
# Exports
# ============================================================================

__all__ = ['allergen_bp', 'get_blueprint', 'register_blueprint']