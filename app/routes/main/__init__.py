# -*- coding: utf-8 -*-
# ============================================================================
#                       app/routes/main/__init__.py
#                   Main Routes Package Initialization
# ============================================================================
"""
Main application routes package.

This package contains the core routes for the application:
- Landing page (login/authentication)
- Health check endpoints
- System status endpoints

Routes are auto-discovered and registered by app.registries.routes.routes_registry.
"""

from .main_routes import main_bp, get_blueprint

__all__ = ['main_bp', 'get_blueprint']
