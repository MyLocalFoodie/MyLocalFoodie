# ============================================================================
#   app/config/gunicorn/__init__.py
#   Lightweight package shim + registry-friendly exports
# ============================================================================

from __future__ import annotations

# Re-export the Gunicorn configuration module surface so that the
# project's config registry can auto-discover and introspect this package
# without needing to import internal application code.
from .gunicorn_config import (  # type: ignore
    CONFIG_NAMESPACE,
    CONFIG_PRIORITY,
    CONFIG_VERSION,
    CONFIGS,
    validate_config,
    register_config,
)

__all__ = [
    "CONFIG_NAMESPACE",
    "CONFIG_PRIORITY",
    "CONFIG_VERSION",
    "CONFIGS",
    "validate_config",
    "register_config",
]

