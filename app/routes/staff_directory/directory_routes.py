# -*- coding: utf-8 -*-
# ============================================================================
#             app/routes/staff_directory/directory_routes.py
#        Staff Directory Routes - People Directory & Employee Profiles
# ============================================================================
"""
Staff Directory Routes

Handles all routing for the staff directory feature including:
- People directory view with role-based access control
- Employee profile view with detailed information
- Column toggle API for customizable table views
- Auto-discovered and registered by app.registries.routes.routes_registry

Route Structure:
    GET  /people                      -> People directory view
    GET  /directory/people             -> Alias for people directory
    GET  /employee/<employee_id>       -> Employee profile view
    GET  /directory/employee/<id>      -> Alias for employee profile
    POST /api/toggle-columns           -> Column visibility API
    GET  /health                       -> Health check endpoint
"""
from flask import Blueprint, redirect, render_template, request, jsonify, session, url_for
from app.services.profiles.profiles_services import NotAllowedError, ProfilesService
from app.services.staff_directory.directory_services import COMPANY_WIDE_TIERS, DirectoryService
import logging

# ============================================================================
# Blueprint Metadata (for routes registry auto-discovery)
# ============================================================================

__bpname__ = "staff_directory"
__bpprefix__ = None  # Routes use explicit paths
__bptag__ = "staff"
__bpdescription__ = "Staff directory routes - people directory and employee profiles"
__version__ = "1.0.0"

# ============================================================================
# Logger
# ============================================================================

logger = logging.getLogger(__name__)

# ============================================================================
# Blueprint Definition
# ============================================================================

staff_directory_bp = Blueprint(
    'staff_directory',
    __name__,
    url_prefix=None
)


# Directory columns each role tier may see
VISIBLE_COLUMNS = {
    'Executive Management': [
        'access', 'position', 'venue', 'work-area',
        'status', 'email', 'contact', 'payrates'
    ],
    'Senior Management': [
        'position', 'venue', 'work-area',
        'status', 'email', 'contact'
    ],
    'Management': [
        'position', 'work-area', 'status',
        'email', 'contact'
    ],
    'default': ['position', 'work-area', 'email', 'contact']
}


def _get_viewer(directory_service):
    """Look up the signed-in user's own record (None if signed out or unknown)."""
    return directory_service.get_viewer(session.get('user', {}).get('payroll_id'))


@staff_directory_bp.route('/people')
@staff_directory_bp.route('/directory/people')
def people_directory():
    """
    People directory.

    Executive and senior management see their whole company; everyone else sees
    their own work area. Signed-out visitors are sent to the login page.
    """
    if 'user' not in session:
        return redirect(url_for('auth_bp.login'))

    directory_service = DirectoryService()
    viewer = _get_viewer(directory_service)
    if not viewer:
        return render_template('errors/403.html'), 403

    return render_template(
        'staff_directory/directory_base.html',
        employees=directory_service.get_directory(viewer),
        visible_columns=VISIBLE_COLUMNS[viewer['tier']],
        can_view_profiles=viewer['tier'] in COMPANY_WIDE_TIERS
    )


@staff_directory_bp.route('/employee/<employee_id>')
@staff_directory_bp.route('/directory/employee/<employee_id>')
def employee_profile(employee_id):
    """
    Read-only employee profile, for executive and senior management.

    Args:
        employee_id: The employee's payroll ID. Employees of another company
            are reported as not found.
    """
    if 'user' not in session:
        return redirect(url_for('auth_bp.login'))

    directory_service = DirectoryService()
    viewer = _get_viewer(directory_service)
    if not viewer or viewer['tier'] not in COMPANY_WIDE_TIERS:
        return render_template('errors/403.html'), 403

    employee = directory_service.get_profile(viewer, employee_id)
    if not employee:
        return render_template('errors/404.html'), 404

    try:
        profile = ProfilesService(viewer['payroll_id']).get_profile(employee_id)
    except NotAllowedError:  # signed in before being made inactive
        return render_template('errors/403.html'), 403

    return render_template(
        'staff_directory/employee_profile.html',
        employee=employee,
        show_pay=viewer['tier'] == 'Executive Management',
        profile=profile
    )


@staff_directory_bp.route('/employee/<employee_id>/edit')
def edit_employee_profile(employee_id):
    """The page for changing someone's details. The API decides what can be changed."""
    if 'user' not in session:
        return redirect(url_for('auth_bp.login'))
    return render_template('settings/user/user_profile.html', payroll_id=employee_id)


@staff_directory_bp.route('/api/toggle-columns', methods=['POST'])
def toggle_columns():
    """
    API endpoint to validate column visibility permissions.

    Validates that requested columns are permitted for the user's role.

    Request Body:
        {
            "columns": ["column1", "column2", ...]
        }

    Returns:
        JSON response with permitted columns:
        {
            "permitted_columns": ["column1", "column2"]
        }
    """
    if 'user' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    viewer = _get_viewer(DirectoryService())
    allowed = VISIBLE_COLUMNS[viewer['tier'] if viewer else 'default']
    requested_columns = (request.get_json(silent=True) or {}).get('columns', [])
    permitted_columns = [col for col in requested_columns if col in allowed]

    return jsonify({
        'permitted_columns': permitted_columns
    })


# ============================================================================
# Health Check
# ============================================================================

@staff_directory_bp.route('/directory/health')
def health_check():
    """
    Health check endpoint for monitoring.

    Returns:
        JSON response with service status
    """
    return jsonify({
        'service': 'staff_directory',
        'status': 'healthy',
        'version': __version__
    })


# ============================================================================
# Blueprint Export (for routes registry auto-discovery)
# ============================================================================

def get_blueprint() -> Blueprint:
    """
    Get the staff directory blueprint for routes registry auto-registration.

    This function is called by app.registries.routes.routes_registry
    during auto-discovery to obtain the blueprint instance.

    Returns:
        Flask Blueprint instance configured with staff directory routes
    """
    return staff_directory_bp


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
    logger.info(f"Staff directory routes registered: /people, /employee/<id>, /api/toggle-columns, /health")


# ============================================================================
# Exports
# ============================================================================

__all__ = ['staff_directory_bp', 'get_blueprint', 'register_blueprint']
