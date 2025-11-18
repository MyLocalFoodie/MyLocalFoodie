# Blueprint Registry

**Path:** `app/registries/blueprint/blueprint_registry.py`
**Purpose:** Automatically discover, register, and initialize all Flask blueprints under `app/api/**`, `app/modules/**`, and related feature directories without manual imports.

---

## 🚀 Overview

The **Blueprint Registry** provides **automatic blueprint discovery and registration**.
Instead of manually importing and registering every blueprint in `app/__init__.py`, this registry recursively scans for valid blueprint modules, imports them, and registers them to the Flask app dynamically.

This ensures:

* **Separation of concerns** between route logic and registration logic
* **Plug-and-play feature modules** (drop in a new blueprint file and it just works)
* **Automatic prefixing** based on directory hierarchy (e.g. `/api/v1/features/auth`)
* **Compatibility with versioned API structures (`app/api/v1/...`)**
* **Full logging and error isolation** per blueprint

---

## 🧭 Directory Layout Example

```
app/
├── api/
│   └── v1/
│       ├── features/
│       │   └── auth/
│       │       └── bp.py          ← defines get_blueprint() or a Blueprint object
│       ├── reports/
│       │   └── bp.py
│       └── dashboard/
│           └── bp.py
├── registries/
│   ├── config/
│   │   └── config_registry.py
│   └── blueprint/
│       └── blueprint_registry.py  ← this file
```

With this layout, all `bp.py` files are **automatically discovered**, imported, and registered.

---

## 🧩 Blueprint Structure Conventions

Each `bp.py` must expose **one** of the following exports:

### ✅ Option 1 — Function-based blueprint

```python
# app/api/v1/features/auth/bp.py
from flask import Blueprint

auth_bp = Blueprint(
    "auth_bp",
    __name__,
    url_prefix="/auth"
)

@auth_bp.route("/login", methods=["GET"])
def login():
    return "Login route"

def get_blueprint():
    """Required by the registry"""
    return auth_bp

# Optional metadata (used by registry if present)
__bpname__ = "auth_bp"
__bpprefix__ = "/auth"
__bptag__ = "auth"
__bpdescription__ = "Authentication endpoints and login handlers"
```

### ✅ Option 2 — Direct Blueprint variable

```python
# app/api/v1/reports/bp.py
reports_bp = Blueprint("reports_bp", __name__, url_prefix="/reports")

@reports_bp.route("/")
def list_reports():
    return "Reports Dashboard"
```

If no `get_blueprint()` function exists, the registry looks for a variable named `bp`, `blueprint`, or any variable ending with `_bp`.

---

## ⚙️ Usage in App Factory

```python
# app/__init__.py
from flask import Flask
from app.registries.blueprint.blueprint_registry import autoload_blueprints

def create_app():
    app = Flask(__name__)
    
    # Discover and register all blueprints
    autoload_blueprints(app)

    return app
```

---

## 🧠 Blueprint Discovery Logic

The registry scans the following paths by default:

```python
DEFAULT_BLUEPRINT_PACKAGES = [
    "app.api",
    "app.modules",
    "app.features"
]
```

Each subpackage is walked recursively using `pkgutil.walk_packages()`.
Every `bp.py` file or module exposing a blueprint is imported and validated.

The following attributes are recognized (if defined in the file):

| Attribute           | Purpose                                |
| ------------------- | -------------------------------------- |
| `__bpname__`        | Human-friendly name of the blueprint   |
| `__bpprefix__`      | Explicit route prefix                  |
| `__bptag__`         | Tag/category for logging               |
| `__bpdescription__` | Optional description used in logs/docs |

---

## 🧱 Example — Auto-discovered Blueprints

```
app/api/v1/features/auth/bp.py
app/api/v1/dashboard/bp.py
app/modules/payroll/bp.py
```

### Result after `autoload_blueprints(app)`:

```
[✓] Registered blueprint: auth_bp (prefix: /auth)
[✓] Registered blueprint: dashboard_bp (prefix: /dashboard)
[✓] Registered blueprint: payroll_bp (prefix: /payroll)
```

Accessible endpoints:

```
/api/v1/auth/login
/api/v1/dashboard/
/api/v1/payroll/
```

---

## 🔍 How it Works (under the hood)

