# app/registries/services/__init__.py
"""
Services Registry - Auto-discovery and registration for service modules.

Exports:
- ServicesRegistry: Main registry class
- autoload_services: Discovery and registration function
- get_services_registry: Retrieve registry from Flask app
- attach_services_registry: Attach registry to Flask app
"""

from app.registries.services.services_registry import (
    ServicesRegistry,
    autoload_services,
    get_services_registry,
    attach_services_registry,
)

__all__ = [
    "ServicesRegistry",
    "autoload_services",
    "get_services_registry",
    "attach_services_registry",
]
