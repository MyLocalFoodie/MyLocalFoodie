#`app/config/README.md`

```
# Application Configuration Package

## Overview

The `app/config/` package defines **environment-wide**, **feature-level**, and **service-specific** configuration modules for the MyCookBook application.

All configuration modules are **auto-discovered and auto-registered** by the [`ConfigRegistry`](../registries/config/config_registry.py), ensuring every subsystem (e.g. Mongo, Redis, Auth, Payroll, Gunicorn) can register its own configuration without manual imports.

---

## Directory Structure

```

app/config/
├── **init**.py              # Root config package; integrates registry + environment configs
├── base_config.py           # Core Flask environment configurations (Base/Dev/Test/Prod)
│
├── auth/
│    ├── google_oauth_config.py
│    └── README.md
│
├── gunicorn/
│     ├── gunicorn_config.py
│     └── README.md
│
├── mongo/
│     ├── mongoDB_config.py
│     └── README.md
│
├── redis_langcache/
│      ├── redis_langcache_config.py
│      └── README.md
│
└── payroll/
     ├── payroll_config.py
     ├── vic_tax_config.py
     ├── nsw_tax_config.py
     ├── [state]_tax_config.py  # Stubs for other states
     └── README.md

````

---

## 1. Base Configuration (`base_config.py`)

Defines the **primary configuration system** for Flask and core services.

### Key Features
- **Environment-Specific Classes**
  - `Config`: Base class shared by all environments
  - `DevelopmentConfig`, `TestingConfig`, `ProductionConfig`
- **MongoDB Configuration**
  - Connection pooling, timeout, and host control via `.env`
- **Blueprint Auto-Discovery**
  - Detects and registers all Blueprints dynamically
- **Session, CORS, and Security Settings**
  - Session lifetime, secure cookies, CORS origins, CSRF toggles
- **Rate Limiting**
  - Compatible with `Flask-Limiter` via Redis backend
- **Logging**
  - Centralized format, level, and app logger defaults
- **Validation Hook**
  - `validate_config()` ensures critical fields (e.g., Mongo host, session security)
    are verified before runtime initialization

### Usage Example
```python
from app.config import get_config
from flask import Flask

app = Flask(__name__)
app.config.from_object(get_config())
````

---

## 2. Registry Integration

Each configuration module provides metadata and registration hooks used by the **auto-registration framework**:

```python
def register_config(app, registry):
    registry.register_dict(
        key="core.config",
        value={
            "development": DevelopmentConfig,
            "testing": TestingConfig,
            "production": ProductionConfig,
        },
        metadata={
            "version": "1.0.0",
            "namespace": "core",
            "description": "Environment configurations for MyCookBook",
        },
    )
```

This ensures that all configuration data is automatically available for reference under the registry key namespace:
**`config.<module>`** (e.g., `config.auth`, `config.payroll`, `config.mongo`).

---

## 3. Sub-Configuration Modules

Each subdirectory of `/config` provides configuration for a specific system:

| Subdirectory         | Purpose                                                               |
| -------------------- | --------------------------------------------------------------------- |
| **auth/**            | Google OAuth & JWT setup                                              |
| **gunicorn/**        | WSGI server process control for production                            |
| **mongo/**           | MongoEngine / MongoDB Atlas connection & pooling                      |
| **redis_langcache/** | Redis + LangCache API integration for caching & AI assistant memory   |
| **payroll/**         | National and state payroll tax settings (modular + MongoEngine-ready) |

Each of these includes:

* A `README.md` describing its schema and variables
* An `__init__.py` exporting its registry hooks
* One or more `*_config.py` modules defining actual settings

---

## 4. Environment Variables

Most configuration values (URIs, secrets, and feature toggles) are derived from `.env` files.
See the root `.env.example` for the full set of supported variables.

---

## 5. Extending the Configuration

To add a new configuration module:

1. Create a new directory under `app/config/<feature_name>/`.
2. Define `__init__.py` with:

   ```python
   REGISTRY_NAMESPACE = "config.<feature_name>"
   __registry_exports__ = { "get_config": get_config }
   ```
3. Include a `README.md` for maintainability.
4. The registry will auto-register it at startup.

---

## 6. References

* **Blueprint Auto-Discovery** → [`app/registries/blueprint/blueprint_registry.py`](../registries/blueprint/blueprint_registry.py)
* **Model Registration** → [`app/registries/models/models_registry.py`](../registries/models/models_registry.py)
* **Configuration Registry** → [`app/registries/config/config_registry.py`](../registries/config/config_registry.py)

---

## 7. Summary

| Class/Function           | Description                                 |
| ------------------------ | ------------------------------------------- |
| `Config`                 | Base Flask configuration                    |
| `DevelopmentConfig`      | Enables debugging, local MongoDB, open CORS |
| `TestingConfig`          | Unit-test safe, isolated DB                 |
| `ProductionConfig`       | Secure, TLS-enabled, Redis-backed           |
| `get_config()`           | Retrieves the correct environment config    |
| `register_config()`      | Registers config with global registry       |
| `validate_config()`      | Ensures runtime integrity                   |
| `get_registry_exports()` | Exposes config objects for auto-discovery   |

---

**Maintainer:** TechCorp
**Version:** 1.0.0
**Namespace:** `config`
**Last Updated:** 2025-10-28

```
