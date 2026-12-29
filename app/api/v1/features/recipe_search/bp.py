# ============================================================================ #
#        app/api/v1/features/recipe_search/bp.py
#   Production-ready blueprint (auto-registered by blueprint_registry)
#   MongoEngine implementation aligned to recipe_models.py
# ============================================================================ #
"""
Recipe Search API (v1) — MongoEngine

Exports (required by blueprint_registry):
- get_blueprint(): returns the Blueprint instance
- __bpname__: registry name for this blueprint
- __bpprefix__: URL prefix (registry may override)
- __bptag__: logical tag used by registry/search UIs
- __bpdescription__: human-readable description

Notes:
- No I/O at import time. Assumes MongoEngine connection is created in app factory.
- Three search endpoints: /global, /mine, /venue
- Response contracts:
    - All endpoints return JSON objects with "data", "page", "total_pages", "total"
"""

from __future__ import annotations

import logging
import math
from typing import Any, Dict, List, Tuple, Optional

from flask import Blueprint, current_app, jsonify, request, session
from mongoengine import Q

from app.utils.validation.mongodb_sanitization import sanitize_request_args

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# Registry metadata (aligned with the project's blueprint registry)
# -------------------------------------------------------------------
__bpname__ = "feature_recipe_search"
__bpprefix__ = "/api/v1/recipes/search"
__bptag__ = "recipe_search"
__bpdescription__ = "Endpoints for searching recipes: global, mine, and venue-specific."
__version__ = "1.0.0-mongoengine"

bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _parse_pagination(default_per_page: int = 24, max_per_page: int = 100) -> Tuple[int, int]:
    """Parse pagination parameters from request args."""
    try:
        page = int(request.args.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("page_size") or request.args.get("per_page", default_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page

    page = 1 if page < 1 else page
    per_page = 1 if per_page < 1 else min(per_page, max_per_page)
    return page, per_page


def _paginate(qs, page: int, per_page: int):
    """Paginate a MongoEngine queryset."""
    total = qs.count()
    pages = max(1, math.ceil(total / per_page)) if per_page else 1
    items = list(qs.skip((page - 1) * per_page).limit(per_page))
    return items, total, pages


def _get_current_user() -> Optional[Dict[str, Any]]:
    """Get current user from session."""
    try:
        if hasattr(session, 'get') and session.get('user'):
            return session.get('user')
    except Exception as e:
        logger.debug(f"Could not retrieve user from session: {e}")
    return None


def _sanitize_input(value: str, max_length: int = 200) -> str:
    """
    Sanitize and validate user input.

    Args:
        value: Input string to sanitize
        max_length: Maximum allowed length

    Returns:
        Sanitized string

    Raises:
        ValueError: If input exceeds max length
    """
    if not value:
        return ""

    value = value.strip()

    if len(value) > max_length:
        raise ValueError(f"Input exceeds maximum length of {max_length} characters")

    return value


def _build_search_filters(
    query: Optional[str] = None,
    category: Optional[str] = None,
    tags: Optional[List[str]] = None,
    use_text_search: bool = True,
) -> Q:
    """
    Build MongoEngine Q object for recipe search filters.

    Args:
        query: Text search (matches title/description via text index)
        category: Meal category filter (appetizer, main, dessert, beverage, side)
        tags: List of dietary/tag filters
        use_text_search: If True, use MongoDB text index; if False, use substring matching

    Returns:
        MongoEngine Q filter object

    Raises:
        ValueError: If input validation fails
    """
    filters = Q()

    if query and query.strip():
        query = _sanitize_input(query, max_length=200)
        if query:
            if use_text_search:
                # Use MongoDB text index for relevance-scored search
                filters &= Q(__raw__={"$text": {"$search": query}})
            else:
                # Fallback to substring matching
                filters &= (Q(title__icontains=query) | Q(description__icontains=query))

    # FIXED: Filter on meal_type field (not cuisine)
    # category parameter maps to meal_type field (appetizer, main, dessert, etc.)
    if category and category.strip():
        category = _sanitize_input(category, max_length=100)
        if category:
            filters &= Q(meal_type__iexact=category)

    if tags and isinstance(tags, list):
        # Validate and limit number of tags
        if len(tags) > 20:
            raise ValueError("Too many tags specified (maximum 20)")

        # IMPROVED: Use OR logic for tags (recipes matching ANY of the specified tags)
        # This is more intuitive than AND logic for multi-tag filtering
        if tags:
            sanitized_tags = []
            for tag in tags:
                if tag and tag.strip():
                    sanitized_tag = _sanitize_input(tag, max_length=64)
                    if sanitized_tag:
                        sanitized_tags.append(sanitized_tag)

            if sanitized_tags:
                # Match recipes with any of these as a tag or dietary label, whatever their capitals
                any_tag = Q()
                for tag in sanitized_tags:
                    any_tag |= Q(tags__iexact=tag) | Q(dietary__iexact=tag)
                filters &= any_tag

    return filters


def _parse_sort_param(sort_param: Optional[str] = None) -> List[str]:
    """
    Parse sort parameter and return MongoEngine sort list.

    Supported values:
    - 'newest' or '-created_at': Sort by newest first
    - 'oldest' or 'created_at': Sort by oldest first
    - 'title' or 'name': Sort alphabetically by title
    - '-title' or '-name': Sort reverse alphabetically

    Default: newest first
    """
    if not sort_param or sort_param.strip() == "":
        return ["-created_at"]

    sort_param = sort_param.strip().lower()

    if sort_param in ("newest", "-created_at"):
        return ["-created_at"]
    elif sort_param in ("oldest", "created_at"):
        return ["created_at"]
    elif sort_param in ("title", "name"):
        return ["title"]
    elif sort_param in ("-title", "-name"):
        return ["-title"]
    else:
        # Default to newest
        return ["-created_at"]


# -----------------------------------------------------------------------------
# Routes
# -----------------------------------------------------------------------------
@bp.get("/global")
@sanitize_request_args(['q', 'category', 'tags', 'tags[]', 'sort', 'page', 'page_size', 'per_page'])
def search_global_recipes():
    """
    GET /api/v1/recipes/search/global

    Search all recipes in the system.
    Requires authentication.

    Query params:
      - q: search text (matches title/description via text index)
      - category: optional meal category filter (appetizer, main, dessert, beverage, side)
      - tags[]: optional dietary/tag filters (can specify multiple, OR logic)
      - sort: sorting option (newest, oldest, title, -title)
      - page: page number (default 1)
      - page_size: items per page (default 24, max 100)

    Returns:
      {
        "data": [...],
        "page": int,
        "total_pages": int,
        "total": int
      }
    """
    try:
        # Import Recipe model here to avoid circular imports
        from app.models.recipe.recipe_models import Recipe

        # Check authentication
        if not _get_current_user():
            return jsonify({"error": "Authentication required"}), 401

        # Parse query parameters
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        tags = request.args.getlist("tags[]") or request.args.getlist("tags")
        sort_param = request.args.get("sort", "newest")
        page, per_page = _parse_pagination(default_per_page=24, max_per_page=100)

        # Build filters with validation
        try:
            filters = Recipe.in_list("global") & _build_search_filters(query=query, category=category, tags=tags)
        except ValueError as ve:
            return jsonify({"error": str(ve)}), 400

        # Build query
        qs = Recipe.objects(filters)

        # Apply sorting
        sort_fields = _parse_sort_param(sort_param)
        qs = qs.order_by(*sort_fields)

        # Paginate
        items, total, pages = _paginate(qs, page, per_page)

        # Convert to public dict (hides sensitive fields)
        data = [recipe.to_public_dict() for recipe in items]

        return (
            jsonify(
                {
                    "data": data,
                    "page": page,
                    "total_pages": pages,
                    "total": total,
                }
            ),
            200,
        )

    except ValueError as ve:
        logger.warning("Invalid input in global recipe search: %s", ve)
        return jsonify({"error": str(ve)}), 400
    except Exception as exc:
        logger.exception("Error in global recipe search: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


@bp.get("/mine")
@sanitize_request_args(['q', 'category', 'tags', 'tags[]', 'sort', 'page', 'page_size', 'per_page'])
def search_my_recipes():
    """
    GET /api/v1/recipes/search/mine

    Search recipes created by the current user.
    Requires authentication.

    Query params:
      - q: search text (matches title/description via text index)
      - category: optional meal category filter (appetizer, main, dessert, beverage, side)
      - tags[]: optional dietary/tag filters (can specify multiple, OR logic)
      - sort: sorting option (newest, oldest, title, -title)
      - page: page number (default 1)
      - page_size: items per page (default 24, max 100)

    Returns:
      {
        "data": [...],
        "page": int,
        "total_pages": int,
        "total": int
      }
    """
    try:
        # Import Recipe model here to avoid circular imports
        from app.models.recipe.recipe_models import Recipe

        # Check authentication
        user = _get_current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401

        payroll_id = user.get("payroll_id")
        if not payroll_id:
            return jsonify({"error": "User payroll_id not found"}), 400

        # Parse query parameters
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        tags = request.args.getlist("tags[]") or request.args.getlist("tags")
        sort_param = request.args.get("sort", "newest")
        page, per_page = _parse_pagination(default_per_page=24, max_per_page=100)

        # Build filters (user's recipes only)
        filters = Recipe.in_list("mine", payroll_id)
        try:
            search_filters = _build_search_filters(query=query, category=category, tags=tags)
            if search_filters:
                filters &= search_filters
        except ValueError as ve:
            return jsonify({"error": str(ve)}), 400

        # Build query
        qs = Recipe.objects(filters)

        # Apply sorting
        sort_fields = _parse_sort_param(sort_param)
        qs = qs.order_by(*sort_fields)

        # Paginate
        items, total, pages = _paginate(qs, page, per_page)

        # Convert to dict (full dict for own recipes)
        data = [recipe.to_dict() for recipe in items]

        return (
            jsonify(
                {
                    "data": data,
                    "page": page,
                    "total_pages": pages,
                    "total": total,
                }
            ),
            200,
        )

    except ValueError as ve:
        logger.warning("Invalid input in 'mine' recipe search: %s", ve)
        return jsonify({"error": str(ve)}), 400
    except Exception as exc:
        logger.exception("Error in 'mine' recipe search: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


@bp.get("/venue")
@sanitize_request_args(['q', 'category', 'tags', 'tags[]', 'sort', 'page', 'page_size', 'per_page'])
def search_venue_recipes():
    """
    GET /api/v1/recipes/search/venue

    Search recipes for the current user's venue.
    Requires authentication.

    Query params:
      - q: search text (matches title/description via text index)
      - category: optional meal category filter (appetizer, main, dessert, beverage, side)
      - tags[]: optional dietary/tag filters (can specify multiple, OR logic)
      - sort: sorting option (newest, oldest, title, -title)
      - page: page number (default 1)
      - page_size: items per page (default 24, max 100)

    Returns:
      {
        "data": [...],
        "page": int,
        "total_pages": int,
        "total": int
      }
    """
    try:
        # Import Recipe model here to avoid circular imports
        from app.models.recipe.recipe_models import Recipe

        # Check authentication
        user = _get_current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401

        venue_id = user.get("venue_id")
        if not venue_id:
            return jsonify({"error": "User venue_id not found"}), 400

        # Parse query parameters
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        tags = request.args.getlist("tags[]") or request.args.getlist("tags")
        sort_param = request.args.get("sort", "newest")
        page, per_page = _parse_pagination(default_per_page=24, max_per_page=100)

        # Build filters (venue's recipes only)
        filters = Recipe.in_list("venue", venue_id)
        try:
            search_filters = _build_search_filters(query=query, category=category, tags=tags)
            if search_filters:
                filters &= search_filters
        except ValueError as ve:
            return jsonify({"error": str(ve)}), 400

        # Build query
        qs = Recipe.objects(filters)

        # Apply sorting
        sort_fields = _parse_sort_param(sort_param)
        qs = qs.order_by(*sort_fields)

        # Paginate
        items, total, pages = _paginate(qs, page, per_page)

        # Convert to public dict
        data = [recipe.to_public_dict() for recipe in items]

        return (
            jsonify(
                {
                    "data": data,
                    "page": page,
                    "total_pages": pages,
                    "total": total,
                }
            ),
            200,
        )

    except ValueError as ve:
        logger.warning("Invalid input in 'venue' recipe search: %s", ve)
        return jsonify({"error": str(ve)}), 400
    except Exception as exc:
        logger.exception("Error in 'venue' recipe search: %s", exc)
        return jsonify({"error": "Internal server error"}), 500


# --------------------------- Feature-level errors ----------------------------

@bp.errorhandler(404)
def _not_found(_error):
    return jsonify({"error": "Resource not found"}), 404


@bp.errorhandler(500)
def _internal(_error):
    return jsonify({"error": "Internal server error"}), 500


def register_blueprint(app):
    """
    Optional hook invoked by the registry after app.register_blueprint(bp).
    Keep it lightweight; no network/disk I/O here.
    """
    logger.info("Blueprint '%s' registered (v%s)", __bpname__, __version__)


# --------------------------- Registry interface ------------------------------

def get_blueprint():
    """Expose blueprint for the registry auto-discovery system."""
    return bp


__all__ = [
    "get_blueprint",
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
    "__version__",
    "bp",
    "register_blueprint",
]
