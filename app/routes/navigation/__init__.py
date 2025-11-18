# app/routes/navigation/__init__.py
"""
Navigation package

Exposes the sidebar navigation blueprint for auto-discovery/registration.
This package is import-safe and does not execute app logic at import time.

Conventions respected:
- Auto-discovery looks for *_routes.py files
- Blueprint variable uses '-bp' suffix (sidebar_bp)
- Module-level BLUEPRINT_METADATA is available for registries
"""

from __future__ import annotations

from .sidebar_routes import sidebar_bp, BLUEPRINT_METADATA  # noqa: F401

__all__ = ["sidebar_bp", "BLUEPRINT_METADATA"]

__version__ = "1.0.0"


def get_blueprint():
    """
    Optional helper for registries that expect a callable returning the blueprint.
    Safe to use from auto-registration systems.
    """
    return sidebar_bp


def register(app):
    """
    Optional convenience for application factories that do not use the
    auto-register registry. Import-safe; idempotent on repeated calls.

    Example:
        from app.routes.navigation import register as register_navigation
        register_navigation(app)
    """
    # Avoid duplicate registration: Flask tracks blueprint names in app.blueprints
    if sidebar_bp.name not in app.blueprints:
        app.register_blueprint(sidebar_bp)
    return app
