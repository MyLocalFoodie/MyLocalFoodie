# app/registries/routes/__init__.py
from .routes_registry import (
    RoutesRegistry,
    autoload_routes,
    get_routes_registry,
)

__all__ = ["RoutesRegistry", "autoload_routes", "get_routes_registry"]
