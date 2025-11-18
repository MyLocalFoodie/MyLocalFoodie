---

# `app/registries/routes/README.md`

````markdown
# Routes Registry

**Path:** `app/registries/routes/routes_registry.py`  
**Purpose:** Automatically discover and register **endpoint/UI route blueprints** under `app/routes/**` whose files end with `_routes.py`.

> Mirrors conventions used by the Blueprint Registry (metadata, logging, discovery), but scoped to *page/route* blueprints. Discovery targets `_routes.py` instead of `bp.py`.  

## 🚀 Overview

Drop a `*_routes.py` module anywhere under `app/routes/**` and export a Flask `Blueprint` (or `get_blueprint()`): the **Routes Registry** will auto-discover and register it at startup. This keeps `app/__init__.py` clean and supports true plug-and-play UI routes.

## 🔎 Discovery Rules

- Scan roots (configurable): default `["app.routes"]`
- Include modules whose fully-qualified name **ends with `_routes`**
- Exclude common folders: `{"__pycache__", "tests", "legacy"}` (configurable)

## ✅ Exports Expected

A `_routes.py` module must expose **one** of:

### Option A — Function accessor

```python
def get_blueprint() -> Blueprint: ...
````

### Option B — Variable blueprint

* `bp`, or
* `blueprint`, or
* any variable named with suffix `*_bp`

## 🧩 Optional Metadata (if defined)

* `__bpname__`: human-friendly name (defaults to blueprint name)
* `__bpprefix__`: explicit prefix (if not set on the blueprint)
* `__bptag__`: tag/category for logs
* `__bpdescription__`: description for logs/docs
* `__version__`: semantic version

## ⚙️ App Factory Usage

```python
from app.registries.routes import autoload_routes

def create_app():
    app = Flask(__name__)
    autoload_routes(app)
    return app
```

## 🔧 App Config Keys

| Key                      | Type       | Default               | Purpose                             |
| ------------------------ | ---------- | --------------------- | ----------------------------------- |
| `ROUTES_PACKAGES`        | list[str]  | `["app.routes"]`      | Roots to scan                       |
| `ROUTES_EXCLUDE`         | set[str]   | `{"__pycache__",...}` | Names to ignore                     |
| `ROUTES_FILE_PATTERNS`   | tuple[str] | `("_routes",)`        | Basename suffixes to include        |
| `ROUTES_LOG_LEVEL`       | str        | `"INFO"`              | Logging level                       |
| `ROUTES_REGISTER_ERRORS` | bool       | `True`                | Skip bad modules instead of raising |

## 🧪 Example

```
app/
└── routes/
    └── main/
        └── main_routes.py   ← auto-discovered (ends with _routes.py)
```

See `app/routes/main/main_routes.py` example in this change set.

## 🔐 Notes

Keep privileged actions behind appropriate auth middleware. Avoid importing dynamic/untrusted code.

---

**Related:** See the **Blueprint Registry** for API/feature blueprints and its conventions — this registry mirrors those behaviors for endpoint routes.

````

---

# Example endpoints blueprint

> This serves the login page at `/` using `templates/index.html`. The blueprint file name ends with `_routes.py` so it’s auto-discovered by the new Routes Registry.

## `app/routes/main/main_routes.py`

```python
# app/routes/main/main_routes.py
from __future__ import annotations

import logging
from flask import Blueprint, render_template, current_app

logger = logging.getLogger(__name__)

__bpname__ = "main_routes_bp"
__bpprefix__ = ""  # root
__bptag__ = "routes"
__bpdescription__ = "Public landing and entry routes (login/home)."
__version__ = "1.0.0"

bp = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


@bp.get("/")
def index():
    """
    Serve the application login/entry page.
    Renders templates/index.html (which handles auth and redirects post-login).
    """
    return render_template("index.html")


def get_blueprint():
    """Explicit accessor for registry compatibility."""
    return bp


def register_blueprint(app):
    """Optional post-registration hook; keep light-weight (no I/O)."""
    logger.info("Route blueprint '%s' registered at prefix '%s'", bp.name, bp.url_prefix or "/")
````

---

## How to wire it (quick)

In your **app factory** (where you already call the blueprint registry), add:

```python
from app.registries.routes import autoload_routes

# ...
autoload_routes(app)
```
