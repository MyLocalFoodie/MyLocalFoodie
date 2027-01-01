# -*- coding: utf-8 -*-
# ============================================================================
#           app/routes/search/recipe_search/recipeSearch_routes.py
#                   Recipe Search API Routes
# ============================================================================
"""
Recipe search API routes.

This module provides:
- Global recipes search API (/api/global_recipes)
- User recipes search API (/api/user_recipes)
- Auto-discovered and registered by app.registries.routes.routes_registry

Route Structure:
    GET  /api/global_recipes    -> Search global recipes collection
    GET  /api/user_recipes      -> Search user recipes collection

Associated Templates:
    - recipe_search.html
    - userRecipes
    - venueRecipes
    - globalRecipes
"""

from __future__ import annotations

from typing import Any, Dict, Tuple
import logging
import re

from flask import Blueprint, g, request, jsonify, current_app
from bson.json_util import dumps
from pymongo.errors import PyMongoError

from app.utils.auth.decorators import require_auth

# ============================================================================
# Collection Name Constants (for backward compatibility)
# ============================================================================

COLLECTION_GLOBAL_RECIPES = 'global_recipes'
COLLECTION_USER_RECIPES = 'user_recipes'

# ============================================================================
# Blueprint Metadata (for routes registry auto-discovery)
# ============================================================================

__bpname__ = "recipe_search"
__bpprefix__ = None  # Routes already have /api prefix
__bptag__ = "search"
__bpdescription__ = "Recipe search API endpoints for global and user recipes"
__version__ = "1.0.0"

# ============================================================================
# Logger
# ============================================================================

logger = logging.getLogger(__name__)

# ============================================================================
# Blueprint Definition
# ============================================================================

bp = Blueprint('recipe_search', __name__)


# ============================================================================
# Database Helper
# ============================================================================

def _get_db() -> Any:
    """
    Get MongoDB database handle from Flask app context.

    Returns:
        Database instance

    Raises:
        RuntimeError: If MongoDB not initialized
    """
    if hasattr(current_app, "mongo") and hasattr(current_app.mongo, "db"):
        return current_app.mongo.db
    raise RuntimeError("MongoDB not initialized in Flask app context")


# ============================================================================
# Input Validation Helpers
# ============================================================================

def _validate_pagination(page_str: str = '1', limit_str: str = '10') -> Tuple[int, int]:
    """
    Validate and sanitize pagination parameters.

    Args:
        page_str: Page number as string
        limit_str: Results per page as string

    Returns:
        Tuple of (page, limit) as validated integers

    Raises:
        ValueError: If parameters are invalid
    """
    try:
        page = max(1, int(page_str))
        limit = min(max(1, int(limit_str)), 100)  # Cap at 100
        return page, limit
    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid pagination parameters: {e}")


def _sanitize_regex(value: str) -> str:
    """Escape regex special characters in user input to prevent ReDoS."""
    return re.escape(value)


def _build_search_query(
    search_query: str = '',
    ingredient: str = '',
    cuisine: str = '',
    method: str = '',
    dietary: str = ''
) -> Dict[str, Any]:
    """
    Build MongoDB search query with sanitized inputs.

    Args:
        search_query: Recipe title search
        ingredient: Ingredient filter
        cuisine: Cuisine type filter
        method: Cookery method filter
        dietary: Dietary requirement filter

    Returns:
        MongoDB query dict with sanitized regex patterns
    """
    query = {}

    if search_query:
        query["title"] = {"$regex": _sanitize_regex(search_query), "$options": "i"}
    if ingredient:
        query["ingredients"] = {"$regex": _sanitize_regex(ingredient), "$options": "i"}
    if cuisine:
        query["cuisine"] = {"$regex": _sanitize_regex(cuisine), "$options": "i"}
    if method:
        query["cookery_method"] = {"$regex": _sanitize_regex(method), "$options": "i"}
    if dietary:
        query["dietary"] = {"$regex": _sanitize_regex(dietary), "$options": "i"}

    return query


# ============================================================================
# Route Handlers
# ============================================================================

