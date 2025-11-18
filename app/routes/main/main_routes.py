# -*- coding: utf-8 -*-
# ============================================================================
#                     app/routes/main/main_routes.py
#               Main Application Routes - Landing Page & Core Routes
# ============================================================================
"""
Main application routes for landing page and core functionality.

This module provides:
- Root route (/) - Login/authentication landing page
- Health check endpoints for monitoring
- Auto-discovered and registered by app.registries.routes.routes_registry

Route Structure:
    GET  /            -> Login page (templates/index.html)
    GET  /health      -> Health check endpoint
    GET  /ping        -> Simple ping endpoint
"""
from flask import Blueprint, render_template, redirect, url_for, session
import logging

# ============================================================================
# Blueprint Metadata (for routes registry auto-discovery)
# ============================================================================

__bpname__ = "main"
__bpprefix__ = None  # No prefix - routes at root level
__bptag__ = "core"
__bpdescription__ = "Main application routes - landing page and health checks"
__version__ = "1.0.0"

# ============================================================================
# Logger
# ============================================================================

logger = logging.getLogger(__name__)

# ============================================================================
# Blueprint Definition
# ============================================================================

main_bp = Blueprint(
    'main',
    __name__,
    url_prefix=None  # No prefix - serves at root level
)

# ============================================================================
# Routes
# ============================================================================

@main_bp.route('/')
def index():
    """
    Landing page route - serves the login/authentication page.

    Behavior:
        - If user is already authenticated (active session), redirects to dashboard
        - Otherwise, renders the login page (templates/index.html)

    Returns:
        - Redirect to dashboard if authenticated
        - Rendered login template if not authenticated

    Template:
        templates/index.html - Beautiful login page with:
            - Payroll ID & password login
            - Google OAuth integration
            - "Le Repertoire" branding
    """
    # Check if user is already authenticated
    if 'user' in session:
        user_id = session.get('user', {}).get('payroll_id', 'unknown')
        logger.info(f"Authenticated user {user_id} accessing root, redirecting to dashboard")
        # Redirect to dashboard if already logged in
        return redirect(url_for('auth_bp.dashboard'))

    # Render login page for unauthenticated users
    logger.debug("Rendering index.html login page for unauthenticated visitor")
    return render_template('index.html')


@main_bp.route('/health')
def health():
    """
    Health check endpoint for monitoring and load balancers.

    Used by:
        - Docker health checks
        - Kubernetes liveness/readiness probes
        - Load balancers (AWS ALB, nginx, etc.)
        - Uptime monitoring services

    Returns:
        JSON response with status and service name

    Example Response:
        {
            "status": "healthy",
            "service": "MyLocalFoodie"
        }

    Status Codes:
        200 - Service is healthy and operational
    """
    return {
        'status': 'healthy',
        'service': 'MyLocalFoodie',
        'version': __version__
    }, 200


@main_bp.route('/ping')
def ping():
    """
    Simple ping endpoint for quick availability checks.

    Minimal overhead endpoint for rapid response checks.
    Useful for scripts, monitoring, and quick status verification.

    Returns:
        Plain text "pong" response

    Example:
        $ curl http://localhost:5000/ping
        pong

    Status Codes:
        200 - Service is responding
    """
    return 'pong', 200


# ============================================================================
# Blueprint Export (for routes registry auto-discovery)
# ============================================================================

def get_blueprint() -> Blueprint:
    """
    Get the main blueprint for routes registry auto-registration.

    This function is called by app.registries.routes.routes_registry
    during auto-discovery to obtain the blueprint instance.

    Returns:
        Flask Blueprint instance configured with main routes
    """
    return main_bp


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
    logger.info(f"Main routes registered: / (login), /health, /ping")


# ============================================================================
# Exports
# ============================================================================

__all__ = ['main_bp', 'get_blueprint', 'register_blueprint']
