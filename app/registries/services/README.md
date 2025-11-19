# Services Registry

**Path:** `app/registries/services/services_registry.py`
**Purpose:** Auto-discover, import, and register service modules from feature packages, making business logic services globally available across the project — no manual imports needed.

---

## 🚀 Overview

The **Services Registry** provides a plug-and-play discovery and registration system for all service modules in your Flask application.

It scans feature packages recursively for any file ending in `_services.py` or modules within `services/` directories, imports them, and registers all exported classes and functions into a **central registry namespace** for global access.

This enables a modular, self-organizing service layer: simply drop a new service file in, and it becomes instantly usable anywhere in the application.

---

## 🧭 Example Directory Layout

```
app/
  api/
    v1/
      features/
        calendar/
          services/
            calendar_services.py    ← discovered (in services/ dir)
            calendar_access.py      ← discovered (in services/ dir)
            __init__.py
        auth/
          auth_services.py          ← discovered (*_services.py)
        payroll/
          payroll_services.py       ← discovered (*_services.py)
  registries/
    services/
      services_registry.py          ← this file
```

After boot:

```
app.extensions["services_registry"]
  ├── calendar.CalendarService
  ├── calendar.InvitationService
  ├── calendar.CalendarAccessPolicy
  ├── auth.AuthService
  ├── payroll.PayrollService
```

All public classes and functions become immediately accessible via the registry.

---

## 🧩 Why use the Services Registry

✅ **Auto-discovery** — no more repetitive imports across features
✅ **Global access** — use any registered service from one shared namespace
✅ **Namespace isolation** — preserves logical grouping (`calendar.CalendarService`, etc.)
✅ **Automatic cleanup** — removed files vanish from registry on restart
✅ **Consistent naming** — keys derived from namespaces and class/function names
✅ **Type safety** — separate storage for classes vs functions

---

## ⚙️ How to Use

### 1️⃣ In your app factory

```python
# app/__init__.py
from app.registries.services.services_registry import autoload_services

def create_app(config_name=None):
    app = Flask(__name__)
    # ... other initialization ...

    # Initialize services registry
    autoload_services(app)

    return app
```

### 2️⃣ Write your service module

**Option A: Using SERVICE_EXPORTS (Recommended)**

```python
# app/api/v1/features/calendar/services/calendar_services.py
from typing import List, Optional
from datetime import datetime

SERVICE_NAMESPACE = "calendar"
SERVICE_PRIORITY = 100  # Optional: for override control

class CalendarService:
    """Business logic for calendar operations."""

    @staticmethod
    def get_user_events(user, start: datetime, end: datetime) -> List[Event]:
        # ... implementation ...
        pass

    @staticmethod
    def create_event(user, title: str, start: datetime, end: datetime) -> Event:
        # ... implementation ...
        pass

class InvitationService:
    """Business logic for invitation workflows."""

    @staticmethod
    def send_invitation(user, event_id: str, guest_id: str) -> Invitation:
        # ... implementation ...
        pass

# Explicit exports (recommended)
SERVICE_EXPORTS = {
    "CalendarService": CalendarService,
    "InvitationService": InvitationService,
}
```

**Option B: Using __all__**

```python
# app/api/v1/features/auth/auth_services.py

SERVICE_NAMESPACE = "auth"

class AuthService:
    @staticmethod
    def authenticate(username: str, password: str):
        # ... implementation ...
        pass

def hash_password(password: str) -> str:
    # ... implementation ...
    pass

__all__ = ["AuthService", "hash_password"]
```

### 3️⃣ Use anywhere

```python
from flask import current_app
from app.registries.services.services_registry import get_services_registry

# Get the registry
reg = get_services_registry(current_app)

# Fetch service classes
CalendarService = reg.get_class("calendar.CalendarService")
InvitationService = reg.get_class("calendar.InvitationService")

# Use the services
events = CalendarService.get_user_events(user, start, end)

# Fetch service functions
hash_fn = reg.get_func("auth.hash_password")
hashed = hash_fn("my_password")
```

Or fetch the whole module:

```python
mod = reg.get_module("app.api.v1.features.calendar.services.calendar_services")
CalendarService = mod.CalendarService
```

---

## 🧠 Discovery Rules

| Rule                       | Description                                                                                              |
| -------------------------- | -------------------------------------------------------------------------------------------------------- |
| **Filename pattern**       | Must end with `_services.py` OR be in a directory named `services/`                                      |
| **Namespace**              | Set via `SERVICE_NAMESPACE = "custom.name"` in the module                                                |
| **Explicit export list**   | If present, `SERVICE_EXPORTS` dict or `__all__` list defines what to register                            |
| **Fallback**               | Public (non-underscore) classes/functions registered automatically if no explicit exports                |
| **Priority**               | Optional `SERVICE_PRIORITY` for override control (higher wins)                                           |
| **Init hook**              | Optional `init_services(app, registry)` called after import for setup                                    |
| **Type separation**        | Classes stored separately from functions for type safety                                                 |

---

## 🧱 Example Module Variants

### ✅ Minimal Service (Auto-discovery)

