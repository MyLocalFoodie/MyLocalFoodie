# Models Registry

**Path:** `app/registries/models/models_registry.py`
**Purpose:** Auto-discover, validate, and register data models from `app/models/**` so they are globally available without manual imports. Optimized for **MongoEngine** (Documents & EmbeddedDocuments), with optional support for factories and explicit export maps.

---

## Why use a Models Registry?

As your domain grows, model definitions land across multiple feature folders. The registry:

* Recursively finds `*_models.py` under `app/models/**`
* Imports modules safely and **auto-registers** public model classes
* Supports **explicit export maps** (`MODEL_EXPORTS`) and **namespaces** (`MODEL_NAMESPACE`)
* Optionally runs a per-module `init_models(app, registry)` hook (indexes, signals, etc.)
* Exposes a clean API to fetch models by key (e.g., `"kitchen.Recipe"`)

It complements your ODM (MongoEngine) and your existing app factory—no more fragile, central imports.

---

## Quick Start

1. Keep the registry here:

```
app/
  registries/
    models/
      models_registry.py   ← this file
```

2. Define your models anywhere under `app/models/**` with filenames ending in `_models.py`:

```
app/
  models/
    recipe/
      recipe_models.py     ← discovered
    payroll/
      staff_models.py      ← discovered
```

3. Wire the registry in your app factory (after MongoEngine init):

```python
# app/__init__.py
from app.registries.models.models_registry import autoload_models

def create_app(config_name=None):
    app = Flask(__name__)
    # ... load config, init db = MongoEngine(app), etc.
    autoload_models(app)     # discover/register all models
    return app
```

---

## What the registry discovers

* **MongoEngine** `Document` and `EmbeddedDocument` classes
* **Factories / helpers** you explicitly export (see `MODEL_EXPORTS`)
* Any class/function you list in `__all__` (explicit export list wins)
* Heuristic scan of public classes/functions (fallback when neither `MODEL_EXPORTS` nor `__all__` provided)

> When multiple exports are present, precedence is:
>
> 1. `MODEL_EXPORTS` (dict)
> 2. `__all__` (list of names)
> 3. Public classes/functions heuristic

---

## Namespacing & Keys

By default, keys use the **qualified name**:
`"app.models.recipe.recipe_models.Recipe"`

For friendlier, stable keys, set a **namespace** in your module:

```python
# app/models/recipe/recipe_models.py
from mongoengine import Document, StringField

MODEL_NAMESPACE = "kitchen"   # keys will be "kitchen.Recipe"

class Recipe(Document):
    name = StringField(required=True)

__all__ = ["Recipe"]
```

Registered keys now include:

* `kitchen.Recipe` (class)
* Full dotted key still available (module & class)

---

## Explicit export maps

If you want total control over what gets registered or to expose factories too:

```python
# app/models/recipe/recipe_models.py
from mongoengine import Document, StringField

MODEL_NAMESPACE = "kitchen"

class Recipe(Document):
    name = StringField(required=True)

def recipe_factory(**kw):
    return Recipe(**kw)

MODEL_EXPORTS = {
    "Recipe": Recipe,                # class
    "make_recipe": recipe_factory,   # function/factory
}
```

Now you can fetch both:

```python
reg = get_models_registry(current_app)
Recipe = reg.get_class("kitchen.Recipe")
make_recipe = reg.get_func("kitchen.make_recipe")
```

---

## Module initialization hook (optional)

Perform per-module setup when discovered (create indexes, signals, etc.):

```python
def init_models(app, registry):
    # Example: create indexes once at boot
    from mongoengine import get_db
    db = get_db()  # uses the active connection
    # db['recipes'].create_index('name', unique=True)  # if using raw pymongo
    # Or rely on MongoEngine auto indexes at connection time
```

> The registry calls `init_models(app, registry)` **after** registering that module’s exports. Exceptions are logged and do not crash boot.

---

## Using registered models

```python
from flask import current_app
from app.registries.models.models_registry import get_models_registry

reg = get_models_registry(current_app)

# Retrieve by friendly key (if MODEL_NAMESPACE provided)
Recipe = reg.get_class("kitchen.Recipe")
doc = Recipe(name="Bouillabaisse").save()

# Or by full dotted key
User = reg.get_class("app.models.auth.user_models.User")

# Optional helpers if you exported them
build_user = reg.get_func("auth.build_user")
```

You can also introspect:

```python
reg.all_classes()   # dict[str, type]
reg.all_funcs()     # dict[str, callable]
reg.all_modules()   # dict[str, ModuleType]
```

---

## Configuration knobs (optional)

Set via `app.config`:

