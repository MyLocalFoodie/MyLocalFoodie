# ============================================================================ #
#        app/api/v1/features/recipe_search/bp.py
#   Production-ready blueprint (auto-registered by blueprint_registry)
#   MongoEngine implementation aligned to recipe_models.py
# ============================================================================ #
"""
Recipe Search API (v1): the global, My recipes and venue lists.

GET /api/v1/recipes/search/<global|mine|venue>
  - q: every word must be in the name, description, cuisine, category, tags or dietary labels
  - category: appetizer, main, side, dessert or beverage
  - tags[]: tags or dietary labels; a recipe must have all of them
  - sort: newest (default), oldest, title, -title or quickest
  - page, page_size: default 1 and 24, up to 100 a page

Returns {"data": [card, ...], "page", "total_pages", "total"}. A card has only what the
recipes page shows. Its cost is only there for people who can edit the recipe.
"""

from __future__ import annotations

import logging
import math
import re
from typing import Any, Dict, List, Optional, Tuple

from flask import Blueprint, jsonify, request, session
from mongoengine import Q

from app.models.recipe.recipe_models import Recipe
from app.models.tags.tags_models import lower_case_tags
from app.services.recipes.recipes_services import CATEGORIES, NotAllowedError, RecipesService
from app.utils.validation.mongodb_sanitization import sanitize_request_args

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# Registry metadata (aligned with the project's blueprint registry)
# -------------------------------------------------------------------
__bpname__ = "feature_recipe_search"
__bpprefix__ = "/api/v1/recipes/search"
__bptag__ = "recipe_search"
__bpdescription__ = "Endpoints for searching recipes: global, mine, and venue-specific."
__version__ = "2.0.0"

bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)

SEARCHED = ("title", "name", "description", "cuisine", "meal_type", "tags", "dietary")
MAX_TAGS = 20
NEWEST = {"created_at": -1, "_id": -1}
NO_TIME = 10 ** 9  # recipes with no time given come after the rest
# sort -> (fields worked out for sorting, order)
SORTS: Dict[str, Tuple[Dict[str, Any], Dict[str, int]]] = {
    "newest": ({}, NEWEST),
    "oldest": ({}, {"created_at": 1, "_id": 1}),
    "title": ({"_title": {"$toLower": "$title"}}, {"_title": 1, **NEWEST}),
    "-title": ({"_title": {"$toLower": "$title"}}, {"_title": -1, **NEWEST}),
    "quickest": ({"_minutes": {"$cond": [
        {"$or": [{"$gt": ["$prep_time", 0]}, {"$gt": ["$cook_time", 0]}]},
        {"$add": [{"$ifNull": ["$prep_time", 0]}, {"$ifNull": ["$cook_time", 0]}]}, NO_TIME]}},
        {"_minutes": 1, **NEWEST}),
}


def _whole_number(names: Tuple[str, ...], default: int, highest: int) -> int:
    value = next((request.args[name] for name in names if request.args.get(name)), default)
    try:
        return min(max(1, int(value)), highest)
    except (TypeError, ValueError):
        return default


def _exactly(words) -> List[Any]:
    """Patterns matching any of these, whatever their capitals."""
    return [re.compile(f"^{re.escape(word)}$", re.IGNORECASE) for word in words]


def _filters() -> List[Dict[str, Any]]:
    """MongoDB conditions for the search, category and tags asked for."""
    query = (request.args.get("q") or "").strip()
    if len(query) > 200:
        raise ValueError("Search can be up to 200 characters")
    conditions: List[Dict[str, Any]] = []
    for word in query.split():
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        conditions.append({"$or": [{field: pattern} for field in SEARCHED]})

    category = (request.args.get("category") or "").strip().lower()
    if category:
        conditions.append({"$or": [
            {"meal_type": {"$in": _exactly([category])}},
            {"meal_type": {"$in": [None, ""]}, "tags": {"$in": _exactly(CATEGORIES.get(category, ()))}},
        ]})

    tags = lower_case_tags(request.args.getlist("tags[]") or request.args.getlist("tags"))
    if len(tags) > MAX_TAGS:
        raise ValueError(f"Choose up to {MAX_TAGS} tags")
    for tag in tags:
        conditions.append({"$or": [{"tags": {"$in": _exactly([tag])}}, {"dietary": {"$in": _exactly([tag])}}]})
    return conditions


