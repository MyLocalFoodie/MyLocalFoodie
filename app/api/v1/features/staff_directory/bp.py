"""
Staff Directory Blueprint
Provides employee directory and profile management with role-based access control.
"""

from flask import Blueprint
from typing import Optional

# Blueprint metadata for registry
__bpname__ = "feature_staff_directory"
__bpprefix__ = "/api/v1/staff-directory"
__bptag__ = "Staff Directory"
__bpdescription__ = "Employee directory and profile management with RBAC"

# Create the blueprint
staff_directory_bp = Blueprint(
    __bpname__,
    __name__,
    template_folder='templates',
    static_folder='static',
    url_prefix=__bpprefix__
)


def get_blueprint() -> Blueprint:
    """
    Get the staff directory blueprint instance.

    This function is called by the blueprint registry to retrieve the blueprint.

    Returns:
        Blueprint: The staff_directory blueprint instance
    """
    # Import routes to register them with the blueprint
    from .routes import directory_routes

    return staff_directory_bp


# Export blueprint directly for manual registration if needed
blueprint = staff_directory_bp

__all__ = [
    "get_blueprint",
    "staff_directory_bp",
    "blueprint",
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
]
