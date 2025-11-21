# ------------------------------------------------------------
# app/utils/search/recipe_search/recipe_search_utils.py
# ------------------------------------------------------------
"""
Recipe search utilities for MongoDB lookup operations.

Provides search/lookup functions for:
- Recipe ingredients (global_recipes collection)
- Global recipes with filtering support
- Tags, cuisine, methods, dietary requirements, meal types
- Allergens

All functions accept a database instance and return MongoDB documents
or None/[] if not found.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)

# Registry metadata for auto-discovery
UTIL_NAMESPACE = "recipe_search"

__all__ = [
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
# Public lookup functions
# ---------------------------------------------------------------------------

def lookup_recipeIngredient(db: Any, recipeIngredient_name: str) -> Optional[List[Dict[str, Any]]]:
    """
    Look up a recipe ingredient in the global_recipes collection using partial matches.

    Args:
        db: MongoDB database instance
        recipeIngredient_name: Ingredient name to search for (case-insensitive)

    Returns:
        List of recipe documents containing the ingredient, or None if no matches
    """
    try:
        query = {'ingredients': _safe_regex_contains(recipeIngredient_name)}
        recipes = db.global_recipes.find(query)

        recipes_list = list(recipes)
        if recipes_list:
            logger.debug(f"lookup_recipeIngredient({recipeIngredient_name}) -> {len(recipes_list)} results")
            return recipes_list
        logger.debug(f"lookup_recipeIngredient({recipeIngredient_name}) -> no match")
        return None
    except Exception as e:
        logger.error(f"lookup_recipeIngredient error: {e}", exc_info=True)
        return None


def lookup_globalRecipe(db: Any, globalRecipe_name: str, filters: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
    """
    Look up a recipe in the global_recipes collection using partial matches on the recipe name.
    Supports additional filters for ingredients, cuisine, method, and dietary requirements.

    Args:
        db: MongoDB database instance
        globalRecipe_name: Recipe name to search for (case-insensitive)
        filters: Optional dict with keys: 'ingredient', 'cuisine', 'method', 'dietary'

    Returns:
        List of matching recipe documents (empty list if no matches)
    """
    try:
        query = {'title': _safe_regex_contains(globalRecipe_name)} if globalRecipe_name else {}

        # Apply additional filters
        if filters:
            if 'ingredient' in filters:
                query['ingredients'] = _safe_regex_contains(filters['ingredient'])
            if 'cuisine' in filters:
                query['cuisine'] = _safe_regex_contains(filters['cuisine'])
            if 'method' in filters:
                query['method'] = _safe_regex_contains(filters['method'])
            if 'dietary' in filters:
                query['dietaryRequirement'] = _safe_regex_contains(filters['dietary'])

        recipes = db.global_recipes.find(query)
        recipes_list = list(recipes)

        if recipes_list:
            logger.debug(f"lookup_globalRecipe({globalRecipe_name}, filters={filters}) -> {len(recipes_list)} results")
        else:
            logger.debug(f"lookup_globalRecipe({globalRecipe_name}, filters={filters}) -> no match")

        return recipes_list
    except Exception as e:
        logger.error(f"lookup_globalRecipe error: {e}", exc_info=True)
        return []


def lookup_tag(db: Any, tag_name: str) -> Optional[str]:
    """
    Look up a tag by name in the tags collection.

    Args:
        db: MongoDB database instance
        tag_name: Name of tag to search for (case-insensitive)

    Returns:
        Tag name if found, None otherwise
    """
    try:
        result = db.tags.find_one({'name': _safe_regex_exact(tag_name)})
        if result:
            logger.debug(f"lookup_tag({tag_name}) -> {result['name']}")
            return result['name']
        logger.debug(f"lookup_tag({tag_name}) -> no match")
        return None
    except Exception as e:
        logger.error(f"lookup_tag error: {e}", exc_info=True)
        return None


def lookup_cuisine(db: Any, cuisine_name: str) -> Optional[str]:
    """
    Look up a cuisine by name in the cuisine collection.

    Args:
        db: MongoDB database instance
        cuisine_name: Name of cuisine to search for (case-insensitive)

    Returns:
        Cuisine name if found, None otherwise
    """
    try:
        result = db.cuisine.find_one({'name': _safe_regex_exact(cuisine_name)})
        if result:
            logger.debug(f"lookup_cuisine({cuisine_name}) -> {result['name']}")
            return result['name']
        logger.debug(f"lookup_cuisine({cuisine_name}) -> no match")
        return None
    except Exception as e:
        logger.error(f"lookup_cuisine error: {e}", exc_info=True)
        return None


def lookup_method(db: Any, method_name: str) -> Optional[str]:
    """
    Look up a method by name in the method collection.

    Args:
        db: MongoDB database instance
        method_name: Name of cookery method to search for (case-insensitive)

    Returns:
        Method name if found, None otherwise
    """
    try:
        result = db.method.find_one({'name': _safe_regex_exact(method_name)})
        if result:
            logger.debug(f"lookup_method({method_name}) -> {result['name']}")
            return result['name']
        logger.debug(f"lookup_method({method_name}) -> no match")
        return None
    except Exception as e:
        logger.error(f"lookup_method error: {e}", exc_info=True)
        return None


def lookup_dietary(db: Any, dietary_name: str) -> Optional[str]:
    """
    Look up a dietary requirement by name in the dietary collection.

    Args:
        db: MongoDB database instance
        dietary_name: Name of dietary requirement to search for (case-insensitive)

    Returns:
        Dietary requirement name if found, None otherwise
    """
    try:
        result = db.dietary.find_one({'name': _safe_regex_exact(dietary_name)})
        if result:
            logger.debug(f"lookup_dietary({dietary_name}) -> {result['name']}")
            return result['name']
        logger.debug(f"lookup_dietary({dietary_name}) -> no match")
        return None
    except Exception as e:
        logger.error(f"lookup_dietary error: {e}", exc_info=True)
        return None


def lookup_mealtype(db: Any, mealtype_name: str) -> Optional[str]:
    """
    Look up a meal type by name in the mealtype collection.

    Args:
        db: MongoDB database instance
        mealtype_name: Name of meal type to search for (case-insensitive)

    Returns:
        Meal type name if found, None otherwise
    """
    try:
        result = db.mealtype.find_one({'name': _safe_regex_exact(mealtype_name)})
        if result:
            logger.debug(f"lookup_mealtype({mealtype_name}) -> {result['name']}")
            return result['name']
        logger.debug(f"lookup_mealtype({mealtype_name}) -> no match")
        return None
    except Exception as e:
        logger.error(f"lookup_mealtype error: {e}", exc_info=True)
        return None


def lookup_allergen(db: Any, ingredient_name: str) -> Optional[List[Dict[str, Any]]]:
    """
    Look up allergens in the allergens collection using partial matches on the ingredient name.
    Returns allergen data including ingredient name, severity, reaction type, etc.

    Args:
        db: MongoDB database instance
        ingredient_name: Ingredient name to search for (case-insensitive)

    Returns:
        List of allergen documents matching the ingredient, or None if no matches
    """
    try:
        query = {'ingredient': _safe_regex_contains(ingredient_name)}
        allergens = db.allergens.find(query)

        allergens_list = list(allergens)
        if allergens_list:
            logger.debug(f"lookup_allergen({ingredient_name}) -> {len(allergens_list)} results")
            return allergens_list
        logger.debug(f"lookup_allergen({ingredient_name}) -> no match")
        return None
    except Exception as e:
        logger.error(f"lookup_allergen error: {e}", exc_info=True)
        return None


# ---------------------------------------------------------------------------
# Explicit registry exports for backwards compatibility
# ---------------------------------------------------------------------------

UTIL_EXPORTS = {
    "lookup_recipeIngredient": lookup_recipeIngredient,
    "lookup_globalRecipe": lookup_globalRecipe,
    "lookup_tag": lookup_tag,
    "lookup_cuisine": lookup_cuisine,
    "lookup_method": lookup_method,
    "lookup_dietary": lookup_dietary,
    "lookup_mealtype": lookup_mealtype,
    "lookup_allergen": lookup_allergen,
}
