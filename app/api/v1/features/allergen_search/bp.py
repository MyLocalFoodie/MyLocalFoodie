# ============================================================================ #
#        app/api/v1/feature/allergen_search/bp.py
#   Production-ready blueprint (auto-registered by blueprint_registry)
# ============================================================================ #
"""
Allergen Search API (v1)

Exports (required by blueprint_registry):
- get_blueprint(): returns the Blueprint instance
- __bpname__ (str): registry key
- __bpprefix__ (str): URL prefix (registry may override)
- __bptag__ (str): logical tag for grouping
- __bpdescription__ (str): human-readable description
- __version__ (str)

Notes:
- No I/O at import time.
- Uses MongoDB via `current_app.mongo.db` if available, else falls back to
  the safe helper from app.config.mongo.mongoDB_config.
- Aligned to MongoEngine Allergen model fields and allergen_search.js expectations.
"""

from __future__ import annotations

import logging
import math
import re
from typing import Dict, Any, Tuple, List

from flask import Blueprint, jsonify, request, current_app

# Import security decorators (Session 008 Part B - Security Enhancement)
from app.utils.validation.mongodb_sanitization import sanitize_request_args

# -------------------------------------------------------------------
# Registry metadata (aligned with the project's blueprint registry)
# -------------------------------------------------------------------
__bpname__ = "feature_allergen_search"
__bpprefix__ = "/api/v1/allergen-search"  # aligned with blueprint registry (underscores → hyphens)
__bptag__ = "allergen_search"
__bpdescription__ = "Endpoints for searching allergens with filters and pagination."
__version__ = "1.2.0"

logger = logging.getLogger(__name__)

bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


# --------------------------- Internal helpers --------------------------------

def _get_db():
    """
    Obtain a Database handle without creating side-effects at import time.
    Preference order:
      1) current_app.mongo.db (from MongoDBManager/MongoEngine)
      2) fallback to get_database() helper (env-driven)

    Note: PyMongo Database objects (used by MongoEngine) don't support truthiness.
    Always use explicit 'is not None' comparisons.
    """
    mongo_mgr = getattr(current_app, "mongo", None)
    if mongo_mgr is not None:
        db = getattr(mongo_mgr, "db", None)
        if db is not None:
            return db

    try:
        from app.config.mongo.mongoDB_config import get_database  # type: ignore
        return get_database()
    except Exception as exc:
        logger.error("Failed to acquire database handle: %s", exc, exc_info=True)
        raise


def _get_collection_name() -> str:
    """
    Resolve the allergens collection name with a safe default.
    Honors either `COLLECTION_ALLERGENS` or `ALLERGENS_COLLECTION` in app config.
    """
    return (
        current_app.config.get("COLLECTION_ALLERGENS")
        or current_app.config.get("ALLERGENS_COLLECTION")
        or "allergens"
    )


def _safe_regex_contains(user_text: str) -> Dict[str, Any]:
    """
    Build a safe case-insensitive "contains" regex filter for Mongo.
    Escapes user input to avoid ReDoS / regex injection.
    """
    pattern = re.escape(user_text)
    return {"$regex": f".*{pattern}.*", "$options": "i"}


def _safe_regex_exact_ci(text: str) -> Dict[str, Any]:
    """Case-insensitive exact match regex."""
    return {"$regex": f"^{re.escape(text)}$", "$options": "i"}


