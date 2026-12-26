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
"""
from html.parser import HTMLParser

from flask import Blueprint, render_template, session, redirect, url_for, abort
import logging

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
# Helpers
# ============================================================================

class _LineExtractor(HTMLParser):
    """Collect the text of an HTML fragment, one line per block element."""
    BLOCKS = {"div", "p", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = ""

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCKS:
            self.text += "\n"

    def handle_endtag(self, tag):
        if tag in self.BLOCKS:
            self.text += "\n"

    def handle_data(self, data):
        self.text += data


def html_to_lines(html):
    """Turn the Recipe Coster's instruction HTML into plain text lines."""
    parser = _LineExtractor()
    parser.feed(html)
    parser.close()
    # The Coster's editor adds zero-width spaces to hold the cursor
    lines = (" ".join(line.split()) for line in parser.text.replace("\u200b", "").split("\n"))
    return [line for line in lines if line]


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
        - Public access allowed for global tab
        - Authentication required for "mine" and "venue" tabs
    """
    logger.debug("Rendering recipe search page")
    return render_template('recipe/recipe_search/search.html')


@recipe_bp.route('/<recipe_id>')
def recipe_detail(recipe_id):
    """
    Recipe detail page route.

    Displays full recipe information including:
    - Recipe name, description, and image
    - Ingredients list with quantities
    - Step-by-step instructions
    - Dietary information and tags
    - Venue attribution

    Args:
        recipe_id (str): Unique recipe identifier

    Returns:
        Rendered template: templates/recipe/recipe_detail.html
        404 if recipe not found

    Authentication:
        - Public recipes: No authentication required
        - Private recipes: Authentication required, access control enforced
    """
    try:
        # Import Recipe model
        from app.models.recipe.recipe_models import Recipe

        # Fetch recipe from database
        recipe = Recipe.find_by_id(recipe_id)

        if not recipe:
            logger.warning(f"Recipe not found: {recipe_id}")
            abort(404)

        # Get current user for permission checks
        user = None
        if 'user' in session:
            user = session.get('user')

        # Convert to dict (use public dict for non-owners)
        if user and recipe.can_edit(user):
            recipe_data = recipe.to_dict()
        else:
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

        logger.debug(f"Rendering recipe detail for recipe_id: {recipe_id}")

        # Check if recipe detail template exists
        # If not, we'll need to create it
        return render_template(
            'recipe/recipe_detail.html',
            recipe=recipe_data,
            user=user
        )

    except Exception as e:
        logger.error(f"Error loading recipe detail for {recipe_id}: {e}")
        abort(500)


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
