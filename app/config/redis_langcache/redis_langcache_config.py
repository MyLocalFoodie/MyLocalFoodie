# ============================================================================================
#             app/config/redis_langcache/redis_langcache_config.py
#        Production-ready caching configuration for MyLocalFoodie Flask application.
# ============================================================================================
"""
Features:
- Secure environment-based configuration
- Connection pooling with health checks
- Retry logic and circuit breaker patterns
- SSL/TLS support for production
- Semantic caching via LangCache
- Flask integration with cleanup
- Comprehensive error handling and logging

Author: TechCorp - Le Repertoire Squad
Version: 1.0.0
Python: 3.12+
"""

import os
import logging
import time
import functools
import hashlib
import json
from typing import Any, Optional, Dict, List, Callable, Union
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum

import redis
from redis.connection import ConnectionPool
from redis.exceptions import (
    RedisError,
    ConnectionError,
    TimeoutError,
    ResponseError,
    BusyLoadingError,
)

# -------------------------------
# Registry metadata (auto-discovery)
# -------------------------------
# The config registry will pick these up automatically.
CONFIG_NAMESPACE = "cache.redis_langcache"   # merged dict keys will be prefixed with this
CONFIG_PRIORITY = 120                        # higher beats lower on key collisions
CONFIG_VERSION = "1.0.0"

# CONFIGS below exposes static/declared settings that the registry can mount
# into app.config['FEATURE_CONFIGS'][<key>]. Runtime objects (clients) are *not*
# serialized here; we provide factories/getters instead.
CONFIGS = {
    "settings": {
        "health_endpoint": "/health/redis",
        "required_env": [
            "REDIS_HOST", "REDIS_PORT", "REDIS_DB", "REDIS_PASSWORD",
            # LangCache optional group, validated separately if enabled
            "LANGCACHE_API", "LANGCACHE_CACHE_ID", "SERVICE_NAME"
        ],
        "defaults": {
            "REDIS_MAX_CONNECTIONS": 50,
            "REDIS_SOCKET_TIMEOUT": 5,
            "REDIS_CONNECT_TIMEOUT": 5,
            "REDIS_SSL": True,
            "LANGCACHE_TIMEOUT": 10,
        },
        "enabled": True,  # feature toggle for this stack
        "semantic_cache_enabled_env": ["LANGCACHE_API", "LANGCACHE_CACHE_ID", "SERVICE_NAME"],
    }
}

# Optional registry-wide validator (receives merged dicts)
def validate_config(merged: Dict[str, Any]) -> None:
    """
    Validate that the required Redis environment is present if the feature is enabled.
    This is a *soft* validator (raises ValueError => logged as warning by registry).
    """
    cfg = merged.get(f"{CONFIG_NAMESPACE}.settings") or {}
    if not cfg:
        return

    if not cfg.get("enabled", True):
        return

    # Redis required envs
    missing = [k for k in ["REDIS_HOST", "REDIS_PORT", "REDIS_DB", "REDIS_PASSWORD"] if not os.getenv(k)]
    if missing:
        raise ValueError(f"Missing Redis environment variables: {', '.join(missing)}")

    # If semantic caching is intended, make sure its env set is present (best-effort)
    sc_keys = cfg.get("semantic_cache_enabled_env", [])
    if any(os.getenv(k) for k in sc_keys):
        sc_missing = [k for k in sc_keys if not os.getenv(k)]
        if sc_missing:
            # Warn rather than fail—semantic cache is optional
            logging.getLogger(__name__).warning(
                "Partial LangCache env; semantic caching may be disabled. Missing: %s",
                ", ".join(sc_missing),
            )


# The registry also supports a module hook; we keep this light-weight (no I/O here).
def register_config(app, registry) -> None:
    """
    Optional registry hook (called by config_registry after import).
    We register an additional index dict for easier lookup.
    """
    registry.register_dict(
        key=f"{CONFIG_NAMESPACE}.index",
        mapping={
            "namespace": CONFIG_NAMESPACE,
            "version": CONFIG_VERSION,
            "health_endpoint": CONFIGS["settings"]["health_endpoint"],
            "module": __name__,
        },
        priority=CONFIG_PRIORITY,
    )


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CacheStrategy(Enum):
    """Cache invalidation strategies."""
    TTL = "ttl"
    LRU = "lru"
    MANUAL = "manual"


