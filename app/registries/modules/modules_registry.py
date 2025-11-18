# ============================================================================ #
#               app/registries/modules/modules_registry.py
#      Global Modules Registry for auto-discovery of service modules
# ============================================================================ #
"""
Modules Registry

Provides discovery and import utilities for all submodules under `app/modules/`.
This system mirrors the behavior of the blueprint, config, and models registries,
ensuring every modular feature (e.g., auth, payroll, analytics) is dynamically
discovered and made available to the application.

Key Capabilities:
  - Auto-discovers all subpackages in `app/modules/`
  - Imports and registers module references
  - Exposes module metadata for runtime diagnostics
  - Safe import (no I/O or DB connection at import time)
"""

from __future__ import annotations

import importlib
import logging
import pkgutil
from typing import Dict, Any, List, Set

logger = logging.getLogger(__name__)

# Registry identity metadata
__registry_name__ = "modules_registry"
__version__ = "1.0.0"
__namespace__ = "modules"

# Global idempotency guard
_seen: Set[str] = set()


# -----------------------------------------------------------------------------
# Discovery & Import Modules
# -----------------------------------------------------------------------------

def discover_modules(namespace: str = "app.modules") -> List[str]:
    """
    Discover subpackages under the given namespace (default: app.modules).
    Results are sorted for determinism.

    Returns:
        List[str]: fully qualified import paths of submodules.
    """
    try:
        pkg = importlib.import_module(namespace)
        # Sort for deterministic order
        discovered = sorted([
            mod.name for mod in pkgutil.iter_modules(pkg.__path__, pkg.__name__ + ".")
            if mod.ispkg
        ])
        logger.debug("Discovered modules: %s", discovered)
        return discovered
    except Exception as exc:
        logger.error("Module discovery failed for %s: %s", namespace, exc)
        return []


def load_modules(namespace: str = "app.modules") -> Dict[str, Any]:
    """
    Dynamically import all discovered modules (idempotent).

    Returns:
        Dict[str, Any]: mapping of import path → loaded module reference.
    """
    loaded: Dict[str, Any] = {}
    for import_path in discover_modules(namespace):
        canonical_key = import_path
        if canonical_key in _seen:
            logger.info(
                f"[registry] component=modules action=load key={canonical_key} decision=dropped reason=already_seen"
            )
            continue

        try:
            module = importlib.import_module(import_path)
            _seen.add(canonical_key)
            loaded[import_path] = module
            logger.info(
                f"[registry] component=modules action=load key={canonical_key} decision=kept reason=new_registration"
            )
        except Exception as exc:
            logger.error(
                f"[registry] component=modules action=load key={canonical_key} decision=dropped reason=exception: {exc}"
            )
    return loaded


# -----------------------------------------------------------------------------
# Registry Metadata Interface
# -----------------------------------------------------------------------------

def get_registry_metadata() -> Dict[str, Any]:
    """Expose registry metadata for diagnostics and system introspection."""
    return {
        "name": __registry_name__,
        "version": __version__,
        "namespace": __namespace__,
        "discovery_fn": "discover_modules",
        "loader_fn": "load_modules",
    }


__all__ = [
    "discover_modules",
    "load_modules",
    "get_registry_metadata",
    "__registry_name__",
    "__version__",
    "__namespace__",
]
