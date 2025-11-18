# app/modules/auth/permissions_system_module.py
"""
permissions_system_module.py
----------------------------

Production-ready permissions system module for the auth domain.

This module defines a PermissionSystem class that holds permission configurations
for role classifications (Employee → Executive Management). It is designed to be
picked up by the app's "modules registry" via auto-discover/auto-register logic.

Exports:
    - PermissionSystem
    - register(app): Optional runtime hook for the modules registry
    - get_metadata(): Introspection helper for registries/admin screens
    - __module_name__, __version__

Notes:
    • No I/O at import time (registry-safe).
    • Pure-Python logic (no Flask/Mongo dependencies).
    • Logging is namespaced to this module.
"""

from __future__ import annotations

from typing import Dict, Any
import logging

# ---- Registry metadata (used by modules_registry) ----------------------------

__module_name__ = "modules.auth.permissions_system"
__version__ = "1.0.0"
__module_tag__ = "auth"          # optional: domain tag
__module_description__ = "Role/permission map and helpers for access control."

__all__ = [
    "PermissionSystem",
    "register",
    "get_metadata",
    "__module_name__",
    "__version__",
]

logger = logging.getLogger(__name__)


# ---- Core implementation -----------------------------------------------------

class PermissionSystem:
    """
    Centralized role → permissions map with convenience helpers.

    Usage:
        ps = PermissionSystem()
        employee_perms = ps.get_permissions("employee")
        if ps.has_permission("employee", "Approve timesheets"):
            ...
    """

    def __init__(self) -> None:
        # Define permissions for each role classification.
        # Higher-level roles form supersets of lower-level permissions.
        # Keep keys lowercased for stable lookup.
        self.permissions: Dict[str, Dict[str, bool]] = {
            "employee": {
                "View shifts": True,
                "Start shifts": True,
                "Clock in and out": True,
                "Manage tasks": True,
                "Post to news feed": True,
                "Schedule team members": False,
                "Approve timesheets": False,
                "Approve leave requests": False,
                "Create journals": False,
                "Add/edit team members": False,
                "View team member costs": False,
                "Export timesheets": False,
                "Access reports": False,
                "Set up Kiosk": False,
                "Manage integrations": False,
                "Edit locations": False,
                "Create locations": False,
                "Onboard new hire": False,
                "View and manage documents": False,
                "View and hire candidates": False,
            },
            "sub-dept manager": {
                "View shifts": True,
                "Start shifts": True,
                "Clock in and out": True,
                "Manage tasks": True,
                "Post to news feed": True,
                "Schedule team members": True,  # within sub-department
                "Approve timesheets": False,
                "Approve leave requests": False,
                "Create journals": False,
                "Add/edit team members": False,
                "View team member costs": False,
                "Export timesheets": False,
                "Access reports": False,
                "Set up Kiosk": False,
                "Manage integrations": False,
                "Edit locations": False,
                "Create locations": False,
                "Onboard new hire": False,
                "View and manage documents": False,
                "View and hire candidates": False,
            },
            "management": {
                "View shifts": True,
                "Start shifts": True,
                "Clock in and out": True,
                "Manage tasks": True,
                "Post to news feed": True,
                "Schedule team members": True,
                "Approve timesheets": True,
                "Approve leave requests": True,
                "Create journals": False,
                "Add/edit team members": False,
                "View team member costs": True,
                "Export timesheets": False,
                "Access reports": False,
                "Set up Kiosk": False,
                "Manage integrations": False,
                "Edit locations": False,
                "Create locations": False,
                "Onboard new hire": False,
                "View and manage documents": False,
                "View and hire candidates": False,
            },
            "dept manager": {
                "View shifts": True,
                "Start shifts": True,
                "Clock in and out": True,
                "Manage tasks": True,
                "Post to news feed": True,
                "Schedule team members": True,
                "Approve timesheets": True,
                "Approve leave requests": True,
                "Create journals": True,
                "Add/edit team members": True,
                "View team member costs": True,
                "Export timesheets": True,
                "Access reports": True,
                "Set up Kiosk": False,
                "Manage integrations": False,
                "Edit locations": False,
                "Create locations": False,
                "Onboard new hire": False,
                "View and manage documents": False,
                "View and hire candidates": False,
            },
            "senior management": {
                "View shifts": True,
                "Start shifts": True,
                "Clock in and out": True,
                "Manage tasks": True,
                "Post to news feed": True,
                "Schedule team members": True,
                "Approve timesheets": True,
                "Approve leave requests": True,
                "Create journals": True,
                "Add/edit team members": True,
                "View team member costs": True,
                "Export timesheets": True,
                "Access reports": True,
                "Set up Kiosk": True,
                "Manage integrations": True,
                "Edit locations": True,
                "Create locations": True,
                "Onboard new hire": True,
                "View and manage documents": True,
                "View and hire candidates": False,  # still may be limited
            },
            "executive management": {
                "View shifts": True,
                "Start shifts": True,
                "Clock in and out": True,
                "Manage tasks": True,
                "Post to news feed": True,
                "Schedule team members": True,
                "Approve timesheets": True,
                "Approve leave requests": True,
                "Create journals": True,
                "Add/edit team members": True,
                "View team member costs": True,
                "Export timesheets": True,
                "Access reports": True,
                "Set up Kiosk": True,
                "Manage integrations": True,
                "Edit locations": True,
                "Create locations": True,
                "Onboard new hire": True,
                "View and manage documents": True,
                "View and hire candidates": True,
            },
        }

    # --- public API -----------------------------------------------------------

    def get_permissions(self, classification: str) -> Dict[str, bool]:
        """
        Return the permission dictionary for the given role classification.
        Unknown roles return an empty dict.
        """
        key = _normalize_role(classification)
        perms = self.permissions.get(key, {})
        logger.debug("Permissions for '%s': %s", key, perms)
        return perms

    def has_permission(self, classification: str, permission: str) -> bool:
        """
        Check whether the given role classification has the specified permission.
        """
        allowed = self.get_permissions(classification).get(permission, False)
        logger.debug(
            "Permission check for '%s' on '%s': %s", classification, permission, allowed
        )
        return allowed

    def set_permissions(self, classification: str, permissions_dict: Dict[str, bool]) -> None:
        """
        Set (or replace) the permissions for the given role classification.
        """
        key = _normalize_role(classification)
        self.permissions[key] = dict(permissions_dict or {})
        logger.info("Permissions updated for '%s'.", key)

    def add_permission(self, classification: str, permission: str, value: bool) -> None:
        """
        Add or update a single permission for the given role classification.
        """
        key = _normalize_role(classification)
        self.permissions.setdefault(key, {})
        self.permissions[key][permission] = bool(value)
        logger.info("Permission '%s' set to %s for role '%s'.", permission, value, key)


