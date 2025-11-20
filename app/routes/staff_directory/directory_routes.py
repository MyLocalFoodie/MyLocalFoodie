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
from flask import Blueprint, render_template, request, jsonify, session
from models import get_db
from app.services.staff_directory.directory_services import DirectoryService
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


@staff_directory_bp.route('/people')
@staff_directory_bp.route('/directory/people')
def people_directory():
    """
    Main people directory view with role-based access control.

    Displays employee directory based on user's role and permissions:
    - Executive/Senior Management: Business-wide directory
    - Other roles: Work area-specific directory

    Returns:
        Rendered template with employee data and role-based configuration
    """
    user_role = session.get('user_role')
    user_id = session.get('user_id')

    directory_service = DirectoryService()

    # Get employee data based on role
    if user_role in ['Executive Management', 'Senior Management']:
        employees, error = directory_service.get_business_directory(
            user_role=user_role,
            business_id=session.get('business_id')
        )
    else:
        # For other roles, only show work area directory
        employees, error = directory_service.get_work_area_directory(
            session.get('work_area_id')
        )

    if error:
        logger.error(f"Error fetching directory data: {error}")
        return render_template('errors/500.html', error=error), 500

    # Define visible columns based on role
    visible_columns = {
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

    return render_template(
        'staff_directory/directory_base.html',
        employees=employees,
        user_role=user_role,
        user_id=user_id,
        visible_columns=visible_columns.get(user_role, visible_columns['default']),
        can_edit=user_role == 'Executive Management'
    )


@staff_directory_bp.route('/employee/<employee_id>')
@staff_directory_bp.route('/directory/employee/<employee_id>')
def employee_profile(employee_id):
    """
    Employee profile view with role-based access control.

    Args:
        employee_id: Unique identifier for the employee

    Returns:
        Rendered employee profile template or error page

    Access Control:
        - Requires Senior Management or higher
        - Edit permissions only for Executive Management
    """
    user_role = session.get('user_role')
    user_id = session.get('user_id')

    if user_role not in ['Executive Management', 'Senior Management']:
        return render_template('errors/403.html'), 403

    directory_service = DirectoryService()

    # Check if user can edit this profile
    can_edit = False
    if user_role == 'Executive Management':
        can_edit = directory_service.can_edit_employee(user_role, user_id, employee_id)

    # Get employee data
    db = get_db()
    employee = db.users.find_one({'user_id': employee_id})

    if not employee:
        return render_template('errors/404.html'), 404

    # Filter visible sections based on role
    visible_sections = {
        'Executive Management': ['all'],
        'Senior Management': ['personal', 'contact', 'work_details', 'leave_entitlements'],
        'Management': ['personal', 'contact', 'work_details'],
        'default': ['personal', 'contact']
    }

    return render_template(
        'staff_directory/employee_profile.html',
        employee=employee,
        user_role=user_role,
        can_edit=can_edit,
        visible_sections=visible_sections.get(user_role, visible_sections['default'])
    )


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
    user_role = session.get('user_role')
    requested_columns = request.json.get('columns', [])

    # Define allowed columns per role
    allowed_columns = {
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

    # Filter requested columns based on permissions
    permitted_columns = [
        col for col in requested_columns
        if col in allowed_columns.get(user_role, allowed_columns['default'])
    ]

    return jsonify({
        'permitted_columns': permitted_columns
    })


# ============================================================================
# Health Check
# ============================================================================

@staff_directory_bp.route('/health')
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
