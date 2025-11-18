# ============================================================================
#   app/config/mongo/__init__.py
#   Registry-friendly exports + safe re-exports from mongoDB_config.py
#   (No network I/O at import time)
# ============================================================================

from __future__ import annotations

from typing import Any, Dict

# ----------------------------
# Registry metadata (defaults)
# ----------------------------
CONFIG_NAMESPACE: str = "db.mongo"
CONFIG_VERSION: str = "1.0.0"
CONFIG_PRIORITY: int = 50

# Declarative config surface (used by the central config registry, if present).
# If mongoDB_config.py defines its own CONFIGS, those will override these defaults.
CONFIGS: Dict[str, Dict[str, Any]] = {
    "USE_CLOUD_DB": {
        "type": "bool",
        "default": True,
        "description": "Prefer cloud MongoDB (MONGODB_URI).",
    },
    "MONGODB_URI": {
        "type": "str",
        "default": "",
        "required": True,
        "description": "Mongo connection string (SRV or standard).",
    },
    "MONGO_DBNAME": {
        "type": "str",
        "default": "recipe_dev",
        "description": "Primary database name.",
    },
    "MONGO_SEARCH_DBNAME": {
        "type": "str",
        "default": None,
        "description": "Optional search/aux database name.",
    },
    "MONGODB_MAX_POOL_SIZE": {
        "type": "int",
        "default": 50,
        "description": "Max connection pool size.",
    },
    "MONGODB_MIN_POOL_SIZE": {
        "type": "int",
        "default": 10,
        "description": "Min connection pool size.",
    },
    "MONGODB_SERVER_SELECTION_TIMEOUT_MS": {
        "type": "int",
        "default": 5000,
        "description": "Server selection timeout (ms).",
    },
    "MONGODB_TLS": {
        "type": "bool",
        "default": None,
        "description": "Force TLS if not specified in URI (None = leave as URI).",
    },
    "MONGODB_DIRECT_CONNECTION": {
        "type": "bool",
        "default": None,
        "description": "Override directConnection in URI (None = leave as URI).",
    },
}

def validate_config(config: Dict[str, Any]) -> None:
    """
    Lightweight validation hook for the central config registry.
    Ensures critical keys exist and are shaped correctly.
    """
    uri = (config or {}).get("MONGODB_URI") or ""
    if not isinstance(uri, str) or not uri.strip():
        raise ValueError("MONGODB_URI must be provided and non-empty")
    # Add more validations as needed (dbname type checks, pool sizes > 0, etc.)

def register_config(app, registry) -> None:
    """
    Registry hook: let the registry ingest this config namespace.
    """
    if registry is None:
        return
    payload = {
        "namespace": CONFIG_NAMESPACE,
        "version": CONFIG_VERSION,
        "priority": CONFIG_PRIORITY,
        "keys": CONFIGS,
    }
    try:
        registry.register(payload)
    except Exception:
        # Keep import path safe even if registry is not present or differs.
        pass

# ------------------------------------------------------------
# Re-export implementation from mongoDB_config.py when present
# ------------------------------------------------------------
# We try to import the concrete functions/types you likely have defined.
# If they are not present, we provide light fallbacks that fail loudly
# at call time (so you notice missing implementation early).

# Placeholders (overridden if real ones exist)
def get_client():
    raise NotImplementedError("get_client() not implemented in mongoDB_config.py")

def get_database(name: str | None = None):
    raise NotImplementedError("get_database() not implemented in mongoDB_config.py")

def get_collection(name: str, db=None):
    raise NotImplementedError("get_collection() not implemented in mongoDB_config.py")

def close_client():
    # Optional convenience; no-op fallback
    return None

def init_app(app):
    """
    Expected to attach a MongoDB manager object to `app.mongo`,
    e.g., with attributes: .client and .db
    """
    raise NotImplementedError("init_app(app) not implemented in mongoDB_config.py")

MongoDBManager = None  # Optional type exported by your module

try:
    # If your concrete module defines these, we import and shadow the placeholders above.
    from .mongoDB_config import (  # type: ignore
        get_client as _gc,
        get_database as _gd,
        get_collection as _gcol,
        close_client as _close,
        init_app as _init,
        MongoDBManager as _Mgr,  # Optional
        CONFIG_NAMESPACE as _NS,  # Optional override
        CONFIG_VERSION as _VER,   # Optional override
        CONFIG_PRIORITY as _PRI,  # Optional override
        CONFIGS as _CFG,          # Optional override
        validate_config as _vcfg, # Optional override
        register_config as _rcfg, # Optional override
    )

    # Overwrite placeholders with real implementations
    get_client = _gc          # type: ignore
    get_database = _gd        # type: ignore
    get_collection = _gcol    # type: ignore
    close_client = _close     # type: ignore
    init_app = _init          # type: ignore
    MongoDBManager = _Mgr     # type: ignore

    # Prefer the module's own registry metadata if present
    CONFIG_NAMESPACE = _NS or CONFIG_NAMESPACE     # type: ignore
    CONFIG_VERSION = _VER or CONFIG_VERSION        # type: ignore
    CONFIG_PRIORITY = _PRI or CONFIG_PRIORITY      # type: ignore
    CONFIGS = _CFG or CONFIGS                      # type: ignore
    validate_config = _vcfg or validate_config     # type: ignore
    register_config = _rcfg or register_config     # type: ignore

except Exception:
    # It's fine if some names are not defined; fallbacks above will remain.
    pass

__all__ = [
    # Registry metadata
    "CONFIG_NAMESPACE",
    "CONFIG_VERSION",
    "CONFIG_PRIORITY",
    "CONFIGS",
    "validate_config",
    "register_config",
    # Connection surface
    "get_client",
    "get_database",
    "get_collection",
    "close_client",
    "init_app",
    "MongoDBManager",
]
