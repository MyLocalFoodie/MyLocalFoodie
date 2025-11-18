# Utils Registry

**Path:** `app/registries/utils/utils_registry.py`
**Purpose:** Automatically discover, import, and register utility modules from `app/utils/**`, making functions and helper modules globally available across the project — no manual imports needed.

---

## 🚀 Overview

The **Utils Registry** provides a plug-and-play discovery and registration system for all utility modules in your Flask application.

It scans `app/utils/**` recursively for any file ending in `_utils.py`, imports it, and registers all exported functions, classes, and constants into a **central registry namespace** for global access.

This enables a modular, self-organizing utilities layer: simply drop a new utility file in, and it becomes instantly usable anywhere in the application.

---

## 🧭 Example Directory Layout

```
app/
  utils/
    payroll/
      taxRates_utils.py
      accrualRates_utils.py
    text_utils.py
    date_utils.py
  registries/
    utils/
      utils_registry.py   ← this file
```

After boot:

```
app.extensions["utils_registry"]
  ├── payroll.taxRates
  ├── payroll.accrualRates
  ├── text
  ├── date
```

All public functions, classes, and explicitly exported symbols become immediately accessible.

---

## 🧩 Why use the Utils Registry

✅ **Auto-discovery** — no more repetitive imports
✅ **Global access** — use any registered util from one shared namespace
✅ **Namespace isolation** — preserves logical grouping (`payroll.taxRates`, etc.)
✅ **Automatic cleanup** — removed files vanish from registry on restart
✅ **Consistent naming** — keys derived from relative paths (`app/utils/payroll/taxRates_utils.py → payroll.taxRates`)

---

## ⚙️ How to Use

### 1️⃣ In your app factory

```python
# app/__init__.py
from app.registries.utils.utils_registry import autoload_utils

def create_app(config_name=None):
    app = Flask(__name__)
    # Initialize utils registry
    autoload_utils(app)
    return app
```

### 2️⃣ Write your utility module

```python
# app/utils/payroll/taxRates_utils.py
def calculate_tax(income):
    ...
    return amount

def calculate_super(pay):
    ...
    return super_amount

__all__ = ["calculate_tax", "calculate_super"]
UTIL_NAMESPACE = "payroll.taxRates"
UTIL_VERSION = "1.0.0"
```

### 3️⃣ Use anywhere

```python
from flask import current_app
reg = current_app.extensions["utils_registry"]

tax_fn = reg.get_func("payroll.taxRates.calculate_tax")
amount = tax_fn(72000)
```

Or fetch the whole module:

```python
mod = reg.get_module("payroll.taxRates")
mod.calculate_tax(72000)
```

---

## 🧠 Discovery Rules

| Rule                     | Description                                                                                              |
| ------------------------ | -------------------------------------------------------------------------------------------------------- |
| **Filename pattern**     | Must end with `_utils.py`                                                                                |
| **Namespace**            | Derived from subdirectory path under `app/utils` (e.g. `payroll/taxRates_utils.py` → `payroll.taxRates`) |
| **Explicit export list** | If present, `__all__` defines what to register                                                           |
| **Explicit namespace**   | You may set `UTIL_NAMESPACE = "custom.name"`                                                             |
| **Fallback**             | Public (non-underscore) functions/classes registered automatically if no `__all__` defined               |
| **Version metadata**     | Optional `UTIL_VERSION` stored in registry metadata                                                      |
| **Init hook**            | Optional `init_utils(app, registry)` called after import                                                 |

---

## 🧱 Example Module Variants

### ✅ Minimal Utility

```python
# app/utils/date_utils.py
from datetime import datetime

def today_str():
    return datetime.utcnow().strftime("%Y-%m-%d")
```

### ✅ Explicit Exports and Namespace

```python
# app/utils/payroll/accrualRates_utils.py
__all__ = ["calculate_leave", "get_entitlements"]
UTIL_NAMESPACE = "payroll.accrualRates"

def calculate_leave(...):
    ...

def get_entitlements(...):
    ...
```

### ✅ Module Init Hook

```python
def init_utils(app, registry):
    print(f"Initialized payroll utils for {app.name}")
```

---

## 🧰 Registry API

```python
from app.registries.utils.utils_registry import (
    autoload_utils,
    get_utils_registry,
    attach_utils_registry,
)
```

### `autoload_utils(app) -> int`

