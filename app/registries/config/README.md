# Config Registry (auto-discovery for `*_config.py`)

**Path:** `app/registries/config/config_registry.py`
**Purpose:** Auto-discover, validate, and register configuration from `app/config/**` into your Flask app — without manual wiring.

---

## Why this exists

As your project grows, configs end up scattered across features (auth, email, payroll, etc.). This registry:

* Finds every `*_config.py` under `app/config/**`
* Loads **dict configs** and **class-based Flask configs**
* Merges dicts with **priority control**
* Runs **validators** safely
* Exposes a clean **programmatic API** and mounts merged results under `app.config["FEATURE_CONFIGS"]`

It complements your central/base config (e.g. `base_config.py` / `get_config`) — it does **not** replace it.

---

## Quick Start

1. **Keep your registry here**

```
app/
  registries/
    config/
      config_registry.py   ← this file
```

2. **Author configs under `app/config/**`**
   Any module ending with `_config.py` is discovered.

Example structure:

```
app/
  config/
    base_app_config.py            # optional: class-based Flask Configs
    auth/
      oauth_config.py             # CONFIG / CONFIGS dict(s), optional validators
    email/
      smtp_config.py
```

3. **Wire it in your app factory**

```python
# app/__init__.py
from app.registries.config.config_registry import autoload_configs, apply_env_class_to_app

def create_app(config_name=None):
    app = Flask(__name__)
    # ... load your base config here (get_config, env vars, etc.)

    # Discover dict configs & config classes under app/config/**
    autoload_configs(app)

    # Optionally apply a class-based Config by environment name (e.g., "development", "production")
    apply_env_class_to_app(app, env_name=os.getenv("FLASK_ENV", "development"))

    return app
```

---

## What the registry understands

### 1) Dict configs

Inside a `*_config.py` you can export **either** a single dict or multiple dicts:

#### Single dict (`CONFIG`)

```python
# app/config/email/smtp_config.py
CONFIG_NAMESPACE = "email.smtp"    # optional; otherwise derived from module path
CONFIG_PRIORITY = 120               # optional; default 100 (higher wins)

CONFIG = {
    "host": "smtp.example.com",
    "port": 587,
    "tls": True,
}
```

#### Multiple dicts (`CONFIGS`)

```python
# app/config/auth/oauth_config.py
CONFIG_NAMESPACE = "auth"          # optional prefix for keys
CONFIG_PRIORITY = 110

CONFIGS = {
    "oauth": {
        "client_id": "xxx",
        "client_secret": "yyy",
    },
    "scopes": {
        "default": ["profile", "email"]
    },
}
# Resulting keys:
# - "auth.oauth"
# - "auth.scopes"
```

**Priority:** Higher `CONFIG_PRIORITY` overrides lower when the **same key** appears in different files.
**Where they go:** After discovery, merged dicts are mounted at `app.config["FEATURE_CONFIGS"]`.

Access:

```python
email_cfg = app.config["FEATURE_CONFIGS"].get("email.smtp", {})
```

### 2) Validators

* **List of callables**: `VALIDATORS = [fn1, fn2, ...]`
* **Single function**: `def validate_config(merged: dict): ...`

Validators receive the **fully merged** mapping (all keys & dicts). Any exceptions are caught and logged (non-fatal).

```python
# app/config/email/smtp_config.py
def validate_config(merged):
    smtp = merged.get("email.smtp", {})
    if not smtp.get("host"):
        raise ValueError("email.smtp.host is required")
```

### 3) Custom registration hook

```python
def register_config(app, registry):
    registry.register_dict("custom.feature", {"enabled": True}, priority=150)
```

### 4) Class-based Flask configs

Classes ending with `Config` (e.g., `DevelopmentConfig`, `TestingConfig`, `ProductionConfig`) are collected. You can apply one to `app.config`:

```python
from app.registries.config.config_registry import apply_env_class_to_app
apply_env_class_to_app(app, env_name="production")
# or by exact class name:
from app.registries.config.config_registry import apply_selected_class_to_app
apply_selected_class_to_app(app, "ProductionConfig")
```

Applying a class copies **UPPERCASE** attributes into `app.config`.

---

## API Reference

### Top-level functions

```python
from app.registries.config.config_registry import (
    autoload_configs,
    get_config_registry,
    apply_env_class_to_app,
    apply_selected_class_to_app,
    apply_and_mount_all,
)
```

