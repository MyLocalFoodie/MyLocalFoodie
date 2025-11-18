# ============================================================================ #
#                 app/registries/modules/__init__.py
#      Package init: re-exports the modules registry public interface
# ============================================================================ #
"""
Modules Registry Package

This package exposes a lightweight, auto-discovery registry for service-style
modules living under `app/modules/*`.

It mirrors the other registries (blueprint/config/models/utils) and provides:
  - `discover_modules()` — enumerate import paths for subpackages in `app.modules`
  - `load_modules()`     — import and return those module objects
  - `get_registry_metadata()` — static metadata for diagnostics/health

No I/O or DB connections are performed at import time.
"""

from .modules_registry import (
    discover_modules,
    load_modules,
    get_registry_metadata,
    __registry_name__,
    __version__,
    __namespace__,
)

__all__ = [
    "discover_modules",
    "load_modules",
    "get_registry_metadata",
    "__registry_name__",
    "__version__",
    "__namespace__",
]
