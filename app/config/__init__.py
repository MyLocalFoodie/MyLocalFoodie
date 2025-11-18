# ------------------------------------------------------------
#                      app/config/__init__.py
# ------------------------------------------------------------
"""
Application Configuration Package
---------------------------------
Central configuration hub for all MyCookBook environment, service,
and feature-level configuration modules.

This package:
  - Defines environment variants (development, testing, production)
  - Provides unified access to global and feature-specific settings
  - Supports auto-discovery via the Config Registry
  - Integrates with MongoEngine, Redis, and Blueprint auto-registration

Import Examples:
    from app.config import get_config
    cfg_class = get_config()()
    app.config.from_object(cfg_class)

    # Or access via registry:
    from app.registries.config.config_registry import config_registry
    config_registry.get("core.config")

All submodules under `app/config/` follow the registry naming convention
`config.<subsystem>` (e.g., `config.mongo`, `config.auth`, `config.payroll`).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask import Flask
    from app.registries.config.config_registry import ConfigRegistry

# Initialize module logger
logger = logging.getLogger(__name__)

# Re-export base-level access points
from .base_config import (
    Config,
    DevelopmentConfig,
    TestingConfig,
    ProductionConfig,
    get_config,
    register_config,
    validate_flask_config,  # Renamed to avoid registry collision
)

# Registry namespace metadata
REGISTRY_NAMESPACE = "config"
REGISTRY_VERSION = "1.0.0"
REGISTRY_EXPORTS = [
    "Config",
    "DevelopmentConfig",
    "TestingConfig",
    "ProductionConfig",
    "get_config",
    "register_config",
    # Note: validate_flask_config excluded from registry exports
    # (it has different signature than registry expects)
]


def get_registry_exports() -> dict:
    """Return exported configuration objects for discovery by the ConfigRegistry."""
    return {
        "namespace": REGISTRY_NAMESPACE,
        "version": REGISTRY_VERSION,
        "exports": REGISTRY_EXPORTS,
    }


__all__ = [
    "Config",
    "DevelopmentConfig",
    "TestingConfig",
    "ProductionConfig",
    "get_config",
    "register_config",
    "validate_flask_config",  # Renamed from validate_config
    "get_registry_exports",
    "REGISTRY_NAMESPACE",
    "REGISTRY_VERSION",
    "REGISTRY_EXPORTS",
]