```python
# app/api/v1/features/email/email_services.py
SERVICE_NAMESPACE = "email"

class EmailService:
    @staticmethod
    def send_email(to: str, subject: str, body: str):
        # ... implementation ...
        pass
```

### ✅ Explicit Exports and Namespace

```python
# app/api/v1/features/payroll/payroll_services.py
SERVICE_NAMESPACE = "payroll"
SERVICE_PRIORITY = 120  # Higher priority than defaults

class PayrollService:
    @staticmethod
    def calculate_pay(employee_id: str):
        # ... implementation ...
        pass

def get_tax_rate(state: str) -> float:
    # ... implementation ...
    return 0.0

SERVICE_EXPORTS = {
    "PayrollService": PayrollService,
    "get_tax_rate": get_tax_rate,
}
```

### ✅ Module Init Hook

```python
# app/api/v1/features/search/search_services.py
SERVICE_NAMESPACE = "search"

class SearchService:
    @staticmethod
    def search(query: str):
        # ... implementation ...
        pass

def init_services(app, registry):
    """Called after module is registered."""
    print(f"Search services initialized for {app.name}")
    # Perform any setup (e.g., index creation, connection pooling)

__all__ = ["SearchService"]
```

---

## 🧰 Registry API

```python
from app.registries.services.services_registry import (
    autoload_services,
    get_services_registry,
    attach_services_registry,
    ServicesRegistry,
)
```

### `autoload_services(app) -> int`

Scans configured packages for all service modules, imports and registers them, runs init hooks, and stores everything under `app.extensions["services_registry"]`.

Returns the number of successfully registered items (modules + classes + functions).

### `get_services_registry(app) -> ServicesRegistry`

Retrieves the active registry instance from `app.extensions["services_registry"]`.

### `attach_services_registry(app) -> ServicesRegistry`

Initializes a new registry if not already attached. Returns the registry object.

---

## 🔍 Registry Accessors

| Method                        | Description                                                         |
| ----------------------------- | ------------------------------------------------------------------- |
| `get_class(key: str)`         | Retrieve a service class by fully-qualified key                     |
| `get_func(key: str)`          | Retrieve a service function by fully-qualified key                  |
| `get_module(key: str)`        | Retrieve the entire module object by module path                    |
| `get(key: str)`               | Return class/func/module in precedence order                        |
| `all_classes()`               | Return all registered service classes as `{key: class}`             |
| `all_funcs()`                 | Return all registered service functions as `{key: func}`            |
| `all_modules()`               | Return all registered modules as `{key: module}`                    |
| `register_class(key, cls)`    | Manually register a service class                                   |
| `register_func(key, fn)`      | Manually register a service function                                |
| `clear()`                     | Clear all registered services (mainly for testing)                  |

---

## ⚡ Configuration (optional)

In your `app.config`:

| Key                          | Default                                                       | Description                                         |
| ---------------------------- | ------------------------------------------------------------- | --------------------------------------------------- |
| `SERVICE_PACKAGES`           | `["app.api.v1.features", "app.api.v2.features", "app.modules"]` | Base packages to scan                               |
| `SERVICE_EXCLUDE`            | `{"__pycache__", "tests", "testing", "contrib", "legacy"}`    | Folders to ignore                                   |
| `SERVICES_ALLOW_OVERWRITE`   | `False`                                                       | Whether later modules can overwrite earlier exports |
| `SERVICE_LOG_LEVEL`          | `"INFO"`                                                      | Logging verbosity                                   |

---

## 🧩 Example: Calendar Service Suite

```
app/api/v1/features/calendar/services/
├── calendar_services.py      ← CalendarService, InvitationService
├── calendar_access.py        ← CalendarAccessPolicy, permission helpers
├── __init__.py
└── README.md
```

Each file exposes its own logic:

```python
# app/api/v1/features/calendar/services/calendar_services.py
SERVICE_NAMESPACE = "calendar"

class CalendarService:
    @staticmethod
    def get_user_events(user, start, end):
        # ... implementation ...
        pass

class InvitationService:
    @staticmethod
    def send_invitation(user, event_id, guest_id):
        # ... implementation ...
        pass

SERVICE_EXPORTS = {
    "CalendarService": CalendarService,
    "InvitationService": InvitationService,
}
```

```python
# app/api/v1/features/calendar/services/calendar_access.py
SERVICE_NAMESPACE = "calendar"

class CalendarAccessPolicy:
    @staticmethod
    def can_user_write(user, calendar):
        # ... implementation ...
        pass

def check_permission(user, resource):
    # ... implementation ...
    pass

SERVICE_EXPORTS = {
    "CalendarAccessPolicy": CalendarAccessPolicy,
    "check_permission": check_permission,
}
```

All are auto-discovered as:

```
Registry keys:
  calendar.CalendarService        (class)
  calendar.InvitationService      (class)
  calendar.CalendarAccessPolicy   (class)
  calendar.check_permission       (function)
```

---

## 🧪 Testing the Registry

