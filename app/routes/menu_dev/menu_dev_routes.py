# ===================================================================================
#              app/routes/menu_development/menu_dev_routes.py
#       Menu Development Routes - Menu Development Landing Page & enpoint Routes
# ===================================================================================

"""
Menu Development routes for Menu Development Landing Page & enpoint Routes.

This module provides:
-           - Menu Development dashboard/landing page
- Health check endpoints for monitoring
- Auto-discovered and registered by app.registries.routes.routes_registry

Route Structure:
    GET  /            -> Menu Development Landing Page (templates/menu_development/menu_dev_dashboard.html)
    GET  /health      -> Health check endpoint
    GET  /ping        -> Simple ping endpoint
"""

# Y:\MyLocalFoodie-main\app\routes\menu_dev\menu_dev_routes.py
from __future__ import annotations

import functools
from dataclasses import dataclass
from typing import Dict, Optional, Callable, List

from flask import (
    Blueprint,
    current_app,
    render_template,
    request,
    abort,
    url_for,
)

# -----------------------------------------------------------------------------
# Blueprint
# -----------------------------------------------------------------------------
menu_dev_bp = Blueprint(
    "menu_dev",
    __name__,
    url_prefix="/menu-dev",
    template_folder="../../templates",  # relative to this file's package root
)

# -----------------------------------------------------------------------------
# Data model and configuration
# -----------------------------------------------------------------------------
@dataclass(frozen=True)
class CarouselItem:
    key: str                 # URL-safe identifier (used in route & active state)
    title: str               # Display name
    template: str            # Jinja template path (relative to templates/)
    endpoint: str            # Flask endpoint name (unique within blueprint)
    icon: str                # Optional icon name/class for UI (safe string)
    include_in_carousel: bool = True

# Central source of truth; adding an item here registers a route automatically.
CAROUSEL_ITEMS: Dict[str, CarouselItem] = {
    # Existing
    "recipe-coster": CarouselItem(
        key="recipe-coster",
        title="Recipe Coster",
        template="recipe/recipe_coster/coster.html",
        endpoint="recipe_coster",
        icon="fa-calculator",
    ),
    # Newly added (per requirements)
    "recipe-generator": CarouselItem(
        key="recipe-generator",
        title="Recipe Generator",
        template="recipe/recipe_generator/generator.html",
        endpoint="recipe_generator",
        icon="fa-wand-magic-sparkles",
    ),
    "recipe-search": CarouselItem(
        key="recipe-search",
        title="Recipe Search",
        template="recipe/recipe_search/search.html",
        endpoint="recipe_search",
        icon="fa-magnifying-glass",
    ),
    # Planner "section" uses a dedicated handler with tab support
    "menu-planner": CarouselItem(
        key="menu-planner",
        title="Menu Planner",
        template="menu_development/planner/mp_dashboard.html",
        endpoint="menu_planner",
        icon="fa-list-check",
    ),
}

# Planner subtabs (active tab is controlled via querystring `?tab=...`)
PLANNER_TABS: List[str] = [
    "specials",
    "canapes",
    "functions-events",       # URL key form
]

# -----------------------------------------------------------------------------
# Utilities
# -----------------------------------------------------------------------------
def _template_exists(template_path: str) -> bool:
    """
    Verify the template is resolvable by Jinja. Returns False if not found.
    """
    try:
        # jinja_loader.get_source raises TemplateNotFound if missing
        current_app.jinja_loader.get_source(current_app.jinja_env, template_path)
        return True
    except Exception:  # TemplateNotFound or loader not available
        return False


def _validate_config_or_abort() -> None:
    """
    Ensure all configured carousel templates are resolvable at runtime.
    Abort early with 500 to surface misconfiguration in non-dev environments.
    """
    missing = [c for c in CAROUSEL_ITEMS.values() if not _template_exists(c.template)]
    if missing:
        details = ", ".join(f"{m.key} -> {m.template}" for m in missing)
        current_app.logger.error(
            "menu_dev: missing templates for: %s", details
        )
        abort(500, description=f"Menu Development misconfiguration: {details}")