| Key                      | Type      | Default                                         | Purpose                                                 |
| ------------------------ | --------- | ----------------------------------------------- | ------------------------------------------------------- |
| `MODELS_PACKAGES`        | list[str] | `["app.models"]`                                | Package roots to scan                                   |
| `MODELS_EXCLUDE`         | set[str]  | `{"__pycache__", "tests", "legacy", "contrib"}` | Skip basenames                                          |
| `MODELS_ALLOW_OVERWRITE` | bool      | `False`                                         | Allow later modules to overwrite same key               |
| `MODELS_LOG_LEVEL`       | str       | `"INFO"`                                        | Registry log level                                      |
| `MODELS_CREATE_INDEXES`  | bool      | `False`                                         | If true, call model `.ensure_indexes()` where available |
| `MODELS_EAGER_IMPORT`    | bool      | `False`                                         | Import full package trees upfront (rarely needed)       |

> If you enable `MODELS_CREATE_INDEXES`, the registry will call `ensure_indexes()` on registered MongoEngine `Document` classes after discovery. Use with care in multi-process deployments (perform in one admin job at deploy time).

---

## File naming conventions

* Discoverable modules must end with **`_models.py`**
  Examples:

  * `app/models/recipe/recipe_models.py`
  * `app/models/auth/user_models.py`
  * `app/models/kitchen/ingredient_models.py`

* Prefer a **single feature per file** and **explicit `__all__`** for clarity.

---

## Example modules

**1) Simple document**

```python
# app/models/auth/user_models.py
from mongoengine import Document, StringField, EmailField, BooleanField

MODEL_NAMESPACE = "auth"

class User(Document):
    email = EmailField(required=True, unique=True)
    name = StringField()
    is_active = BooleanField(default=True)

__all__ = ["User"]
```

**2) Embedded document + factory**

```python
# app/models/order/order_models.py
from mongoengine import Document, EmbeddedDocument, StringField, EmbeddedDocumentField, ListField, IntField

MODEL_NAMESPACE = "orders"

class LineItem(EmbeddedDocument):
    sku = StringField(required=True)
    qty = IntField(min_value=1, default=1)

class Order(Document):
    number = StringField(required=True, unique=True)
    items = ListField(EmbeddedDocumentField(LineItem))

def build_order(number, items):
    return Order(number=number, items=items)

MODEL_EXPORTS = {
    "Order": Order,
    "LineItem": LineItem,
    "build_order": build_order,
}
```

---

## Registry API (summary)

```python
from app.registries.models.models_registry import (
    autoload_models,
    attach_models_registry,
    get_models_registry,
)

# autoload_models(app) -> int
#   Scans packages, imports modules, registers classes/funcs/modules,
#   calls per-module init hooks, and (optionally) ensures indexes.

# attach_models_registry(app) -> ModelsRegistry
#   Attaches/returns the registry (stored in app.extensions["models_registry"]).

# get_models_registry(app) -> ModelsRegistry
#   Fetch the active singleton registry.
```

**ModelsRegistry (selected methods):**

* `register_module(key: str, module: ModuleType)`
* `register_class(key: str, cls: type)`
* `register_func(key: str, fn: callable)`
* `get_class(key: str) -> type | None`
* `get_func(key: str) -> callable | None`
* `get(key: str) -> Any | None`
* `all_classes() / all_funcs() / all_modules() -> dict`

---

## Integration notes

* Ensure **MongoEngine** is initialized **before** `autoload_models(app)` so `Document` classes bind to the active connection.
* For blueprints or CLI commands that need models, use `get_models_registry(current_app)` instead of importing modules directly—this avoids circular imports and keeps startup clean.
* If you also use the **Utils Registry**, you can share namespacing patterns (`MODEL_NAMESPACE="payroll"`, `UTIL_NAMESPACE="payroll"`) for consistency.

---

## Testing

```python
def test_models_registry_smoke(app):
    from app.registries.models.models_registry import autoload_models, get_models_registry
    count = autoload_models(app)
    assert count >= 1

    reg = get_models_registry(app)
    # Example key depending on your module namespace:
    assert reg.get_class("kitchen.Recipe") is not None
```

---

## Troubleshooting

* **Not discovered?** Check the file ends with `_models.py` and imports cleanly.
* **Duplicate key warning?** Add/adjust `MODEL_NAMESPACE` or disable overwrites (`MODELS_ALLOW_OVERWRITE=False`).
* **Indexes on every boot?** Keep `MODELS_CREATE_INDEXES=False` and run index creation in a migration/admin job.
* **EmbeddedDocument not found?** Ensure it’s exported via `__all__` or `MODEL_EXPORTS`.

---

## Ownership

Part of the Le Repertoire / MyCookBook backend platform.
Owned by **Backend / Platform Engineering**.
Changes should maintain compatibility with the broader auto-registration ecosystem (blueprints, utils, config).