Scans `app/utils/**` for all `*_utils.py` modules, imports and registers them, runs init hooks, and stores everything under `app.extensions["utils_registry"]`.
Returns the number of successfully registered modules.

### `get_utils_registry(app)`

Retrieves the active registry instance from `app.extensions["utils_registry"]`.

### `attach_utils_registry(app)`

Initializes a new registry if not already attached. Returns the registry object.

---

## 🔍 Registry Accessors

| Method                          | Description                                                                   |
| ------------------------------- | ----------------------------------------------------------------------------- |
| `get_func(key: str)`            | Retrieve a callable by fully-qualified key (`payroll.taxRates.calculate_tax`) |
| `get_module(namespace: str)`    | Retrieve the entire module object                                             |
| `get_all()`                     | Return all registered utilities as `{key: object}`                            |
| `get_namespace(namespace: str)` | Return all items under a namespace                                            |
| `reload_utils(app)`             | Re-scan and refresh all utility modules                                       |
| `summary()`                     | Print a formatted list of registered utils                                    |
| `metadata(namespace)`           | Return module version / file path info if available                           |

---

## ⚡ Configuration (optional)

In your `app.config`:

| Key                       | Default                    | Description                                          |
| ------------------------- | -------------------------- | ---------------------------------------------------- |
| `UTILS_PACKAGES`          | `["app.utils"]`            | Base packages to scan                                |
| `UTILS_EXCLUDE`           | `{"__pycache__", "tests"}` | Folders to ignore                                    |
| `UTILS_ALLOW_OVERWRITE`   | `False`                    | Whether later modules can overwrite earlier exports  |
| `UTILS_LOG_LEVEL`         | `"INFO"`                   | Logging verbosity                                    |
| `UTILS_RELOAD_ON_REQUEST` | `False`                    | If true, refresh utils on each app reload (dev only) |

---

## 🧩 Example: Payroll Utility Suite

```
app/utils/payroll/
├── accrualRates_utils.py
├── taxRates_utils.py
└── super_utils.py
```

Each file exposes its own logic and metadata:

```python
# app/utils/payroll/super_utils.py
__all__ = ["calculate_super"]
UTIL_NAMESPACE = "payroll.super"

def calculate_super(gross):
    return round(gross * 0.11, 2)
```

All are auto-discovered as:

```
Registry keys:
  payroll.accrualRates.calculate_leave
  payroll.taxRates.calculate_tax
  payroll.super.calculate_super
```

---

## 🧪 Testing the Registry

```python
def test_utils_registry_smoke(app):
    from app.registries.utils.utils_registry import autoload_utils, get_utils_registry
    count = autoload_utils(app)
    assert count >= 1

    reg = get_utils_registry(app)
    assert "payroll.taxRates.calculate_tax" in reg.get_all()
```

---

## 🧰 Developer Notes

* Prefer **explicit exports (`__all__`)** to ensure only intended utilities are registered.
* Avoid circular imports — utility files should remain standalone.
* Use namespaces (`UTIL_NAMESPACE`) to group related features (`"payroll"`, `"auth"`, `"recipes"`).
* Registry auto-reload (optional) is ideal for development but disable in production.
* All registry lookups are **read-only** at runtime — mutation is discouraged.

---

## 🔐 Security & Maintenance

* The registry imports modules dynamically; **never commit sensitive credentials or logic that executes on import**.
* Keep side effects inside guarded hooks (`init_utils`), not top-level code.
* Ensure any new `_utils.py` passes linting and loads cleanly before deployment.

---

## 🧭 Summary

| Feature        | Description                                         |
| -------------- | --------------------------------------------------- |
| Auto-Discovery | Finds all `_utils.py` recursively                   |
| Namespacing    | Uses subdirectory path or explicit `UTIL_NAMESPACE` |
| Export Control | Honors `__all__` and `MODEL_EXPORTS`-style maps     |
| Metadata       | Tracks version, file, and module info               |
| Safety         | Isolated imports, logged errors, safe fallbacks     |
| Extensibility  | Pluggable via `init_utils(app, registry)` hook      |

---

## 🪪 Ownership

Part of the **Le Repertoire / MyCookBook backend platform**.
Maintained by the **Backend & Platform Engineering Team**.
Modifications must preserve full compatibility with the auto-registration system
(`models_registry`, `blueprint_registry`, `config_registry`, etc.).