def _carousel_context(active_key: Optional[str] = None) -> Dict:
    """
    Build the context dict used by dashboard and item pages.
    """
    items = [
        {
            "key": c.key,
            "title": c.title,
            "icon": c.icon,
            "href": url_for(f"menu_dev.{c.endpoint}"),
            "active": c.key == active_key,
            "visible": c.include_in_carousel,
        }
        for c in CAROUSEL_ITEMS.values()
        if c.include_in_carousel
    ]
    return {"carousel_items": items, "active_key": active_key}


def _register_simple_route(item: CarouselItem) -> None:
    """
    Register a simple GET route that just renders its template and
    passes the carousel context.
    """
    @functools.wraps(render_template)
    def _view():
        from datetime import datetime

        # Calculate time-based context for welcome message
        now = datetime.now()
        current_time = now.strftime("%I:%M %p")
        hour, minute = now.hour, now.minute
        minutes_since_midnight = hour * 60 + minute

        if 240 <= minutes_since_midnight < 690:
            time_based_greeting = "Good Morning"
        elif 690 <= minutes_since_midnight < 1020:
            time_based_greeting = "Good Afternoon"
        else:
            time_based_greeting = "Good Evening"

        ctx = _carousel_context(active_key=item.key)
        ctx.update({
            'current_time': current_time,
            'time_based_greeting': time_based_greeting,
        })
        return render_template(item.template, **ctx)

    menu_dev_bp.add_url_rule(
        rule=f"/{item.key}",
        endpoint=item.endpoint,
        view_func=_view,
        methods=["GET"],
    )

# -----------------------------------------------------------------------------
# Dashboard
# -----------------------------------------------------------------------------
@menu_dev_bp.route("/", methods=["GET"])
def dashboard():
    """
    Menu Development dashboard.

    Template: templates/menu_development/menu_dev_dashboard.html
    """
    _validate_config_or_abort()
    # Dashboard can optionally highlight a requested item via ?active=<key>
    active = request.args.get("active")
    if active and active not in CAROUSEL_ITEMS:
        active = None
    ctx = _carousel_context(active_key=active)
    return render_template("menu_development/menu_dev_dashboard.html", **ctx)

# -----------------------------------------------------------------------------
# Menu Planner (with sub-tabs)
# -----------------------------------------------------------------------------
@menu_dev_bp.route("/menu-planner", methods=["GET"])
def menu_planner():
    """
    Unified planner route that hosts multiple active tabs inside the same
    mp_dashboard.html template.

    Querystring:
      - ?tab=specials|canapes|functions-events   (defaults to "specials")
    """
    _validate_config_or_abort()

    raw_tab = request.args.get("tab", "specials").strip().lower()
    tab = raw_tab if raw_tab in PLANNER_TABS else "specials"

    # Map URL key -> template fragment IDs (if your Jinja uses them)
    fragment_ids = {
        "specials": "tab-specials",
        "canapes": "tab-canapes",
        "functions-events": "tab-functions",
    }

    ctx = _carousel_context(active_key="menu-planner")
    ctx.update(
        active_tab=tab,
        active_fragment_id=fragment_ids.get(tab, "tab-specials"),
        planner_tabs=PLANNER_TABS,
    )

    template = CAROUSEL_ITEMS["menu-planner"].template
    return render_template(template, **ctx)

# -----------------------------------------------------------------------------
# Auto-register simple carousel items
# -----------------------------------------------------------------------------
def _auto_register() -> None:
    """
    Auto-register all carousel items except those that have specialized handlers.
    """
    specialized = {"menu_planner"}  # endpoints with explicit view functions

    for item in CAROUSEL_ITEMS.values():
        if item.endpoint in specialized:
            continue
        _register_simple_route(item)


_auto_register()

# -----------------------------------------------------------------------------
# Public hook for application factory
# -----------------------------------------------------------------------------
def init_app(app) -> None:
    """
    Register blueprint with the application factory.

    Usage (in app/__init__.py):

        from app.routes.menu_dev.menu_dev_routes import menu_dev_bp
        app.register_blueprint(menu_dev_bp)

    Or call `init_app(app)` to centralize health checks prior to registration.
    """
    # Pre-flight template validation when app starts
    with app.app_context():
        _validate_config_or_abort()

    # Register blueprint if not already registered
    if "menu_dev" not in app.blueprints:
        app.register_blueprint(menu_dev_bp)

