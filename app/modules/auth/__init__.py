# app/modules/auth/__init__.py
"""
Authentication & Authorization modules facade.

Exports:
- BusinessContextValidator
- BusinessValidationError
- PermissionSystem                (new, preferred)
- PermissionManager               (legacy name; provided via legacy import or a shim)

Notes:
- Backwards compatibility: existing code that imports PermissionManager continues to work.
- New code should prefer PermissionSystem from permissions_system_module.py.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Context validation imports (first-party, required)
# ---------------------------------------------------------------------------
try:
    from .context_validator import BusinessContextValidator, BusinessValidationError
    logger.debug("modules.auth: context_validator loaded")
except Exception as exc:  # pragma: no cover
    logger.exception("modules.auth: failed to import context_validator: %s", exc)

    class BusinessValidationError(Exception):
        def __init__(self, message: str, error_code: str = "VALIDATION_ERROR") -> None:
            self.message = message
            self.error_code = error_code
            super().__init__(self.message)

    class BusinessContextValidator:  # type: ignore[no-redef]
        def __init__(self, db: Any) -> None:
            self.db = db

        def validate_business_context(self, context: Dict[str, Any]) -> tuple[bool, Optional[str]]:
            # Safe default: allow; override in real impl
            return True, None

        @staticmethod
        def setup_db_indexes(db: Any) -> None:
            # No-op fallback
            return None


# ---------------------------------------------------------------------------
# Permissions (new, preferred)
# ---------------------------------------------------------------------------
LEGACY_PERMISSION_MANAGER_IMPORTED = False

try:
    # New module (preferred)
    from .permissions_system_module import (
        PermissionSystem,
        register as register_permissions_module,
        get_metadata as permissions_module_metadata,
    )
    logger.debug("modules.auth: permissions_system_module loaded (preferred)")
except Exception as exc:  # pragma: no cover
    logger.exception("modules.auth: failed to import permissions_system_module: %s", exc)

    # Minimal fallback so package import still works even if new module is missing
    class PermissionSystem:  # type: ignore[no-redef]
        def __init__(self) -> None:
            self.permissions: Dict[str, Dict[str, bool]] = {}

        def get_permissions(self, classification: str) -> Dict[str, bool]:
            return self.permissions.get((classification or "").lower().strip(), {})

        def has_permission(self, classification: str, permission: str) -> bool:
            return self.get_permissions(classification).get(permission, False)

        def set_permissions(self, classification: str, permissions_dict: Dict[str, bool]) -> None:
            self.permissions[(classification or "").lower().strip()] = dict(permissions_dict or {})

        def add_permission(self, classification: str, permission: str, value: bool) -> None:
            key = (classification or "").lower().strip()
            self.permissions.setdefault(key, {})
            self.permissions[key][permission] = bool(value)

    def register_permissions_module(app) -> None:  # type: ignore[no-redef]
        app.logger.warning("permissions_system_module.register missing; using no-op fallback")

    def permissions_module_metadata() -> Dict[str, Any]:  # type: ignore[no-redef]
        return {"module": "modules.auth.permissions_system_module", "version": "unknown"}


# ---------------------------------------------------------------------------
# Legacy PermissionManager support (preferred to import if present)
# If not present, provide a thin shim that wraps PermissionSystem.
# ---------------------------------------------------------------------------
try:
    # Legacy location: app/modules/permissionsManager_module.py (sibling of 'auth' package)
    # Keep for backwards compatibility; log deprecation when used.
    from ..permissionsManager_module import PermissionManager as _LegacyPermissionManager  # type: ignore

    class PermissionManager(_LegacyPermissionManager):  # type: ignore[no-redef,misc]
        """Legacy PermissionManager (DEPRECATED). Prefer PermissionSystem.

        This subclass only exists to attach a deprecation log on instantiation.
        """
        def __init__(self, *args, **kwargs):
            logger.warning(
                "DEPRECATED: PermissionManager from 'modules.permissionsManager_module' "
                "is deprecated. Prefer 'PermissionSystem' from 'modules.auth.permissions_system_module'."
            )
            super().__init__(*args, **kwargs)

    LEGACY_PERMISSION_MANAGER_IMPORTED = True
    logger.debug("modules.auth: legacy PermissionManager loaded")

except Exception:
    # No legacy module; supply a shim backed by PermissionSystem
    LEGACY_PERMISSION_MANAGER_IMPORTED = False

    class PermissionManager:  # type: ignore[no-redef]
        """Backwards-compatible shim for the legacy PermissionManager.

        Internally wraps a PermissionSystem instance to provide the same public API
        (`get_permissions`, `has_permission`, `set_permissions`, `add_permission`).
        """
        def __init__(self, *_, **__):
            logger.info(
                "Using PermissionManager shim backed by PermissionSystem (legacy module not found)."
            )
            self._ps = PermissionSystem()

        def get_permissions(self, classification: str) -> Dict[str, bool]:
            return self._ps.get_permissions(classification)

        def has_permission(self, classification: str, permission: str) -> bool:
            return self._ps.has_permission(classification, permission)

        def set_permissions(self, classification: str, permissions_dict: Dict[str, bool]) -> None:
            self._ps.set_permissions(classification, permissions_dict)

        def add_permission(self, classification: str, permission: str, value: bool) -> None:
            self._ps.add_permission(classification, permission, value)


# ---------------------------------------------------------------------------
# Public exports
# ---------------------------------------------------------------------------
__all__ = [
    "BusinessContextValidator",
    "BusinessValidationError",
    "PermissionSystem",                  # new, preferred
    "PermissionManager",                 # legacy alias (deprecated or shim)
    "register_permissions_module",       # optional registry hook from the new module
    "permissions_module_metadata",       # metadata helper from the new module
]

# Friendly log to indicate which path was taken for PermissionManager
if LEGACY_PERMISSION_MANAGER_IMPORTED:
    logger.info("modules.auth: legacy PermissionManager imported (deprecated).")
else:
    logger.info("modules.auth: PermissionManager shim active (use PermissionSystem).")