1. **Attach registry**

   ```python
   app.extensions["blueprint_registry"] = BlueprintRegistry()
   ```
2. **Scan**

   * Iterates through all submodules of each `DEFAULT_BLUEPRINT_PACKAGES` root
   * Filters for modules named `bp` or ending with `_bp`
3. **Import**

   * Dynamically imports the module using `importlib.import_module`
4. **Detect Blueprint**

   * Looks for:

     * `get_blueprint()` function
     * or variables ending with `_bp`
5. **Register**

   * Calls `app.register_blueprint()` with the discovered blueprint
   * Applies prefix metadata if provided

---

## 🧰 Developer API

```python
from app.registries.blueprint.blueprint_registry import (
    autoload_blueprints,
    get_blueprint_registry,
)
```

### `autoload_blueprints(app) -> int`

Scans, imports, and registers all valid blueprints.
Returns the number of blueprints successfully registered.

### `get_blueprint_registry(app)`

Retrieves the registry instance from `app.extensions["blueprint_registry"]`.

### `BlueprintRegistry` methods

| Method                               | Description                                          |
| ------------------------------------ | ---------------------------------------------------- |
| `register_blueprint(app, blueprint)` | Manually register a Flask blueprint                  |
| `discover_blueprints()`              | Returns generator of imported modules                |
| `get_all()`                          | Returns a dict of blueprint metadata                 |
| `summary()`                          | Returns a summarized list for logging or diagnostics |

---

## 🧾 Example Log Output

```
[blueprint-registry] scanning app.api...
[blueprint-registry] found 3 blueprints:
  - auth_bp (/auth)
  - dashboard_bp (/dashboard)
  - payroll_bp (/payroll)
[blueprint-registry] successfully registered 3 blueprints
```

---

## ⚡ Advanced Options

Set via `app.config` (optional):

| Key                         | Description                                       | Default                                      |
| --------------------------- | ------------------------------------------------- | -------------------------------------------- |
| `BLUEPRINT_PACKAGES`        | List of package roots to scan                     | `["app.api", "app.modules", "app.features"]` |
| `BLUEPRINT_EXCLUDE`         | Set of basenames to skip                          | `{"__pycache__", "tests", "legacy"}`         |
| `BLUEPRINT_LOG_LEVEL`       | Log verbosity                                     | `"INFO"`                                     |
| `BLUEPRINT_REGISTER_ERRORS` | Whether to log and skip or raise on import errors | `True`                                       |

---

## 🧩 Best Practices

* **Prefix consistency:** use `url_prefix` matching the module’s intent (`/auth`, `/payroll`, `/reports`, etc.).
* **Always expose a `get_blueprint()`** — it’s explicit and works well for future tooling.
* **Keep all route definitions inside `bp.py`**, not scattered across `__init__.py` files.
* **Avoid circular imports** by isolating business logic in separate modules under `app/modules/`.

---

## 🧪 Testing the Registry

```python
def test_blueprint_autodiscovery(app):
    from app.registries.blueprint.blueprint_registry import autoload_blueprints
    count = autoload_blueprints(app)
    assert count > 0

    reg = app.extensions["blueprint_registry"]
    blueprints = reg.get_all()
    assert "auth_bp" in blueprints
```

---

## 🔐 Security Notes

* Blueprints should **not** auto-register routes that perform privileged actions without explicit authentication middleware.
* Avoid defining sensitive endpoints in modules that might be imported dynamically from untrusted sources.

---

## 🧭 Summary

| Feature                | Description                                                  |
| ---------------------- | ------------------------------------------------------------ |
| Auto-Discovery         | Finds all blueprints recursively under specified roots       |
| Auto-Registration      | Registers them to Flask automatically                        |
| Hierarchical Prefixing | Maintains `/api/v1/...` structure                            |
| Metadata Awareness     | Uses `__bpname__`, `__bpprefix__`, `__bptag__`, etc.         |
| Logging & Safety       | Graceful error handling + structured logging                 |
| Compatibility          | Fully compatible with `app/config` + `app/modules` structure |

---

## 🪪 License & Ownership

This registry is part of the **Le Repertoire / MyCookBook backend architecture**.
**Ownership:** Backend / Platform Engineering Team.
Modifications must maintain full compatibility with the existing auto-registration ecosystem (`config_registry`, `models_registry`, `utils_registry`, etc.).
