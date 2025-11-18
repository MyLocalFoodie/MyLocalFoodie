# app/utils/chatbot/maestro/maestro_enhanced_cache_utils.py
# -*- coding: utf-8 -*-
"""
Maestro · Enhanced Cache Utilities

- Auto-discovered by utils_registry
- Exports: CacheItem, EnhancedCache, get_maestro_cache
- Namespace: "chatbot.maestro.cache.*"
- init_utils(app, registry): attaches a shared cache and registers helpers
"""

from __future__ import annotations

import time
import logging
from typing import Any, Dict, Optional
from collections import deque
from threading import Lock

log = logging.getLogger(__name__)

# Namespace for utils_registry
UTIL_NAMESPACE: str = "chatbot.maestro.cache"

__all__ = [
    "CacheItem",
    "EnhancedCache",
    "get_maestro_cache",
]


class CacheItem:
    """Represents a cache item with TTL and access tracking."""
    __slots__ = ("value", "timestamp", "ttl", "access_count")

    def __init__(self, value: Any, ttl: int) -> None:
        self.value = value
        self.timestamp = time.time()
        self.ttl = int(ttl)
        self.access_count = 0

    def is_expired(self) -> bool:
        """Check if cache item has expired."""
        return (time.time() - self.timestamp) > self.ttl

    def update_access(self) -> None:
        """Update access count."""
        self.access_count += 1


class EnhancedCache:
    """Advanced caching system with TTL, memory management, and statistics tracking."""

    def __init__(
        self,
        max_size: int = 1000,
        max_memory: int = 100 * 1024 * 1024,
        default_ttl: int = 300,
    ) -> None:
        self.max_size = int(max_size)
        self.max_memory = int(max_memory)
        self.default_ttl = int(default_ttl)

        self.cache: Dict[str, CacheItem] = {}
        self.eviction_history = deque(maxlen=100)
        self.lock = Lock()

        # Tracking metrics
        self.hits = 0
        self.misses = 0
        self.total_memory = 0
        self.logger = logging.getLogger(__name__)

    def get(self, key: str) -> Optional[Any]:
        """Retrieve an item from the cache if it exists and is not expired."""
        with self.lock:
            item = self.cache.get(key)
            if not item:
                self.misses += 1
                return None

            if item.is_expired():
                self._evict_item(key, "expired")
                self.misses += 1
                return None

            item.update_access()
            self.hits += 1
            return item.value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Store an item in the cache with optional TTL."""
        with self.lock:
            ttl = int(ttl) if ttl is not None else self.default_ttl

            # If overwriting an existing key, remove its size from total_memory
            old_item = self.cache.get(key)
            if old_item is not None:
                self.total_memory -= self._estimate_memory(old_item.value)

            # Ensure capacity before adding the new item
            new_size = self._estimate_memory(value)
            self._ensure_capacity(additional_bytes=new_size)

            self.cache[key] = CacheItem(value, ttl)
            self.total_memory += new_size
            self.logger.debug("Cache set: %s", key)

    def clear(self) -> None:
        """Clear all items in the cache."""
        with self.lock:
            self.cache.clear()
            self.total_memory = 0
            self.hits = 0
            self.misses = 0
            self.eviction_history.clear()
            self.logger.info("Cache cleared")

    def stats(self) -> Dict[str, Any]:
        """Get statistics about cache performance and usage."""
        return {
            "size": len(self.cache),
            "memory": self.total_memory,
            "hits": self.hits,
            "misses": self.misses,
            "eviction_count": len(self.eviction_history),
        }

    # ---------------- internal helpers ----------------

    def _ensure_capacity(self, additional_bytes: int = 0) -> None:
        """
        Ensure the cache does not exceed size or memory limits.

        `additional_bytes` is the estimated size of the new value being inserted.
        """
        while (
            len(self.cache) >= self.max_size
            or (self.total_memory + additional_bytes) >= self.max_memory
        ):
            self._evict_least_recently_used()

    def _evict_item(self, key: str, reason: str = "unknown") -> None:
        """Evict an item from the cache and update memory tracking."""
        item = self.cache.pop(key, None)
        if item is not None:
            self.total_memory -= self._estimate_memory(item.value)
            self.eviction_history.append(
                {"key": key, "reason": reason, "timestamp": time.time()}
            )
            self.logger.debug("Evicted: %s (reason=%s)", key, reason)

    def _evict_least_recently_used(self) -> None:
        """Evict the least recently used item (oldest timestamp heuristic)."""
        if not self.cache:
            return
        least_recent_key = min(self.cache.items(), key=lambda kv: kv[1].timestamp)[0]
        self._evict_item(least_recent_key, reason="capacity")

    def _estimate_memory(self, obj: Any) -> int:
        """Rough memory estimate (bytes)."""
        try:
            return len(str(obj)) * 2  # rough UTF-16 width; conservative
        except Exception:
            return 128


# --- Flask integration helpers ---

def get_maestro_cache(app=None) -> EnhancedCache:
    """
    Return an app-scoped EnhancedCache singleton (stored in app.extensions).

    If called outside an app context (and current_app is unavailable),
    returns a standalone EnhancedCache instance.
    """
    if app is None:
        try:
            from flask import current_app
            app = current_app  # type: ignore[assignment]
        except Exception:
            # Fallback: standalone cache (non-shared, useful in tests/scripts)
            return EnhancedCache()

    ext_key = "maestro_cache"
    inst = app.extensions.get(ext_key)  # type: ignore[attr-defined]
    if not isinstance(inst, EnhancedCache):
        inst = EnhancedCache(
            max_size=int(app.config.get("MAESTRO_CACHE_MAX_SIZE", 2000)),
            max_memory=int(app.config.get("MAESTRO_CACHE_MAX_MEM", 128 * 1024 * 1024)),
            default_ttl=int(app.config.get("MAESTRO_CACHE_TTL", 600)),
        )
        app.extensions[ext_key] = inst
        log.info(
            "Created Maestro EnhancedCache (max_size=%s, max_memory=%s, ttl=%s)",
            inst.max_size,
            inst.max_memory,
            inst.default_ttl,
        )
    return inst


# ---------------------------------------------------------------------------
# Utils Registry integration
# ---------------------------------------------------------------------------

# Explicit exports for utils_registry
UTIL_EXPORTS = {
    "CacheItem": CacheItem,
    "EnhancedCache": EnhancedCache,
    "get_maestro_cache": get_maestro_cache,
}


def init_utils(app, registry=None) -> None:
    """
    Called by utils_registry after module import.
    Attaches a shared cache instance and registers convenience helpers.
    """
    cache = get_maestro_cache(app)

    if registry is not None:
        try:
            if hasattr(registry, "register_class"):
                registry.register_class(
                    f"{UTIL_NAMESPACE}.EnhancedCache", EnhancedCache
                )
                registry.register_class(f"{UTIL_NAMESPACE}.CacheItem", CacheItem)
            if hasattr(registry, "register_func"):
                registry.register_func(
                    f"{UTIL_NAMESPACE}.get_maestro_cache",
                    lambda: get_maestro_cache(app),
                )
        except Exception as e:
            log.warning("utils init (cache) registration issue: %s", e)

    log.debug(
        "Maestro EnhancedCache utils initialised (size=%s, hits=%s, misses=%s)",
        len(cache.cache),
        cache.hits,
        cache.misses,
    )
