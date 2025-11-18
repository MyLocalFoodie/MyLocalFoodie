# app/models/resources/__init__.py
# =============================================================================
# Package init for resources models (MongoEngine).
# - Lightweight, no DB I/O at import time.
# - Compatible with auto-discover/auto-register registry.
# - Aggregates submodule models (e.g., allergens_models).
# =============================================================================

from __future__ import annotations

import importlib
import logging
from typing import Iterable, List, Sequence, Type, Optional

try:  # mongoengine is optional at import type checks
    from mongoengine import Document  # type: ignore
except Exception:  # pragma: no cover
    Document = object  # type: ignore[misc,assignment]

logger = logging.getLogger(__name__)

__pkgname__ = "app.models.resources"
__models_tag__ = "resources"
__version__ = "1.0.0"

# List *_models modules that belong to this package.
# Keep names without extension; use relative imports.
_SUBMODULES: Sequence[str] = (
    "allergens_models",
)

def _load_submodule(name: str):
    """
    Import a submodule safely (no import-time DB I/O).
    Returns the module or None on failure (with a warning).
    """
    try:
        return importlib.import_module(f".{name}", __pkgname__)
    except Exception as exc:  # pragma: no cover
        logger.warning("resources.__init__: failed to import submodule '%s': %s", name, exc, exc_info=True)
        return None


def _collect_models_from(module) -> List[Type[Document]]:
    """
    Collect model classes exported by a submodule using either:
      - module.__models__ (Sequence[type[Document]]), or
      - module.get_models() -> Sequence[type[Document]]
    Returns an empty list if neither is available.
    """
    models: List[Type[Document]] = []
    if module is None:
        return models

    # Preferred explicit export
    submods = getattr(module, "__models__", None)
    if isinstance(submods, (list, tuple)):
        models.extend([m for m in submods if isinstance(m, type)])

    # Fallback callable
    if not models:
        getter = getattr(module, "get_models", None)
        if callable(getter):
            try:
                for m in getter() or []:
                    if isinstance(m, type):
                        models.append(m)
            except Exception as exc:  # pragma: no cover
                logger.warning("resources.__init__: get_models() failed on %s: %s", module.__name__, exc, exc_info=True)

    return models


def get_models() -> Sequence[Type[Document]]:
    """
    Package-level registry hook.
    Returns a combined list of all Document classes provided by submodules.
    No side effects (no DB connections, no indexing).
    """
    out: List[Type[Document]] = []
    for name in _SUBMODULES:
        mod = _load_submodule(name)
        out.extend(_collect_models_from(mod))
    return tuple(out)


def register_models(app: Optional[object] = None) -> None:
    """
    Optional package-level registration hook.
    Invokes each submodule's register_models(app) if present.
    Keep fast & idempotent (at most ensure_indexes()).
    """
    for name in _SUBMODULES:
        mod = _load_submodule(name)
        if mod is None:
            continue
        hook = getattr(mod, "register_models", None)
        if callable(hook):
            try:
                hook(app)
            except Exception as exc:  # pragma: no cover
                logger.warning("resources.register_models: submodule '%s' hook failed: %s", name, exc, exc_info=True)

    # Log via app.logger if available; else fallback.
    msg = f"resources models registered (v{__version__})"
    if app and hasattr(app, "logger"):
        app.logger.info(msg)
    else:
        logger.info(msg)


__all__ = [
    "__pkgname__",
    "__models_tag__",
    "__version__",
    "get_models",
    "register_models",
]
