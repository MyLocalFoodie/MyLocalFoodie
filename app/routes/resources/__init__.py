"""
app.routes.resources
Package initializer for the Resources route group.

This package exposes compatibility shims for the routes registry:
- Re-exports the module-level Blueprint (`bp`) and `get_blueprint()` from
  resources_routes.py so callers can import from the package root if desired.
- Provides package-level metadata that mirrors the routes module.

Discovery is performed on `resources_routes.py` (ends with `_routes.py`) by the
RoutesRegistry (see app/registries/routes/routes_registry.py). This __init__
does not need to be discovered; it exists for convenience imports and static
analysis.
"""

from __future__ import annotations

from .resources_routes import (  # noqa: F401
    bp,
    get_blueprint,
    register_blueprint,
    resource,
    compliance,
    employment,
    kitchen,
    restaurant,
    suppliers,
    venue,
    kitchen_butchery,
    kitchen_forms,
    kitchen_produce,
    restaurant_spirits,
    restaurant_wines,
)

# Package-level metadata (kept in sync with resources_routes.py)
__bpname__ = "resources"
__bpprefix__ = "/resources"
__bptag__ = "ui"
__bpdescription__ = "Resources dashboard and category routes"
__version__ = "1.0.0"

__all__ = [
    # Blueprint accessors
    "bp",
    "get_blueprint",
    "register_blueprint",
    # Root blueprint
    "resource",
    # Category blueprints
    "compliance",
    "employment",
    "kitchen",
    "restaurant",
    "suppliers",
    "venue",
    # Sub-blueprints (kitchen)
    "kitchen_butchery",
    "kitchen_forms",
    "kitchen_produce",
    # Sub-blueprints (restaurant)
    "restaurant_spirits",
    "restaurant_wines",
    # Metadata
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
    "__version__",
]
