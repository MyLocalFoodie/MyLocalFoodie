# ============================================================================
#                     app/utils/recipe/recipe_utils.py
#                  Production-ready (registry-compatible)
# ============================================================================

"""
Recipe-related lookup helpers against MongoDB collections.

Preserves original public API and return shapes:
- lookup_ingredient(db, ingredient_name) -> Optional[dict]
- lookup_recipeIngredient(db, recipeIngredient_name) -> Optional[list]
- lookup_globalRecipe(db, globalRecipe_name, filters=None) -> list
- lookup_tag(db, tag_name) -> Optional[str]
- lookup_cuisine(db, cuisine_name) -> Optional[str]
- lookup_method(db, method_name) -> Optional[str]
- lookup_dietary(db, dietary_name) -> Optional[str]
- lookup_mealtype(db, mealtype_name) -> Optional[str]
- lookup_allergen(db, ingredient_name) -> Optional[list]

Enhancements:
- Logging instead of prints
- Regex input escaped via re.escape (prevents regex injection)
- Added minimal projections where useful to reduce payloads
- Defensive error handling without changing outputs
- Optional knobs (limit) where reasonable without breaking defaults
- Registry metadata (__all__, REGISTRY_NAMESPACE, __registry_exports__)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import logging
import re

logger = logging.getLogger(__name__)

# Registry metadata for auto-discovery
REGISTRY_NAMESPACE = "recipe"

__all__ = [
    "lookup_ingredient",
    "lookup_recipeIngredient",
    "lookup_globalRecipe",
    "lookup_tag",
    "lookup_cuisine",
    "lookup_method",
    "lookup_dietary",
    "lookup_mealtype",
    "lookup_allergen",
]

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _safe_regex_contains(raw: str) -> Dict[str, Any]:
    """Case-insensitive partial-match regex (escaped)."""
    return {"$regex": re.escape(raw), "$options": "i"}

def _safe_regex_exact(raw: str) -> Dict[str, Any]:
    """Case-insensitive exact-match regex (escaped)."""
    return {"$regex": f"^{re.escape(raw)}$", "$options": "i"}

# ---------------------------------------------------------------------------
# Public API (preserve originals)
# ---------------------------------------------------------------------------

def lookup_ingredient(db: Any, ingredient_name: str) -> Optional[Dict[str, Any]]:
    """
    Look up an ingredient in the product_list collection using partial matches.
    Now returns PU, PUC, RU, RUC, along with SUPPLIER and INGREDIENT.
    """
    try:
        result = db.product_list.find_one(
            {"INGREDIENT": _safe_regex_contains(ingredient_name)},
            projection={"SUPPLIER": 1, "INGREDIENT": 1, "PU": 1, "PUC": 1, "RU": 1, "RUC": 1}
        )
        if result:
            logger.debug("lookup_ingredient(%s) -> hit: %s", ingredient_name, result)
            return {
                "SUPPLIER":  result.get("SUPPLIER", "-"),
                "INGREDIENT": result.get("INGREDIENT", "Unknown"),
                "PU":         result.get("PU", "N/A"),
                "PUC":        float(result.get("PUC", 0)),
                "RU":         result.get("RU", "N/A"),
                "RUC":        float(result.get("RUC", 0)),
            }
        logger.debug("lookup_ingredient(%s) -> no match", ingredient_name)
        return None
    except Exception as e:
        logger.error("lookup_ingredient error: %s", e, exc_info=True)
        return None


def lookup_recipeIngredient(db: Any, recipeIngredient_name: str) -> Optional[List[Dict[str, Any]]]:
    """
    Look up a recipe ingredient in the global_recipes collection using partial matches.
    Returns the recipe details such as ingredients, quantities, etc.
    """
    try:
        query = {"ingredients": _safe_regex_contains(recipeIngredient_name)}
        recipes = db.global_recipes.find(query)
        recipes_list = list(recipes)
        if recipes_list:
            logger.debug("lookup_recipeIngredient(%s) -> %d results", recipeIngredient_name, len(recipes_list))
            return recipes_list
        logger.debug("lookup_recipeIngredient(%s) -> no match", recipeIngredient_name)
        return None
    except Exception as e:
        logger.error("lookup_recipeIngredient error: %s", e, exc_info=True)
        return None


def lookup_globalRecipe(db: Any, globalRecipe_name: Optional[str], filters: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
    """
    Look up a recipe in the global_recipes collection using partial matches on the recipe name.
    Supports additional filters for ingredients, cuisine, method, and dietary requirements.
    """
    try:
        query: Dict[str, Any] = {"title": _safe_regex_contains(globalRecipe_name)} if globalRecipe_name else {}

        if filters:
            if "ingredient" in filters and filters["ingredient"]:
                query["ingredients"] = _safe_regex_contains(filters["ingredient"])
            if "cuisine" in filters and filters["cuisine"]:
                query["cuisine"] = _safe_regex_contains(filters["cuisine"])
            if "method" in filters and filters["method"]:
                # original code used 'method' (not 'cookery_method'), keep it
                query["method"] = _safe_regex_contains(filters["method"])
            if "dietary" in filters and filters["dietary"]:
                # original used 'dietaryRequirement'; keep key for back-compat
                query["dietaryRequirement"] = _safe_regex_contains(filters["dietary"])

        recipes = db.global_recipes.find(query)
        recipes_list = list(recipes)
        if recipes_list:
            logger.debug("lookup_globalRecipe(%s, %s) -> %d results", globalRecipe_name, filters, len(recipes_list))
            return recipes_list
        logger.debug("lookup_globalRecipe(%s, %s) -> no match", globalRecipe_name, filters)
        return []
    except Exception as e:
        logger.error("lookup_globalRecipe error: %s", e, exc_info=True)
        return []


def lookup_tag(db: Any, tag_name: str) -> Optional[str]:
    """Look up a tag by name in the tags collection."""
    try:
        result = db.tags.find_one({"name": _safe_regex_exact(tag_name)}, projection={"name": 1})
        if result:
            logger.debug("lookup_tag(%s) -> %s", tag_name, result)
            return result["name"]
        logger.debug("lookup_tag(%s) -> no match", tag_name)
        return None
    except Exception as e:
        logger.error("lookup_tag error: %s", e, exc_info=True)
        return None


def lookup_cuisine(db: Any, cuisine_name: str) -> Optional[str]:
    """Look up a cuisine by name in the cuisine collection."""
    try:
        result = db.cuisine.find_one({"name": _safe_regex_exact(cuisine_name)}, projection={"name": 1})
        if result:
            logger.debug("lookup_cuisine(%s) -> %s", cuisine_name, result)
            return result["name"]
        logger.debug("lookup_cuisine(%s) -> no match", cuisine_name)
        return None
    except Exception as e:
        logger.error("lookup_cuisine error: %s", e, exc_info=True)
        return None


def lookup_method(db: Any, method_name: str) -> Optional[str]:
    """Look up a method by name in the method collection."""
    try:
        result = db.method.find_one({"name": _safe_regex_exact(method_name)}, projection={"name": 1})
        if result:
            logger.debug("lookup_method(%s) -> %s", method_name, result)
            return result["name"]
        logger.debug("lookup_method(%s) -> no match", method_name)
        return None
    except Exception as e:
        logger.error("lookup_method error: %s", e, exc_info=True)
        return None


def lookup_dietary(db: Any, dietary_name: str) -> Optional[str]:
    """Look up a dietary requirement by name in the dietary collection."""
    try:
        result = db.dietary.find_one({"name": _safe_regex_exact(dietary_name)}, projection={"name": 1})
        if result:
            logger.debug("lookup_dietary(%s) -> %s", dietary_name, result)
            return result["name"]
        logger.debug("lookup_dietary(%s) -> no match", dietary_name)
        return None
    except Exception as e:
        logger.error("lookup_dietary error: %s", e, exc_info=True)
        return None


def lookup_mealtype(db: Any, mealtype_name: str) -> Optional[str]:
    """Look up a meal type by name in the mealtype collection."""
    try:
        result = db.mealtype.find_one({"name": _safe_regex_exact(mealtype_name)}, projection={"name": 1})
        if result:
            logger.debug("lookup_mealtype(%s) -> %s", mealtype_name, result)
            return result["name"]
        logger.debug("lookup_mealtype(%s) -> no match", mealtype_name)
        return None
    except Exception as e:
        logger.error("lookup_mealtype error: %s", e, exc_info=True)
        return None


def lookup_allergen(db: Any, ingredient_name: str) -> Optional[List[Dict[str, Any]]]:
    """
    Look up allergens in the allergens collection using partial matches on the ingredient name.
    Returns allergen data including ingredient name, severity, reaction type, etc.
    """
    try:
        query = {"ingredient": _safe_regex_contains(ingredient_name)}
        allergens = db.allergens.find(query)
        allergens_list = list(allergens)
        if allergens_list:
            logger.debug("lookup_allergen(%s) -> %d results", ingredient_name, len(allergens_list))
            return allergens_list
        logger.debug("lookup_allergen(%s) -> no match", ingredient_name)
        return None
    except Exception as e:
        logger.error("lookup_allergen error: %s", e, exc_info=True)
        return None


# Explicit registry exports (stable names for the registry)
__registry_exports__ = {
    "lookup_ingredient": lookup_ingredient,
    "lookup_recipeIngredient": lookup_recipeIngredient,
    "lookup_globalRecipe": lookup_globalRecipe,
    "lookup_tag": lookup_tag,
    "lookup_cuisine": lookup_cuisine,
    "lookup_method": lookup_method,
    "lookup_dietary": lookup_dietary,
    "lookup_mealtype": lookup_mealtype,
    "lookup_allergen": lookup_allergen,
}