def _parse_pagination(default_per_page: int = 20, max_per_page: int = 100) -> Tuple[int, int]:
    """
    Parse pagination query params with sane caps. Returns (page, per_page).
    """
    try:
        page = int(request.args.get("page", 1))
    except (TypeError, ValueError):
        page = 1

    try:
        per_page = int(request.args.get("per_page", default_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page

    if page < 1:
        page = 1
    if per_page < 1:
        per_page = 1
    if per_page > max_per_page:
        per_page = max_per_page

    return page, per_page


def _build_filters() -> Dict[str, Any]:
    """
    Construct a Mongo filter dict based on query params.

    Supported query parameters:
      - search_query (string):
          matches by 'ingredient' (regex),
          'symptoms' (regex contains),
          and $text if indexed (ingredient + symptoms).
      - severity (enum string; case-insensitive; values: Low|Medium|High)
      - symptom (string): fuzzy contains on 'symptoms'
      - allergen_group (string): exact, case-insensitive match on allergen_group
      - category (string): matches any category entry (case-insensitive)
    """
    search_query = (request.args.get("search_query") or "").strip()
    severity_filter = (request.args.get("severity") or "").strip()
    symptom_filter = (request.args.get("symptom") or "").strip()
    group_filter = (request.args.get("allergen_group") or "").strip()
    category_filter = (request.args.get("category") or "").strip()

    filters: Dict[str, Any] = {
        # Only return active allergens by default
        "is_active": True
    }

    or_clauses: List[Dict[str, Any]] = []
    if search_query:
        contains = _safe_regex_contains(search_query)
        or_clauses.append({"ingredient": contains})
        or_clauses.append({"symptoms": contains})
        # $text will only work if a text index exists; harmless if it doesn't.
        or_clauses.append({"$text": {"$search": search_query}})

    if or_clauses:
        filters["$or"] = or_clauses

    if severity_filter:
        # Stored as "Low" | "Medium" | "High"; match case-insensitively
        filters["severity"] = _safe_regex_exact_ci(severity_filter)

    if symptom_filter:
        filters["symptoms"] = _safe_regex_contains(symptom_filter)

    if group_filter:
        # Match allergen_group case-insensitively
        filters["allergen_group"] = _safe_regex_exact_ci(group_filter)

    if category_filter:
        # category is an array; use elemMatch with case-insensitive regex
        filters["category"] = _safe_regex_exact_ci(category_filter)

    return filters


def _project_fields() -> Dict[str, int]:
    """
    Select a projection that matches frontend needs and avoids oversharing.
    Includes embedded fields required by the modal (severityMatrix, additionalInformation)
    and key meta fields from the new schema.
    """
    return {
        "_id": 1,
        "ingredient": 1,
        "slug": 1,
        "allergen_group": 1,
        "reactionType": 1,
        "severity": 1,
        "category": 1,
        "symptoms": 1,
        "img_url": 1,
        "severityMatrix": 1,
        "additionalInformation": 1,
        "is_active": 1,
        "createdAt": 1,
        "updatedAt": 1,
    }


# ----------------------------- Routes ----------------------------------------

@bp.get("")
@sanitize_request_args(['search_query', 'severity', 'symptom', 'allergen_group', 'category', 'page', 'per_page'])
def list_allergens():
    """
    GET /api/v1/allergen-search

    Fetch allergens with optional filters and pagination.

    Query Parameters:
        search_query: str  - fuzzy match on ingredient/symptoms, plus $text if indexed
        severity: str      - case-insensitive, e.g., low|medium|high
        symptom: str       - fuzzy contains on symptoms
        allergen_group: str - e.g. "dairy", "tree-nut", "shellfish"
        category: str      - one of: Dairy, Tree Nuts, Peanuts, Fish, Shellfish,
                             Legumes, Grains, Fruits, Vegetables, Spices,
                             Eggs, Gluten, Other  (case-insensitive)
        page: int          - default 1, >=1
        per_page: int      - default 20, max 100

    Response:
        {
          "items": [...],
          "page": 1,
          "per_page": 20,
          "pages": 5,
          "total": 84
        }
    """
    try:
        db = _get_db()
        coll = db[_get_collection_name()]

        filters = _build_filters()
        page, per_page = _parse_pagination(default_per_page=20, max_per_page=100)
        projection = _project_fields()

        # Sorting: prefer text score if $text used; else by ingredient asc
        sort_spec: List = [("ingredient", 1)]
        if "$or" in filters:
            for clause in filters["$or"]:
                if "$text" in clause:
                    projection["score"] = {"$meta": "textScore"}
                    sort_spec = [("score", {"$meta": "textScore"})]
                    break

        total = coll.count_documents(filters)
        cursor = (
            coll.find(filters, projection)
            .sort(sort_spec)
            .skip((page - 1) * per_page)
            .limit(per_page)
        )

        items: List[Dict[str, Any]] = []
        for doc in cursor:
            _id = doc.get("_id")
            doc["_id"] = str(_id) if _id is not None else None
            # Fallback image if not set
            doc["img_url"] = doc.get("img_url") or "https://via.placeholder.com/100"
            items.append(doc)

        pages = math.ceil(total / per_page) if per_page else 1

        return jsonify(
            {
                "items": items,
                "page": page,
                "per_page": per_page,
                "pages": pages,
                "total": total,
            }
        ), 200

    except Exception as exc:
        logger.error("Allergen search failed: %s", exc, exc_info=True)
        return jsonify({"error": "Failed to fetch allergens"}), 500


@bp.get("/suggest")
@sanitize_request_args(['query'])
def suggest_allergens():
    """
    GET /api/v1/allergen-search/suggest?query=pe

    Returns up to 10 suggestions as:
        { "items": [ { "allergen_name": "<display label>" }, ... ] }

    Defaults:
      - Display field: 'ingredient'
      - Normalized field: 'slug' (if configured/indexed)
    """
    MIN_QUERY = 2
    MAX_QUERY = 64
    LIMIT = 10

    q = (request.args.get("query") or "").strip()
    if not q:
        return jsonify(items=[])
    if len(q) > MAX_QUERY:
        return jsonify({"error": "Query too long"}), 400
    if len(q) < MIN_QUERY:
        return jsonify(items=[])

    try:
        db = _get_db()
        coll_name = _get_collection_name()
        coll = db[coll_name]

        # Defaults aligned with new schema:
        #  - normalized: slug
        #  - display: ingredient
        field_norm = current_app.config.get("ALLERGENS_NORMALIZED_FIELD", "slug")
        field_disp = current_app.config.get("ALLERGENS_DISPLAY_FIELD", "ingredient")

        projection = {"_id": 0, field_disp: 1}
        sort = [(field_disp, 1)]

        # Prefer normalized field (e.g. slug) if configured
        if field_norm:
            # anchored prefix on normalized, lowercase field
            regex = f"^{re.escape(q.lower())}"
            cursor = (
                coll.find(
                    {
                        field_norm: {"$regex": regex},
                        "is_active": True,
                    },
                    projection=projection,
                    limit=LIMIT,
                )
                .sort(sort)
            )
        else:
            # Fallback: anchored, case-insensitive prefix on display field
            pattern = re.compile(rf"^{re.escape(q)}", re.IGNORECASE)
            cursor = (
                coll.find(
                    {
                        field_disp: {"$regex": pattern},
                        "is_active": True,
                    },
                    projection=projection,
                    limit=LIMIT,
                )
                .sort(sort)
            )

        docs = list(cursor)

        # Normalize to allergen_name for the client contract
        items = [{"allergen_name": d.get(field_disp, "")} for d in docs]

        return jsonify(items=items)
    except Exception as exc:
        logger.exception("Allergen suggest failed: %s", exc)
        return jsonify(items=[])


@bp.get("/health")
def health():
    """
    Lightweight feature-level health endpoint.
    """
    try:
        db = _get_db()
        _ = db[_get_collection_name()].find_one({}, {"_id": 1})
        return jsonify({"feature": __bpname__, "status": "ok", "version": __version__}), 200
    except Exception as exc:
        logger.warning("Allergen health degraded: %s", exc)
        return jsonify({"feature": __bpname__, "status": "degraded"}), 200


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
