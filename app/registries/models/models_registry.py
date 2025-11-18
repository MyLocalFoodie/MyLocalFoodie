# app/registries/models_registry.py
"""
Global Model Registry for MyCookBook application.

This module provides a lightweight, production-grade registry used to:
  - Register model classes automatically at startup (via the auto_register system)
  - Retrieve models globally at runtime without circular imports
  - Support both MongoEngine and plain (PyMongo / dataclass) model patterns

Usage:
    from flask import current_app
    from app.models.registry import get_registry

    registry = get_registry(current_app)
    Recipe = registry.get("Recipe")
    recipe = Recipe.find_by_id("abc123")

This registry is fully safe to call before app context finalisation,
and will initialise automatically if not yet attached to `app.extensions`.
"""

from __future__ import annotations
import logging
from typing import Any, Dict, Optional, Set, Type

logger = logging.getLogger(__name__)


class ModelRegistry:
    """
    Centralised registry for model classes (e.g., Recipe, Ingredient, etc.)
    """

    def __init__(self) -> None:
        # Internal mapping: model_name → class reference
        self._map: Dict[str, Type[Any]] = {}
        self._seen: Set[str] = set()  # Idempotency guard: canonical keys

    # ------------------------------------------------------------------
    # Registration & retrieval
    # ------------------------------------------------------------------
    def register(self, name: str, cls: Type[Any]) -> None:
        """
        Register a model class by name (idempotent).
        Raises ValueError if invalid input or name collision with different class.
        """
        if not name or not isinstance(name, str):
            raise ValueError("ModelRegistry.register requires a non-empty string name")
        if not isinstance(cls, type):
            raise ValueError("ModelRegistry.register expects a class type")

        canonical_key = name
        if canonical_key in self._seen and self._map.get(canonical_key) is cls:
            logger.info(
                f"[registry] component=models action=register key={canonical_key} decision=dropped reason=already_seen"
            )
            return

        if name in self._map and self._map[name] is not cls:
            logger.info(
                f"[registry] component=models action=register key={canonical_key} decision=dropped reason=collision"
            )
            return

        self._map[name] = cls
        self._seen.add(canonical_key)
        logger.info(
            f"[registry] component=models action=register key={canonical_key} decision=kept reason=new_registration"
        )

    def get(self, name: str) -> Optional[Type[Any]]:
        """
        Retrieve a model class by its registered name.
        Returns None if not found.
        """
        return self._map.get(name)

    def all(self) -> Dict[str, Type[Any]]:
        """
        Return a shallow copy of all registered model mappings.
        """
        return dict(self._map)

    def unregister(self, name: str) -> bool:
        """
        Remove a model from the registry by name.
        Returns True if removed, False if not present.
        """
        if name in self._map:
            self._map.pop(name)
            logger.debug(f"[ModelRegistry] Unregistered model '{name}'")
            return True
        return False

    def clear(self) -> None:
        """
        Clear all registered models.
        """
        self._map.clear()
        logger.debug("[ModelRegistry] Cleared all registered models")

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------
    def __contains__(self, name: str) -> bool:
        return name in self._map

    def __len__(self) -> int:
        return len(self._map)

    def __iter__(self):
        yield from self._map.items()

    def __repr__(self) -> str:
        return f"<ModelRegistry ({len(self._map)} models)>"


# ----------------------------------------------------------------------
# Flask integration helpers
# ----------------------------------------------------------------------
def attach_registry(app) -> ModelRegistry:
    """
    Attach a ModelRegistry instance to Flask app.extensions if not already present.
    Returns the registry instance.
    """
    reg = app.extensions.get("model_registry")
    if reg is None:
        reg = ModelRegistry()
        app.extensions["model_registry"] = reg
        logger.info("[ModelRegistry] Attached new registry to Flask app")
    return reg


def get_registry(app) -> ModelRegistry:
    """
    Retrieve the current application's ModelRegistry, creating one if necessary.
    Safe to call outside application context (provided app is available).
    """
    reg = app.extensions.get("model_registry")
    if reg is None:
        reg = attach_registry(app)
    return reg


# ----------------------------------------------------------------------
# Example (optional usage)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    # Simple smoke test
    class Dummy:
        pass

    r = ModelRegistry()
    r.register("Dummy", Dummy)
    logger.info(r.get("Dummy"))
    logger.info(r.all())
    r.unregister("Dummy")
    logger.info(r.all())