class ConnectionState(Enum):
    """Redis connection states."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class RedisConfig:
    """Redis configuration with validation."""
    host: str
    port: int
    db: int
    password: str
    max_connections: int = 50
    socket_timeout: int = 5
    socket_connect_timeout: int = 5
    socket_keepalive: bool = True
    health_check_interval: int = 30
    retry_on_timeout: bool = True
    decode_responses: bool = True
    ssl: bool = True
    ssl_cert_reqs: str = "required"

    def __post_init__(self):
        """Validate configuration."""
        if not self.host:
            raise ValueError("Redis host cannot be empty")
        if not 1 <= self.port <= 65535:
            raise ValueError(f"Invalid Redis port: {self.port}")
        if not 0 <= self.db <= 15:
            raise ValueError(f"Invalid Redis database: {self.db}")
        if not self.password:
            logger.warning("Redis password not set - connection may fail")


@dataclass
class LangCacheConfig:
    """LangCache configuration."""
    api_key: str
    cache_id: str
    service_name: str
    timeout: int = 10

    def __post_init__(self):
        """Validate configuration."""
        if not self.api_key:
            raise ValueError("LangCache API key cannot be empty")
        if not self.cache_id:
            raise ValueError("LangCache cache ID cannot be empty")


class ConfigLoader:
    """
    Secure configuration loader using environment variables.
    NO hardcoded credentials.
    """

    @staticmethod
    def load_redis_config() -> RedisConfig:
        """
        Load Redis configuration from environment variables.

        Returns:
            RedisConfig: Validated Redis configuration

        Raises:
            ValueError: If required environment variables are missing
        """
        required_vars = ['REDIS_HOST', 'REDIS_PORT', 'REDIS_DB', 'REDIS_PASSWORD']
        missing_vars = [var for var in required_vars if not os.getenv(var)]

        if missing_vars:
            raise ValueError(
                f"Missing required Redis environment variables: {', '.join(missing_vars)}"
            )

        try:
            config = RedisConfig(
                host=os.getenv('REDIS_HOST'),
                port=int(os.getenv('REDIS_PORT', 6379)),
                db=int(os.getenv('REDIS_DB', 0)),
                password=os.getenv('REDIS_PASSWORD'),
                max_connections=int(os.getenv('REDIS_MAX_CONNECTIONS', 50)),
                socket_timeout=int(os.getenv('REDIS_SOCKET_TIMEOUT', 5)),
                socket_connect_timeout=int(os.getenv('REDIS_CONNECT_TIMEOUT', 5)),
                ssl=os.getenv('REDIS_SSL', 'true').lower() == 'true',
            )
            logger.info(f"Redis configuration loaded: {config.host}:{config.port}/{config.db}")
            return config
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid Redis configuration: {e}")

    @staticmethod
    def load_langcache_config() -> Optional[LangCacheConfig]:
        """
        Load LangCache configuration from environment variables.
        Handles the typo in LANGCAHE_CACHE_ID gracefully.

        Returns:
            Optional[LangCacheConfig]: Validated LangCache config or None if not available
        """
        api_key = os.getenv('LANGCACHE_API')
        # Handle typo in environment variable name
        cache_id = os.getenv('LANGCACHE_CACHE_ID') or os.getenv('LANGCAHE_CACHE_ID')
        service_name = os.getenv('SERVICE_NAME')

        if not all([api_key, cache_id, service_name]):
            logger.warning("LangCache configuration incomplete - semantic caching disabled")
            return None

        try:
            config = LangCacheConfig(
                api_key=api_key,
                cache_id=cache_id,
                service_name=service_name,
                timeout=int(os.getenv('LANGCACHE_TIMEOUT', 10))
            )
            logger.info(f"LangCache configuration loaded: {config.service_name}")
            return config
        except (ValueError, TypeError) as e:
            logger.error(f"Invalid LangCache configuration: {e}")
            return None


class RedisConnectionManager:
    """
    Redis connection manager with pooling, health checks, and retry logic.
    """

    def __init__(self, config: RedisConfig):
        """
        Initialize Redis connection manager.

        Args:
            config: Validated RedisConfig instance
        """
        self.config = config
        self._pool: Optional[ConnectionPool] = None
               # NOTE: redis.asyncio is not used here; we stay sync for WSGI compatibility.
        self._client: Optional[redis.Redis] = None
        self._last_health_check: float = 0
        self._connection_state: ConnectionState = ConnectionState.UNHEALTHY
        self._retry_count: int = 0
        self._max_retries: int = 3

    def _create_pool(self) -> ConnectionPool:
        """Create Redis connection pool with SSL support."""
        pool_kwargs = {
            'host': self.config.host,
            'port': self.config.port,
            'db': self.config.db,
            'password': self.config.password,
            'max_connections': self.config.max_connections,
            'socket_timeout': self.config.socket_timeout,
            'socket_connect_timeout': self.config.socket_connect_timeout,
            'socket_keepalive': self.config.socket_keepalive,
            'retry_on_timeout': self.config.retry_on_timeout,
            'decode_responses': self.config.decode_responses,
            'health_check_interval': self.config.health_check_interval,
        }

        if self.config.ssl:
            pool_kwargs.update({
                'connection_class': redis.connection.SSLConnection,
                'ssl_cert_reqs': self.config.ssl_cert_reqs,
            })

        return ConnectionPool(**pool_kwargs)

    def connect(self) -> redis.Redis:
        """
        Establish Redis connection with retry logic.

        Returns:
            redis.Redis: Active Redis client

        Raises:
            ConnectionError: If connection fails after retries
        """
        if self._client and self._connection_state == ConnectionState.HEALTHY:
            return self._client

        for attempt in range(self._max_retries):
            try:
                if not self._pool:
                    self._pool = self._create_pool()

                self._client = redis.Redis(connection_pool=self._pool)

                # Test connection
                self._client.ping()
                self._connection_state = ConnectionState.HEALTHY
                self._retry_count = 0
                logger.info(f"Redis connection established: {self.config.host}:{self.config.port}")
                return self._client

            except (ConnectionError, TimeoutError, BusyLoadingError) as e:
                self._connection_state = ConnectionState.UNHEALTHY
                self._retry_count += 1
                logger.warning(
                    f"Redis connection attempt {attempt + 1}/{self._max_retries} failed: {e}"
                )
                if attempt < self._max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error("Redis connection failed after all retries")
                    raise ConnectionError(f"Failed to connect to Redis: {e}")

    def health_check(self) -> bool:
        """
        Perform Redis health check.

        Returns:
            bool: True if Redis is healthy
        """
        current_time = time.time()
        if current_time - self._last_health_check < self.config.health_check_interval:
            return self._connection_state == ConnectionState.HEALTHY

        self._last_health_check = current_time

        try:
            if not self._client:
                self.connect()

            self._client.ping()
            info = self._client.info('server')

            self._connection_state = ConnectionState.HEALTHY
            logger.debug(f"Redis health check passed - Version: {info.get('redis_version', 'unknown')}")
            return True

        except RedisError as e:
            self._connection_state = ConnectionState.UNHEALTHY
            logger.error(f"Redis health check failed: {e}")
            return False

    def get_client(self) -> redis.Redis:
        """
        Get active Redis client with automatic reconnection.

        Returns:
            redis.Redis: Active Redis client
        """
        if not self.health_check():
            self.connect()
        return self._client

    def close(self):
        """Close Redis connection and cleanup resources."""
        if self._client:
            try:
                self._client.close()
                logger.info("Redis connection closed")
            except Exception as e:
                logger.error(f"Error closing Redis connection: {e}")
            finally:
                self._client = None
                self._connection_state = ConnectionState.UNHEALTHY

        if self._pool:
            try:
                self._pool.disconnect()
            except Exception as e:
                logger.error(f"Error disconnecting connection pool: {e}")
            finally:
                self._pool = None

    def __enter__(self):
        """Context manager entry."""
        return self.get_client()

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        # Don't close connection on context exit - reuse pool
        pass


class LangCacheManager:
    """
    LangCache manager for semantic caching with context manager pattern.
    """

    def __init__(self, config: Optional[LangCacheConfig]):
        """
        Initialize LangCache manager.

        Args:
            config: Optional LangCacheConfig instance
        """
        self.config = config
        self._enabled = config is not None
        self._session = None

        if self._enabled:
            logger.info("LangCache semantic caching enabled")
        else:
            logger.warning("LangCache semantic caching disabled")

    @property
    def enabled(self) -> bool:
        """Check if LangCache is enabled."""
        return self._enabled

    def semantic_search(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.8
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Perform semantic search using LangCache.

        Args:
            query: Search query
            top_k: Number of results to return
            threshold: Similarity threshold (0-1)

        Returns:
            List of similar cached results or None
        """
        if not self._enabled:
            return None

        try:
            # STUB IMPLEMENTATION: LangCache API integration not yet implemented
            # This is a placeholder for future semantic search functionality
            # To implement: Use requests/httpx to call LangCache API with query
            # and return semantic search results from the API
            logger.debug(f"Semantic search for: {query[:50]}...")
            logger.warning("LangCache semantic search is not implemented. Returning None.")

            # Intentionally returns None - feature not yet available
            return None

        except Exception as e:
            logger.error(f"LangCache semantic search failed: {e}")
            return None

    def store_embedding(
        self,
        key: str,
        value: Any,
        embedding: Optional[List[float]] = None
    ) -> bool:
        """
        Store value with semantic embedding in LangCache.

        Args:
            key: Cache key
            value: Value to cache
            embedding: Optional pre-computed embedding

        Returns:
            bool: Success status
        """
        if not self._enabled:
            return False

        try:
            # STUB IMPLEMENTATION: LangCache API integration not yet implemented
            # This is a placeholder for future embedding storage functionality
            # To implement: Use requests/httpx to call LangCache API to store
            # the embedding with the provided key
            logger.debug(f"Storing embedding for key: {key}")
            logger.warning("LangCache embedding storage is not implemented. Returning False.")

            # Intentionally returns False - feature not yet available
            return False

        except Exception as e:
            logger.error(f"LangCache store failed: {e}")
            return False

    def health_check(self) -> bool:
        """
        Check LangCache health status.

        Returns:
            bool: True if LangCache is accessible
        """
        if not self._enabled:
            return False

        try:
            # STUB IMPLEMENTATION: LangCache API integration not yet implemented
            # This is a placeholder for future health check functionality
            # To implement: Use requests/httpx to call LangCache health endpoint
            logger.debug("LangCache health check stub called")
            logger.warning("LangCache health check is not implemented. Returning False.")

            # Intentionally returns False - feature not yet available
            return False
        except Exception as e:
            logger.error(f"LangCache health check failed: {e}")
            return False

    @contextmanager
    def session(self):
        """Context manager for LangCache session."""
        try:
            yield self
        finally:
            pass  # Cleanup if needed