# ---- Helpers ----------------------------------------------------------------

def _normalize_role(classification: str) -> str:
    """
    Normalize a role string for map lookup. Lowercase and strip whitespace.
    """
    return (classification or "").lower().strip()


# ---- Optional registry hook(s) ----------------------------------------------

def register(app) -> None:
    """
    Optional runtime hook invoked by the modules registry after import.

    Keeps side-effects minimal: logs module registration and optionally
    attaches a singleton PermissionSystem to `app.extensions` for reuse.
    """
    try:
        app.logger.info(
            "[modules] registered: %s (v%s)", __module_name__, __version__
        )
        ext_key = "permissions_system"
        # Attach a singleton instance for convenient reuse elsewhere
        exts = getattr(app, "extensions", None)
        if exts is None:
            setattr(app, "extensions", {})
            exts = app.extensions
        if ext_key not in exts:
            exts[ext_key] = PermissionSystem()
            app.logger.debug("Initialized app.extensions['%s']", ext_key)
    except Exception:  # keep registry resilient
        logger.exception("Error during permissions_system_module.register()")


def get_metadata() -> Dict[str, Any]:
    """
    Introspection helper (safe to call by registry or admin UI).
    """
    return {
        "module": __module_name__,
        "version": __version__,
        "tag": __module_tag__,
        "description": __module_description__,
        "exported": list(__all__),
    }


# ---- Local smoke test (never triggered by registry imports) ------------------

if __name__ == "__main__":
    # Simple sanity test; not executed during normal app runtime.
    import pprint

    ps = PermissionSystem()
    logger.info("Employee Permissions:")
    pprint.plogger.info(ps.get_permissions("employee"))

    logger.info("\nExecutive Management Permissions:")
    pprint.plogger.info(ps.get_permissions("executive management"))

    logger.info("\nDoes 'employee' have 'Approve timesheets'?")
    logger.info(ps.has_permission("employee", "Approve timesheets"))

    logger.info("\nDoes 'executive management' have 'Approve timesheets'?")
    logger.info(ps.has_permission("executive management", "Approve timesheets"))
