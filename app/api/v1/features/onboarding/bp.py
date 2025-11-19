# ============================================================================
#          app/api/v1/features/onboarding/bp.py
#                 Onboarding Blueprint Definition
# ============================================================================

"""
Onboarding Blueprint

Provides API endpoints for onboarding companies, venues, and employees.

Routes:
- POST /api/v1/onboarding/company - Register new company
- POST /api/v1/onboarding/venue - Add venue to company
- POST /api/v1/onboarding/employee - Onboard new employee

Security:
- CSRF protection via Flask-WTF
- Authentication required for venue and employee onboarding
- Authorization checks based on role permissions
"""

from flask import Blueprint

# Create blueprint
onboarding_bp = Blueprint(
    "onboarding",
    __name__,
    url_prefix="/api/v1/onboarding",
)

# Import routes to register them with the blueprint
from .routes import company_routes, venue_routes, employee_routes, utility_routes  # noqa: F401, E402


def init_app(app):
    """
    Initialize the onboarding blueprint with the Flask app.

    Args:
        app: Flask application instance
    """
    app.register_blueprint(onboarding_bp)


# Export for auto-discovery
__all__ = ["onboarding_bp", "init_app"]