```python
def test_services_registry_smoke(app):
    from app.registries.services.services_registry import (
        autoload_services,
        get_services_registry
    )

    count = autoload_services(app)
    assert count >= 1

    reg = get_services_registry(app)

    # Test retrieving a known service
    CalendarService = reg.get_class("calendar.CalendarService")
    assert CalendarService is not None
    assert inspect.isclass(CalendarService)

    # Test introspection
    all_classes = reg.all_classes()
    assert "calendar.CalendarService" in all_classes
```

---

## 🧰 Developer Notes

* **Prefer explicit exports (`SERVICE_EXPORTS`)** to ensure only intended services are registered
* **Use namespaces (`SERVICE_NAMESPACE`)** to group related services (`"calendar"`, `"auth"`, `"payroll"`)
* **Keep services stateless** — use static methods or functions when possible
* **Avoid circular imports** — service files should remain focused and standalone
* **Services live in features** — the registry indexes them, doesn't move them
* All registry lookups are **read-only** at runtime — mutation is discouraged

---

## 🔐 Security & Maintenance

* The registry imports modules dynamically; **never commit sensitive logic that executes on import**
* Keep side effects inside guarded hooks (`init_services`), not top-level code
* Ensure any new `*_services.py` passes linting and loads cleanly before deployment
* Services should perform authorization checks internally — never trust client input

---

## 🎯 Use Cases

### 1. Cross-Feature Service Access

```python
# In a blueprint, access services from another feature
from flask import current_app
from app.registries.services.services_registry import get_services_registry

reg = get_services_registry(current_app)
EmailService = reg.get_class("email.EmailService")
PayrollService = reg.get_class("payroll.PayrollService")

# Use services from different features seamlessly
EmailService.send_email(user.email, "Paycheck Ready", "...")
PayrollService.process_payroll(employee_id)
```

### 2. CLI Commands

```python
# In a Flask CLI command
from flask import current_app
from app.registries.services.services_registry import get_services_registry

@app.cli.command()
def sync_data():
    reg = get_services_registry(current_app)
    SyncService = reg.get_class("sync.SyncService")

    SyncService.sync_all_data()
    click.echo("Data synced successfully")
```

### 3. Background Tasks

```python
# In a Celery/background task
from app import create_app
from app.registries.services.services_registry import get_services_registry

app = create_app()
with app.app_context():
    reg = get_services_registry(app)
    NotificationService = reg.get_class("notifications.NotificationService")

    NotificationService.send_daily_digest()
```

---

## 🧭 Summary

| Feature            | Description                                                |
| ------------------ | ---------------------------------------------------------- |
| Auto-Discovery     | Finds all `*_services.py` and `services/` directories     |
| Namespacing        | Uses `SERVICE_NAMESPACE` for clean hierarchical keys       |
| Export Control     | Honors `SERVICE_EXPORTS` dict and `__all__` list           |
| Type Safety        | Separate storage for classes vs functions                  |
| Metadata           | Supports priority, namespace, and custom metadata          |
| Safety             | Isolated imports, logged errors, safe fallbacks            |
| Extensibility      | Pluggable via `init_services(app, registry)` hook          |
| Integration        | Seamless Flask app.extensions integration                  |

---

## 🔄 Integration with Existing Registries

The Services Registry complements the existing auto-registration ecosystem:

| Registry            | Discovers                | Purpose                            |
| ------------------- | ------------------------ | ---------------------------------- |
| `blueprint`         | Blueprint objects        | API routes and endpoints           |
| `config`            | `*_config.py`            | Configuration dictionaries/classes |
| `models`            | `*_models.py`            | Data models (MongoEngine)          |
| `utils`             | `*_utils.py`             | Utility functions and helpers      |
| `routes`            | `*_routes.py`            | UI/page routes                     |
| **`services`** ← NEW | `*_services.py`, `services/` | Business logic services        |

All registries follow the same patterns:
- Stored in `app.extensions["{name}_registry"]`
- Idempotent registration with `_seen` guards
- Structured logging: `[registry] component=X action=Y key=Z decision=kept/dropped`
- Flask integration via `attach_`, `get_`, and `autoload_` functions

---

## 📚 Related Documentation

- **Blueprint Registry:** `app/registries/blueprint/README.md`
- **Config Registry:** `app/registries/config/README.md`
- **Models Registry:** `app/registries/models/README.md`
- **Utils Registry:** `app/registries/utils/README.md`
- **Routes Registry:** `app/registries/routes/README.md`

---

## 🪪 Ownership

Part of the **Le Repertoire / MyCookBook backend platform**.
Maintained by the **Backend & Platform Engineering Team**.
Modifications must preserve full compatibility with the auto-registration system.

---

## 🚀 Getting Started

1. Place service modules in feature packages with `*_services.py` naming or in `services/` directories
2. Add `SERVICE_NAMESPACE` to your service modules for clean namespacing
3. Use `SERVICE_EXPORTS` for explicit control over what gets registered
4. Call `autoload_services(app)` in your app factory
5. Access services anywhere via `get_services_registry(current_app).get_class("namespace.ServiceName")`

The registry handles the rest automatically!
