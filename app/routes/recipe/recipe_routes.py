# -*- coding: utf-8 -*-
# ============================================================================
#                     app/routes/recipe/recipe_routes.py
#               Recipe Routes - Recipe Detail & Management Pages
# ============================================================================
"""
Recipe application routes for detail pages and management.

This module provides:
- Recipe detail view route (/recipes/<recipe_id>)
- Recipe search page route (/recipes/search)
- Auto-discovered and registered by app.registries.routes.routes_registry

Route Structure:
    GET  /recipes/search         -> Recipe search page
    GET  /recipes/<recipe_id>    -> Recipe detail page
    GET  /recipes/<recipe_id>/edit -> Edit page
"""
from flask import Blueprint, render_template, session, redirect, url_for, abort
import logging

from app.services.recipes.recipes_services import NotAllowedError, RecipesService, can_view, html_to_lines

# ============================================================================
# Blueprint Metadata (for routes registry auto-discovery)
# ============================================================================

__bpname__ = "recipe"
__bpprefix__ = "/recipes"
__bptag__ = "recipe"
__bpdescription__ = "Recipe routes - search and detail pages"
__version__ = "1.0.0"

# ============================================================================
# Logger
# ============================================================================

logger = logging.getLogger(__name__)

# ============================================================================
# Blueprint Definition
# ============================================================================

recipe_bp = Blueprint(
    'recipe',
    __name__,
    url_prefix='/recipes'
)

# ============================================================================
# Routes
# ============================================================================

@recipe_bp.route('/search')
def recipe_search():
    """
    Recipe search page route.

    Renders the recipe search interface with tabs for:
    - Global recipes (all public recipes)
    - My recipes (user's personal recipes)
    - Venue recipes (recipes from user's venue)

    Returns:
        Rendered template: templates/recipe/recipe_search/search.html

    Authentication:
        - Signed-out visitors are sent to the login page
    """
    if 'user' not in session:
        return redirect(url_for('auth_bp.login'))

    logger.debug("Rendering recipe search page")
    return render_template('recipe/recipe_search/search.html')


def _find_recipe(recipe_id):
    """The recipe, or a 404 if it doesn't exist or is someone else's own version."""
    from app.models.recipe.recipe_models import Recipe

    recipe = Recipe.find_by_id(recipe_id)
    if not recipe or not can_view(recipe, session['user'].get('payroll_id')):
        abort(404)
    return recipe


def _recipes_service():
    """The signed-in person's RecipesService, or None without an active staff record."""
    try:
        return RecipesService(session['user'].get('payroll_id'))
    except NotAllowedError:
        return None


@recipe_bp.route('/<recipe_id>')
def recipe_detail(recipe_id):
    """
    Recipe detail page: the full recipe, and what the signed-in person can do with it.

    Signed-out visitors are sent to the login page.
    """
    if 'user' not in session:
        return redirect(url_for('auth_bp.login'))

    recipe = _find_recipe(recipe_id)
    service = _recipes_service()
    recipe_data = recipe.to_public_dict()
    instructions = []
    for item in recipe_data.get("instructions") or []:
        if isinstance(item.get("content"), str):
            lines = html_to_lines(item["content"])
            if lines:
                instructions.append({"lines": lines})
        else:
            instructions.append(item)
    recipe_data["instructions"] = instructions

    return render_template(
        'recipe/recipe_detail.html',
        recipe=recipe_data,
        can=service.permissions(recipe) if service else {},
    )


@recipe_bp.route('/<recipe_id>/edit')
def recipe_edit(recipe_id):
    """Edit page, for people who may edit this recipe."""
    if 'user' not in session:
        return redirect(url_for('auth_bp.login'))

    recipe = _find_recipe(recipe_id)
    service = _recipes_service()
    if not service or not service.permissions(recipe)["edit"]:
        abort(403)
    return render_template(
        'recipe/recipe_edit.html', recipe=service.to_form(recipe), is_author=service.is_author(recipe))


# ============================================================================
# Blueprint Export (for routes registry auto-discovery)
# ============================================================================

def get_blueprint() -> Blueprint:
    """
    Get the recipe blueprint for routes registry auto-registration.

    This function is called by app.registries.routes.routes_registry
    during auto-discovery to obtain the blueprint instance.

    Returns:
        Flask Blueprint instance configured with recipe routes
    """
    return recipe_bp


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
    logger.info(f"Recipe routes registered: /recipes/search, /recipes/<recipe_id>")


# ============================================================================
# Exports
# ============================================================================

__all__ = ['recipe_bp', 'get_blueprint', 'register_blueprint']