def _find(filters: Q, sort: str, page: int, per_page: int) -> List[Recipe]:
    worked_out, order = SORTS.get(sort, SORTS["newest"])
    steps = [{"$addFields": worked_out}] if worked_out else []
    ids = [row["_id"] for row in Recipe.objects(filters).aggregate([
        *steps, {"$sort": order}, {"$skip": (page - 1) * per_page}, {"$limit": per_page},
        {"$project": {"_id": 1}}])]
    found = Recipe.objects.in_bulk(ids)
    return [found[i] for i in ids if i in found]


def _card(recipe: Recipe, venue_id: Optional[str], recipes: Optional[RecipesService]) -> Dict[str, Any]:
    costing = recipe.costing or {}
    cost = costing.get("cost_per_serving", costing.get("portion_cost"))
    show_cost = (isinstance(cost, (int, float)) and not costing.get("out_of_date")
                 and recipes is not None and recipes.can_edit(recipe))
    own_venue = bool(venue_id) and recipe.venue_id == venue_id
    names = [recipe.created_by, recipe.venue_name]
    return {
        "recipe_id": recipe.recipe_id,
        "title": recipe.title or recipe.name or "",
        "minutes": (recipe.prep_time or 0) + (recipe.cook_time or 0) or None,
        "servings": recipe.servings,
        "tags": lower_case_tags([*(recipe.dietary or []), *(recipe.tags or [])]),
        # Who made it, or for another venue's recipe, which venue
        "by": next(filter(None, names if own_venue else reversed(names)), ""),
        "img_url": recipe.img_url or recipe.display_url,
        "personal_copy": bool(recipe.personal_copy),
        "edited_by_name": recipe.edited_by_name,
        "cost_per_serving": cost if show_cost else None,
    }


# -----------------------------------------------------------------------------
# Routes
# -----------------------------------------------------------------------------
def _search(name: str, owner_field: Optional[str] = None):
    user = session.get("user")
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    owner = user.get(owner_field) if owner_field else None
    if owner_field and not owner:
        return jsonify({"error": f"User {owner_field} not found"}), 400
    try:
        filters = Recipe.in_list(name, owner)
        conditions = _filters()
        if conditions:
            filters &= Q(__raw__={"$and": conditions})
        page = _whole_number(("page",), 1, 10 ** 6)
        per_page = _whole_number(("page_size", "per_page"), 24, 100)
        total = Recipe.objects(filters).count()
        found = _find(filters, (request.args.get("sort") or "").strip().lower(), page, per_page)
        try:
            recipes = RecipesService(user.get("payroll_id"))
        except NotAllowedError:
            recipes = None  # no active staff record, so no costs
        return jsonify({
            "data": [_card(recipe, user.get("venue_id"), recipes) for recipe in found],
            "page": page, "total_pages": max(1, math.ceil(total / per_page)), "total": total,
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception:
        logger.exception("Error searching the %s recipe list", name)
        return jsonify({"error": "Internal server error"}), 500


ARGS = ["q", "category", "tags", "tags[]", "sort", "page", "page_size", "per_page"]


@bp.get("/global")
@sanitize_request_args(ARGS)
def search_global_recipes():
    """Everyone's recipes."""
    return _search("global")


@bp.get("/mine")
@sanitize_request_args(ARGS)
def search_my_recipes():
    """The signed-in person's own recipes."""
    return _search("mine", "payroll_id")


@bp.get("/venue")
@sanitize_request_args(ARGS)
def search_venue_recipes():
    """The signed-in person's venue's recipes."""
    return _search("venue", "venue_id")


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
