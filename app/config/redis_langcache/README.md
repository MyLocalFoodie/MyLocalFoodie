---

# `app/config/redis_langcache/README.md`

````
# Redis + LangCache Configuration

Production-ready configuration and helpers for wiring Redis and optional LangCache
(semantic cache) into the Flask app. Provides:

- Environment-driven, validated config (no secrets in code)
- Secure connection pooling, optional TLS, health checks
- Retry/backoff and robust error handling
- Decorators for classic and semantic caching
- Registry metadata for auto-discovery via `config_registry`
- Simple Flask integration helpers: `init_app(app)` and `cleanup()`

> Module source: `app/config/redis_langcache/redis_langcache_config.py`  
> Health endpoint: `/health/redis` (registered by `init_app`)  
> Auto-discovery constants: `CONFIG_NAMESPACE`, `CONFIG_PRIORITY`, `CONFIG_VERSION`, `CONFIGS` :contentReference[oaicite:1]{index=1}

---

## Environment Variables

Required (for Redis):

- `REDIS_HOST`
- `REDIS_PORT` (int)
- `REDIS_DB` (0–15)
- `REDIS_PASSWORD`

Optional (Redis defaults shown):

- `REDIS_MAX_CONNECTIONS` (default: 50)
- `REDIS_SOCKET_TIMEOUT` (default: 5)
- `REDIS_CONNECT_TIMEOUT` (default: 5)
- `REDIS_SSL` (`true`/`false`, default: `true`)

Optional (LangCache — enables semantic caching when **all** present):

- `LANGCACHE_API` (API key)
- `LANGCACHE_CACHE_ID` (**preferred**)  
  _Compatibility:_ `LANGCAHE_CACHE_ID` is also accepted if present
- `SERVICE_NAME`
- `LANGCACHE_TIMEOUT` (default: 10)

If semantics vars are partially present, the module logs a warning and continues
with semantic caching disabled. :contentReference[oaicite:2]{index=2}

---

## Quick Start (Flask App Factory)

```python
# app/__init__.py
from flask import Flask
from app.config.redis_langcache import init_app as init_redis_langcache

def create_app():
    app = Flask(__name__)
    # ... load base config / env ...
    init_redis_langcache(app)  # wires managers and registers /health/redis
    return app
````

At runtime you’ll have:

```python
redis_manager = app.config["REDIS_MANAGER"]          # RedisConnectionManager
redis_helper  = app.config["REDIS_HELPER"]           # RedisHelper
langcache     = app.config["LANGCACHE_MANAGER"]      # LangCacheManager
```

---

## Caching Decorators

### Classic cache

```python
from app.config.redis_langcache import cached

@cached(ttl=600, key_prefix="user")
def get_user_summary(user_id: str):
    # expensive work...
    return {"id": user_id, "score": 42}
```

### Semantic cache (optional)

```python
from app.config.redis_langcache import semantic_cached

@semantic_cached(ttl=1800, similarity_threshold=0.9)
def generate_menu_suggestions(context: dict):
    # call LLM / heavy logic...
    return {"menu": ["A", "B", "C"]}
```

> When LangCache is not fully configured, `semantic_cached` falls back to classic
> Redis caching only. 

---

## Health & Operations

* **Health check:** `GET /health/redis` → JSON showing Redis state and (if enabled) LangCache health.
* **Pool reuse:** Connections are pooled and reused; they are not closed per request.
* **Cleanup:** On shutdown, you may call `cleanup()` (safe no-op if already cleaned).

```python
from app.config.redis_langcache import cleanup

def on_shutdown():
    cleanup()
```

---

## Troubleshooting

* **Missing env vars:** The loader raises `ValueError` if required Redis vars are missing; check your `.env` or deployment secrets. 
* **TLS issues:** Set `REDIS_SSL=false` for local/plaintext development. For production, prefer TLS.
* **Slow requests:** Consider increasing `REDIS_MAX_CONNECTIONS` and verify network latency.
* **Semantic cache disabled:** Ensure all three are present: `LANGCACHE_API`, `LANGCACHE_CACHE_ID`, `SERVICE_NAME`. (`LANGCAHE_CACHE_ID` is accepted but should be corrected.) 

---

## Registry Notes

This package exposes registry constants and a `register_config(app, registry)` hook.
The config registry can merge `CONFIGS` under the namespaced key
`cache.redis_langcache.settings` and optionally run `validate_config(merged)` to warn
about misconfiguration. 

````