* `autoload_configs(app) -> int`
  Scan and import `*_config.py` modules, register dicts/classes, run validators, and mount merged dicts at `app.config["FEATURE_CONFIGS"]`. Returns count of scanned modules.

* `get_config_registry(app) -> ConfigRegistry`
  Fetch the singleton registry attached at `app.extensions["config_registry"]`.

* `apply_env_class_to_app(app, env_name: str | None) -> str | None`
  Choose a class whose name starts with the `env_name` (case-insensitive) and apply it to `app.config`. Returns the applied class name or `None`.

* `apply_selected_class_to_app(app, class_name: str) -> None`
  Apply an exact class by name to `app.config`.

* `apply_and_mount_all(app, env_name: str | None)`
  Convenience: `autoload_configs` → `apply_env_class_to_app` → mount merged dicts again.

### `ConfigRegistry` methods (selected)

* `register_dict(key, mapping, priority=100)`
* `register_dicts(items: dict[str, dict], priority=100, namespace: str | None=None)`
* `register_class(cls)`
* `register_validator(fn)`
* `get_dict(key) -> dict | None`
* `get_merged() -> dict`
* `get_classes() -> dict[str, type]`
* `mount_feature_configs(app)`

---

## Configuration knobs (optional)

Set in your base config if you want to tweak discovery:

```python
CONFIG_PACKAGES = ["app.config"]                 # roots to scan
CONFIG_EXCLUDE = {"__pycache__", "tests"}        # basenames to skip
CONFIG_ALLOW_OVERWRITE = True                    # allow higher-priority overwrite
CONFIG_LOG_LEVEL = "INFO"                        # or "DEBUG"
```

---

## Example end-to-end

**1) Write configs**

```python
# app/config/payroll/rates_config.py
CONFIG_NAMESPACE = "payroll"
CONFIGS = {
    "super": {"rate": 0.11},
    "hours": {"standard_weekly": 38},
}
```

```python
# app/config/base_app_config.py
class DevelopmentConfig:
    DEBUG = True
    CORS_ORIGINS = "*"

class ProductionConfig:
    DEBUG = False
    CORS_ORIGINS = ["https://yourdomain.com"]
```

**2) Wire in factory**

```python
def create_app(config_name=None):
    app = Flask(__name__)
    # load base config...
    autoload_configs(app)
    apply_env_class_to_app(app, env_name=os.getenv("FLASK_ENV", "development"))
    return app
```

**3) Use merged dicts**

```python
cfg = app.config["FEATURE_CONFIGS"]
super_rate = cfg.get("payroll.super", {}).get("rate", 0.11)
```

---

## Migration tips

* You can keep existing `base_config.py`/`get_config()`; this registry **adds** feature configs without polluting top-level `app.config`.
* If two modules register the same dict key, set `CONFIG_PRIORITY` so the intended one wins.
* Use `CONFIG_NAMESPACE` to avoid collisions and to create tidy, hierarchical keys (`"auth.oauth"`, `"email.smtp"`).

---

## Troubleshooting

* **Nothing discovered?** Check file names end with `_config.py` and the modules import without errors.
* **Key collision?** Raise `CONFIG_PRIORITY` in the module you want to win.
* **Validator failure?** Exceptions are logged (warning) but don’t stop boot; fix inputs and re-run.
* **Class not applied?** Ensure the class name ends with `Config` and exists in a discovered module.

Increase verbosity:

```python
app.config["CONFIG_LOG_LEVEL"] = "DEBUG"
```

---

## Testing (quick smoke)

```python
def test_config_registry_smoke(app):
    from app.registries.config.config_registry import autoload_configs, get_config_registry
    count = autoload_configs(app)
    assert count >= 1

    reg = get_config_registry(app)
    merged = reg.get_merged()
    assert isinstance(merged, dict)
```

---

## Security & Ops

* Keep secrets in environment variables or your secret manager; reference them in dict configs at runtime (don’t commit secrets).
* Validators are a great place to enforce required settings for production.
* Avoid placing heavy logic or external calls in config modules — discovery happens at startup.

---

## License & Ownership

This registry is part of the Le Repertoire / MyCookBook backend.
Ownership: Platform/Backend team. Changes should be code-reviewed and deployed through the usual pipeline.