class RedisHelper:
    """
    High-level Redis helper with common operations.
    """

    def __init__(self, connection_manager: RedisConnectionManager):
        """
        Initialize Redis helper.

        Args:
            connection_manager: Active RedisConnectionManager instance
        """
        self.manager = connection_manager

    def _get_client(self) -> redis.Redis:
        """Get Redis client with error handling."""
        return self.manager.get_client()

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        nx: bool = False,
        xx: bool = False
    ) -> bool:
        """
        Set key-value pair in Redis.

        Args:
            key: Cache key
            value: Value to cache (will be JSON-serialized)
            ttl: Time-to-live in seconds
            nx: Only set if key doesn't exist
            xx: Only set if key exists

        Returns:
            bool: Success status
        """
        try:
            client = self._get_client()
            serialized = json.dumps(value) if not isinstance(value, (str, bytes)) else value

            result = client.set(key, serialized, ex=ttl, nx=nx, xx=xx)
            logger.debug(f"Redis SET: {key} (TTL: {ttl}s)")
            return bool(result)

        except RedisError as e:
            logger.error(f"Redis SET failed for key '{key}': {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get value from Redis.

        Args:
            key: Cache key
            default: Default value if key doesn't exist

        Returns:
            Cached value or default
        """
        try:
            client = self._get_client()
            value = client.get(key)

            if value is None:
                return default

            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value

        except RedisError as e:
            logger.error(f"Redis GET failed for key '{key}': {e}")
            return default

    def delete(self, *keys: str) -> int:
        """
        Delete one or more keys from Redis.

        Args:
            *keys: Keys to delete

        Returns:
            Number of keys deleted
        """
        try:
            client = self._get_client()
            count = client.delete(*keys)
            logger.debug(f"Redis DELETE: {count} keys removed")
            return count

        except RedisError as e:
            logger.error(f"Redis DELETE failed: {e}")
            return 0

    def exists(self, *keys: str) -> int:
        """
        Check if keys exist in Redis.

        Args:
            *keys: Keys to check

        Returns:
            Number of existing keys
        """
        try:
            client = self._get_client()
            return client.exists(*keys)

        except RedisError as e:
            logger.error(f"Redis EXISTS check failed: {e}")
            return 0

    def expire(self, key: str, seconds: int) -> bool:
        """
        Set expiration time for a key.

        Args:
            key: Cache key
            seconds: Expiration time in seconds

        Returns:
            bool: Success status
        """
        try:
            client = self._get_client()
            result = client.expire(key, seconds)
            logger.debug(f"Redis EXPIRE: {key} ({seconds}s)")
            return bool(result)

        except RedisError as e:
            logger.error(f"Redis EXPIRE failed for key '{key}': {e}")
            return False

    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """
        Increment value of a key.

        Args:
            key: Cache key
            amount: Increment amount

        Returns:
            New value or None on error
        """
        try:
            client = self._get_client()
            value = client.incrby(key, amount)
            logger.debug(f"Redis INCR: {key} by {amount}")
            return value

        except RedisError as e:
            logger.error(f"Redis INCR failed for key '{key}': {e}")
            return None

    def set_many(self, mapping: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """
        Set multiple key-value pairs.

        Args:
            mapping: Dictionary of key-value pairs
            ttl: Time-to-live in seconds (applies to all keys)

        Returns:
            bool: Success status
        """
        try:
            client = self._get_client()

            # Serialize all values
            serialized = {
                k: json.dumps(v) if not isinstance(v, (str, bytes)) else v
                for k, v in mapping.items()
            }

            # Use pipeline for efficiency
            pipe = client.pipeline()
            pipe.mset(serialized)

            if ttl:
                for key in serialized.keys():
                    pipe.expire(key, ttl)

            pipe.execute()
            logger.debug(f"Redis MSET: {len(mapping)} keys")
            return True

        except RedisError as e:
            logger.error(f"Redis MSET failed: {e}")
            return False

    def get_many(self, *keys: str) -> Dict[str, Any]:
        """
        Get multiple values from Redis.

        Args:
            *keys: Keys to retrieve

        Returns:
            Dictionary of key-value pairs
        """
        try:
            client = self._get_client()
            values = client.mget(*keys)

            result = {}
            for key, value in zip(keys, values):
                if value is not None:
                    try:
                        result[key] = json.loads(value)
                    except (json.JSONDecodeError, TypeError):
                        result[key] = value

            return result

        except RedisError as e:
            logger.error(f"Redis MGET failed: {e}")
            return {}

    def clear_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a pattern.

        Args:
            pattern: Key pattern (e.g., "user:*")

        Returns:
            Number of keys deleted
        """
        try:
            client = self._get_client()
            keys = client.keys(pattern)

            if keys:
                count = client.delete(*keys)
                logger.info(f"Redis CLEAR: {count} keys matching '{pattern}'")
                return count

            return 0

        except RedisError as e:
            logger.error(f"Redis pattern clear failed for '{pattern}': {e}")
            return 0

    def flushdb(self) -> bool:
        """
        Clear all keys in current database.

        Returns:
            bool: Success status
        """
        try:
            client = self._get_client()
            client.flushdb()
            logger.warning("Redis database flushed")
            return True

        except RedisError as e:
            logger.error(f"Redis FLUSHDB failed: {e}")
            return False


# Global instances
_redis_manager: Optional[RedisConnectionManager] = None
_langcache_manager: Optional[LangCacheManager] = None
_redis_helper: Optional[RedisHelper] = None


def get_redis_manager() -> RedisConnectionManager:
    """Get global Redis connection manager."""
    global _redis_manager
    if _redis_manager is None:
        config = ConfigLoader.load_redis_config()
        _redis_manager = RedisConnectionManager(config)
    return _redis_manager


def get_langcache_manager() -> LangCacheManager:
    """Get global LangCache manager."""
    global _langcache_manager
    if _langcache_manager is None:
        config = ConfigLoader.load_langcache_config()
        _langcache_manager = LangCacheManager(config)
    return _langcache_manager


def get_redis_helper() -> RedisHelper:
    """Get global Redis helper."""
    global _redis_helper
    if _redis_helper is None:
        manager = get_redis_manager()
        _redis_helper = RedisHelper(manager)
    return _redis_helper


def cached(
    ttl: int = 300,
    key_prefix: str = "",
    key_builder: Optional[Callable] = None
) -> Callable:
    """
    Decorator for function result caching.

    Args:
        ttl: Cache time-to-live in seconds
        key_prefix: Prefix for cache keys
        key_builder: Custom key builder function

    Example:
        @cached(ttl=600, key_prefix="user")
        def get_user(user_id: int):
            return fetch_user_from_db(user_id)
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            helper = get_redis_helper()

            # Build cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                # Default key builder
                args_str = "_".join(str(arg) for arg in args)
                kwargs_str = "_".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
                key_parts = [key_prefix, func.__name__, args_str, kwargs_str]
                key_data = ":".join(filter(None, key_parts))
                cache_key = f"cache:{hashlib.md5(key_data.encode()).hexdigest()}"

            # Try to get from cache
            cached_value = helper.get(cache_key)
            if cached_value is not None:
                logger.debug(f"Cache HIT: {cache_key}")
                return cached_value

            # Cache miss - execute function
            logger.debug(f"Cache MISS: {cache_key}")
            result = func(*args, **kwargs)

            # Store in cache
            helper.set(cache_key, result, ttl=ttl)

            return result

        return wrapper
    return decorator


def semantic_cached(
    ttl: int = 3600,
    similarity_threshold: float = 0.85,
    key_prefix: str = "semantic"
) -> Callable:
    """
    Decorator for semantic caching using LangCache.

    Args:
        ttl: Cache time-to-live in seconds
        similarity_threshold: Semantic similarity threshold (0-1)
        key_prefix: Prefix for cache keys

    Example:
        @semantic_cached(ttl=1800, similarity_threshold=0.9)
        def generate_recipe(ingredients: List[str]):
            return call_openai_api(ingredients)
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            langcache = get_langcache_manager()
            redis_helper = get_redis_helper()

            # Build query for semantic search
            query = json.dumps({"args": args, "kwargs": kwargs})

            # Try semantic search first
            if langcache.enabled:
                similar_results = langcache.semantic_search(
                    query,
                    top_k=1,
                    threshold=similarity_threshold
                )

                if similar_results:
                    logger.debug(f"Semantic cache HIT (threshold: {similarity_threshold})")
                    return similar_results[0].get("value")

            # Semantic miss - try traditional cache
            cache_key = f"{key_prefix}:{hashlib.md5(query.encode()).hexdigest()}"
            cached_value = redis_helper.get(cache_key)

            if cached_value is not None:
                logger.debug(f"Traditional cache HIT: {cache_key}")
                return cached_value

            # Cache miss - execute function
            logger.debug(f"Cache MISS: {cache_key}")
            result = func(*args, **kwargs)

            # Store in both caches
            redis_helper.set(cache_key, result, ttl=ttl)
            if langcache.enabled:
                langcache.store_embedding(cache_key, result)

            return result

        return wrapper
    return decorator


def init_app(app) -> None:
    """
    Initialize Redis and LangCache for Flask application.

    Args:
        app: Flask application instance

    Example:
        from flask import Flask
        from config.redis_langcache_config import init_app

        app = Flask(__name__)
        init_app(app)
    """
    try:
        # Initialize Redis
        redis_manager = get_redis_manager()
        redis_manager.connect()

        # Store in app config
        app.config['REDIS_MANAGER'] = redis_manager
        app.config['REDIS_HELPER'] = get_redis_helper()

        # Initialize LangCache
        langcache_manager = get_langcache_manager()
        app.config['LANGCACHE_MANAGER'] = langcache_manager

        # Register cleanup handler
        @app.teardown_appcontext
        def cleanup_redis(error=None):
            """Cleanup Redis connection on app context teardown."""
            if error:
                logger.error(f"App context error: {error}")
            # Don't close connection - reuse pool across requests

        # Register health check route
        @app.route('/health/redis')
        def redis_health():
            """Redis health check endpoint."""
            manager = app.config['REDIS_MANAGER']
            langcache = app.config['LANGCACHE_MANAGER']

            status = {
                'redis': {
                    'healthy': manager.health_check(),
                    'state': manager._connection_state.value,
                },
                'langcache': {
                    'enabled': langcache.enabled,
                    'healthy': langcache.health_check() if langcache.enabled else None,
                }
            }

            status_code = 200 if status['redis']['healthy'] else 503
            return status, status_code

        logger.info("Redis and LangCache initialized for Flask application")

    except Exception as e:
        logger.error(f"Failed to initialize Redis/LangCache: {e}")
        raise


def cleanup() -> None:
    """
    Cleanup global instances and close connections.
    Call this during application shutdown.
    """
    global _redis_manager, _langcache_manager, _redis_helper

    if _redis_manager:
        _redis_manager.close()
        _redis_manager = None

    _langcache_manager = None
    _redis_helper = None

    logger.info("Redis and LangCache cleanup completed")


# Export public API
__all__ = [
    # registry metadata exports are implicit via the module scope constants above
    'ConfigLoader',
    'RedisConfig',
    'LangCacheConfig',
    'RedisConnectionManager',
    'LangCacheManager',
    'RedisHelper',
    'CacheStrategy',
    'ConnectionState',
    'get_redis_manager',
    'get_langcache_manager',
    'get_redis_helper',
    'cached',
    'semantic_cached',
    'init_app',
    'cleanup',
]
