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
from flask import Blueprint, request, jsonify
from models import get_db
from bson.objectid import ObjectId
import logging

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
# Routes
# ============================================================================

# Route to handle allergen search
@allergen_bp.route('/api/allergens', methods=['GET'])
def get_allergens():
    """
    Fetch allergens from the database based on search parameters.
    Parameters include:
    - search_query: Search string to match allergen ingredient names.
    - severity: Filter by severity level.
    - symptom: Filter by symptom description.
    """
    # Get query parameters from the request
    search_query = request.args.get('search_query', '')
    severity_filter = request.args.get('severity', '')
    symptom_filter = request.args.get('symptom', '')

    # Get the allergens collection from the database
    db = get_db()
    allergens_collection = db.allergens  # Assuming allergens are stored in the 'allergens' collection

    # Initialize query filters
    query_filters = []

    # Search by allergen name or description (case-insensitive)
    if search_query:
        query_filters.append({
            "ingredient": {"$regex": ".*" + search_query + ".*", "$options": "i"}
        })

    # Filter by severity
    if severity_filter:
        query_filters.append({
            "severity": severity_filter
        })

    # Filter by symptoms
    if symptom_filter:
        query_filters.append({
            "symptoms": {"$regex": ".*" + symptom_filter + ".*", "$options": "i"}
        })

    # Build the query with the filters
    if query_filters:
        allergens = allergens_collection.find({
            "$and": query_filters
        })
    else:
        allergens = allergens_collection.find()  # Return all allergens if no filters are applied

    # Convert MongoDB cursor to a list of allergen dictionaries
    allergens_list = []
    for allergen in allergens:
        allergen['_id'] = str(allergen['_id'])  # Convert ObjectId to string for JSON response
        # Ensure the `img_url` field is included, using a default placeholder if absent
        allergen['img_url'] = allergen.get('img_url', 'https://via.placeholder.com/100')
        allergens_list.append(allergen)

    # Return the allergen data as JSON
    return jsonify(allergens_list)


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