#
# app.config.redis_langcache
# =========================
"""
Registry-compatible package initializer for Redis + LangCache config.

Exports:
- CONFIG_* constants and CONFIGS mapping (for auto-discovery via config_registry)
- validate_config(merged)
- register_config(app, registry)
- init_app(app), cleanup()  (runtime helpers to wire clients into Flask)

No I/O at import time.
"""

from .redis_langcache_config import (  # noqa: F401
    # Registry metadata (picked up by config_registry)
    CONFIG_NAMESPACE,
    CONFIG_PRIORITY,
    CONFIG_VERSION,
    CONFIGS,
    validate_config,
    register_config,

    # Runtime/public API
    ConfigLoader,
    RedisConfig,
    LangCacheConfig,
    RedisConnectionManager,
    LangCacheManager,
    RedisHelper,
    CacheStrategy,
    ConnectionState,
    get_redis_manager,
    get_langcache_manager,
    get_redis_helper,
    cached,
    semantic_cached,
    init_app,
    cleanup,
)

__all__ = [
    # registry metadata
    "CONFIG_NAMESPACE",
    "CONFIG_PRIORITY",
    "CONFIG_VERSION",
    "CONFIGS",
    "validate_config",
    "register_config",
    # runtime/public api
    "ConfigLoader",
    "RedisConfig",
    "LangCacheConfig",
    "RedisConnectionManager",
    "LangCacheManager",
    "RedisHelper",
    "CacheStrategy",
    "ConnectionState",
    "get_redis_manager",
    "get_langcache_manager",
    "get_redis_helper",
    "cached",
    "semantic_cached",
    "init_app",
    "cleanup",
]
