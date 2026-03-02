# -*- coding: utf-8 -*-
# ============================================================================
#                       app/routes/allergens/__init__.py
#                   Allergen Routes Package Initialization
# ============================================================================
"""
Allergen application routes package.

Routes are auto-discovered and registered by app.registries.routes.routes_registry.
"""

from .allergen_routes import allergen_bp, get_blueprint

__all__ = ['allergen_bp', 'get_blueprint']