@bp.route('/api/global_recipes', methods=['GET'])
@require_auth
def get_global_recipes():
    """
    Search for recipes in the global_recipes collection based on query parameters.

    Query Parameters:
        search_query (str): Recipe title search
        ingredient (str): Ingredient filter
        cuisine (str): Cuisine type filter
        method (str): Cookery method filter
        dietary (str): Dietary requirement filter
        page (int): Page number (default: 1)
        limit (int): Results per page (default: 10, max: 100)

    Returns:
        JSON response with recipe list or error

    Status Codes:
        200: Success
        400: Invalid parameters
        500: Server error
    """
    try:
        # Validate pagination
        page, limit = _validate_pagination(
            request.args.get('page', '1'),
            request.args.get('limit', '10')
        )

        # Build query with sanitized inputs
        query = _build_search_query(
            search_query=request.args.get('search_query', ''),
            ingredient=request.args.get('ingredient', ''),
            cuisine=request.args.get('cuisine', ''),
            method=request.args.get('method', ''),
            dietary=request.args.get('dietary', '')
        )

        # Get database and execute query
        db = _get_db()
        collection = db[COLLECTION_GLOBAL_RECIPES]

        # Same fields hidden as in Recipe.to_public_dict(), and the costs, which are only for people who can edit
        hidden = {"linking_id": 0, "payroll_id": 0, "venue_id": 0, "costing": 0, **{
            f"ingredients.{field}": 0 for field in ("cost", "subtotal", "ruc", "suc")}}
        recipes = collection.find(query, hidden).skip((page - 1) * limit).limit(limit)
        result_list = list(recipes)

        logger.info(
            f"Global recipes search: query_params={len(query)}, "
            f"page={page}, limit={limit}, results={len(result_list)}"
        )

        return dumps(result_list)

    except ValueError as e:
        logger.warning(f"Invalid parameters in global recipes search: {e}")
        return jsonify({"error": str(e)}), 400

    except PyMongoError as e:
        logger.error(f"Database error in global recipes search: {e}", exc_info=True)
        return jsonify({"error": "Database error occurred"}), 500

    except Exception as e:
        logger.error(f"Unexpected error in global recipes search: {e}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500


@bp.route('/api/user_recipes', methods=['GET'])
@require_auth
def get_user_recipes():
    """
    Search the signed-in user's recipes in the user_recipes collection.

    Query Parameters:
        search_query (str): Recipe title search
        ingredient (str): Ingredient filter
        cuisine (str): Cuisine type filter
        method (str): Cookery method filter
        dietary (str): Dietary requirement filter
        page (int): Page number (default: 1)
        limit (int): Results per page (default: 10, max: 100)

    Returns:
        JSON response with recipe list or error

    Status Codes:
        200: Success
        400: Invalid parameters
        500: Server error
    """
    try:
        # Validate pagination
        page, limit = _validate_pagination(
            request.args.get('page', '1'),
            request.args.get('limit', '10')
        )

        # Build query with sanitized inputs
        query = _build_search_query(
            search_query=request.args.get('search_query', ''),
            ingredient=request.args.get('ingredient', ''),
            cuisine=request.args.get('cuisine', ''),
            method=request.args.get('method', ''),
            dietary=request.args.get('dietary', '')
        )

        # Get database and execute query
        db = _get_db()
        collection = db[COLLECTION_USER_RECIPES]
        payroll_id = g.user.get("payroll_id")
        if not payroll_id:
            return jsonify({"error": "User payroll_id not found"}), 400
        query["$or"] = [{"payroll_id": payroll_id}, {"user_id": payroll_id}]

        recipes = collection.find(query).skip((page - 1) * limit).limit(limit)
        result_list = list(recipes)

        logger.info(
            f"User recipes search: query_params={len(query)}, "
            f"page={page}, limit={limit}, results={len(result_list)}"
        )

        return dumps(result_list)

    except ValueError as e:
        logger.warning(f"Invalid parameters in user recipes search: {e}")
        return jsonify({"error": str(e)}), 400

    except PyMongoError as e:
        logger.error(f"Database error in user recipes search: {e}", exc_info=True)
        return jsonify({"error": "Database error occurred"}), 500

    except Exception as e:
        logger.error(f"Unexpected error in user recipes search: {e}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500


# ============================================================================
# Blueprint Export (for routes registry auto-discovery)
# ============================================================================

def get_blueprint() -> Blueprint:
    """
    Get the recipe search blueprint for routes registry auto-registration.

    This function is called by app.registries.routes.routes_registry
    during auto-discovery to obtain the blueprint instance.

    Returns:
        Flask Blueprint instance configured with recipe search routes
    """
    return bp


def register_blueprint(app):
    """
    Optional hook called after blueprint registration.

    This function is invoked by the routes registry after successfully
    registering the blueprint. Use for additional setup if needed.

    Args:
        app: Flask application instance
    """
    logger.info(
        f"Recipe search routes registered: "
        f"/api/global_recipes, /api/user_recipes"
    )


# ============================================================================
# Exports
# ============================================================================

__all__ = ['bp', 'get_blueprint', 'register_blueprint']
