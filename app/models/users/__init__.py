# -*- coding: utf-8 -*-
"""
Users models package

This package provides:
- MongoEngine documents (schema + indexes) for Business Users
- A DAO/service layer for common operations, implemented on MongoEngine but
  preserving legacy PyMongo-style method names and return shapes (dicts)
- Optional auto-registration integration with the global ModelRegistry

Public API (re-exported):
    Models:
        - BusinessUser
        - register_models (auto-register hook)
        - AUTO_REGISTER (introspection metadata)

    DAO:
        - BusinessUserModel
        - BusinessUserError
        - get_business_user_model
        - close_connections

Usage:
    from app.models.users import BusinessUser, BusinessUserModel
    from app.models.users import get_business_user_model

    model = get_business_user_model()
    user = model.find_by_payroll_id("DB-520242")
"""

from __future__ import annotations

import logging
import os
from typing import Optional

from .business_users_models import (
    BusinessUser,
    register_models as register_user_models,
    AUTO_REGISTER as USERS_AUTO_REGISTER_META,
)
from .business_users_dao import (
    BusinessUserModel,
    BusinessUserError,
    get_business_user_model,
    close_connections,  # no-op retained for API parity
)

__all__ = [
    # Models
    "BusinessUser",
    "register_user_models",
    "USERS_AUTO_REGISTER_META",
    # DAO
    "BusinessUserModel",
    "BusinessUserError",
    "get_business_user_model",
    "close_connections",
    # Package helpers
    "init_app",
]

logger = logging.getLogger(__name__)


def init_app(app) -> None:
    """
    Optional Flask init hook for this package.

    - Registers models into the global ModelRegistry (idempotent).
    - Optionally attaches the DAO teardown if you want to keep the lifecycle hook:
        app.teardown_appcontext(close_connections)

    You can call this inside your application's create_app() after MongoEngine is connected.
    """
    try:
        # Auto-register models with the global registry (safe + idempotent)
        registered = register_user_models(app=app)
        if registered:
            logger.info("[users] Registered BusinessUser models with ModelRegistry")

        # Attach teardown hook (no-op kept for compatibility; safe to keep)
        app.teardown_appcontext(close_connections)

        # Optional: allow opt-out via env
        if os.getenv("DISABLE_USERS_MODEL_AUTOREGISTER", "false").lower() in {"1", "true", "yes"}:
            logger.info("[users] Auto-register overridden via DISABLE_USERS_MODEL_AUTOREGISTER")
    except Exception:  # pragma: no cover - safety net
        logger.exception("[users] init_app failed")
