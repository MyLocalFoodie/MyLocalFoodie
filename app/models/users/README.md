---

### `app/models/users/README.md`

````markdown
# Users Models & DAO

This package contains the **MongoEngine models** and a **DAO/service layer** for Business Users.  
It is designed for **drop-in compatibility** with existing code that previously used PyMongo directly.

---

## Contents

- `business_users_models.py` — MongoEngine **Documents/EmbeddedDocuments**, explicit **indexes**, and **auto-registration metadata** for the global `ModelRegistry`.
- `business_users_dao.py` — A production-grade **DAO/service layer** built on MongoEngine. It preserves your legacy method names and **returns plain dicts** for minimal diffs in controllers/views.
- `__init__.py` — Package entry that re-exports the important symbols and offers an optional `init_app(app)` hook.

---

## Quick Start

### 1) Ensure MongoEngine is connected in your app factory

```python
# app/__init__.py
from flask import Flask
from mongoengine import connect
from app.models.users import init_app as init_users_models

def create_app(config_obj=None):
    app = Flask(__name__)
    if config_obj:
        app.config.from_object(config_obj)

    connect(
        db=app.config.get("MONGO_DBNAME", "MyCookBook"),
        host=app.config.get("MONGO_URI", "mongodb://localhost:27017"),
        alias="default",
        uuidRepresentation="standard",
    )

    # Register models into the global ModelRegistry + attach teardown (no-op)
    init_users_models(app)

    return app
````

### 2) Use the DAO in your blueprints/services

```python
# app/blueprints/admin/users.py
from flask import Blueprint, jsonify, request
from app.models.users import get_business_user_model, BusinessUserError

bp = Blueprint("admin_users", __name__, url_prefix="/admin/users")

@bp.get("/<payroll_id>")
def get_user(payroll_id):
    model = get_business_user_model()
    user = model.find_by_payroll_id(payroll_id)
    if not user:
        return jsonify({"error": "not_found"}), 404
    return jsonify(user)

@bp.post("/")
def create_user():
    payload = request.get_json(force=True, silent=True) or {}
    model = get_business_user_model()
    try:
        new_id = model.create(payload)
        return jsonify({"_id": new_id}), 201
    except BusinessUserError as e:
        return jsonify({"error": e.error_code or "CREATE_FAILED", "message": e.message}), 400
```

---

## Files & Responsibilities

### `business_users_models.py` (auto-discovered; ends with `_models.py`)

* Defines the **`BusinessUser`** document and its embedded components:

  * `NextOfKin`
  * `PayRateBU`
  * `EmploymentDetails`
  * `SecurityDetails`
  * `PaymentEntry`
* Declares explicit `meta["indexes"]`:

  * Unique on `payroll_id`
  * Helpers on `company_id/status`, `venue_id/status`, `work_area_id/status`, `role_id`, name fields, `last_login`
* Implements `clean()` validation consistent with the legacy rules:

  * `work_email` local part must equal `payroll_id`
  * `linking_id` components must match the `company_id` and `work_area_id`
* Includes a **Blueprint metadata section** for auto-registration:

```python
AUTO_REGISTER = {"enabled": True, "module": __name__, "models": ["BusinessUser"]}

def register_models(app=None, registry=None) -> bool:
    ...
```

This is called by your auto-discover system (or manually via `init_app`), and registers the `BusinessUser` class in the global `ModelRegistry`.

> **Return shapes**: `BusinessUser.to_dict()` provides a JSON-friendly dict compatible with legacy payloads.

### `business_users_dao.py` (not auto-discovered)

* Provides the `BusinessUserModel` service with methods that **mirror legacy PyMongo usage**:

  * `find_by_*`, `create`, `update`, `deactivate`, `reactivate`, `delete`
  * `change_password`, `update_last_login`
  * `record_payment`, `get_payment_history`
  * Leave & payroll helpers: `update_ytd_earnings`, `update_ytd_tax`, `record_leave_accrual`, `record_leave_taken`, `get_leave_summary`, `get_payroll_details`, `batch_update_accruals`
* Uses `BusinessUser._get_collection()` for **$inc/$addToSet/$pull** and **hinted** queries to preserve performance parity.
* Returns **plain dicts** to minimize change in controllers.
* Exposes:

  * `BusinessUserError` (domain exceptions)
  * `get_business_user_model()` (request-scoped cache via `flask.g`)
  * `close_connections()` (no-op for parity)

---

## Auto-Registration & ModelRegistry

If your app auto-discovers files ending with `_models.py`, it will import `business_users_models.py` and call its `register_models()` (directly or via the package’s `init_app`).

Manual registration (if needed):

```python
from flask import current_app
from app.models.users.business_users_models import register_models
register_models(app=current_app)
```

Accessing the registry elsewhere:

```python
from app.registries.models.models_registry import get_registry
reg = get_registry(current_app)
BusinessUserClass = reg.get("BusinessUser")
```

---

## Development Conventions

* **Naming**: Only the schema file ends with `_models.py` so it is auto-discovered. DAO/Service files must **not** end with `_models.py`.
* **Indexes**: Declared in `meta["indexes"]`. Avoid runtime `create_index` calls.
* **Validation**: Keep `clean()` permissive initially; tighten once end-to-end tests are stable.
* **Dict fields**: `leave_entitlements` and `accrued_employment` remain `DictField` to support `$inc` on dynamic paths without migrations.
* **Passwords**: DAO expects hashed values from `app.utils.auth.auth_utils`. The model stores the hash in `password`.

### ⚠️ Critical Import Path Convention (Updated 2025-10-29)

**ALWAYS use absolute imports** when importing from utility modules:

```python
# ✅ CORRECT - Absolute imports
from app.utils.auth.auth_utils import check_password, validate_payroll_id, hash_password
from app.utils.payroll.accrualRates_utils import get_user_leave_summary
from app.utils.payroll.taxRates_utils import calculate_period_amounts

# ❌ INCORRECT - Relative imports (will cause ModuleNotFoundError)
from utils.auth.auth_utils import check_password
from utils.payroll.accrualRates_utils import get_user_leave_summary
```

**Fixed Locations in `business_users_dao.py`:**
- Line 200: `authenticate()` method
- Line 227: `create()` method
- Line 310: `update()` method
- Line 328: `update_by_payroll_id()` method
- Line 410: `change_password()` method

All utility imports must use the `app.` prefix to ensure proper module resolution.

---

## Testing Tips

* Use MongoEngine’s test connection or a test database/alias.
* For unit tests, instantiate the DAO directly:

```python
from app.models.users import BusinessUserModel
model = BusinessUserModel()
assert model.find_by_payroll_id("DB-000000") is None
```

* For integration tests, connect to a test DB in your Flask app factory and call `init_users_models(app)`.

---

## FAQ

**Q: Why keep a DAO if MongoEngine has `.objects`?**
A: The DAO preserves legacy method names, return shapes, and performance behaviors (hints, `$inc`, `$addToSet`). It also centralizes cross-cutting concerns (auth, payroll utils) without leaking them into views.

**Q: Can I reference other documents from `BusinessUser`?**
A: Yes—add `ReferenceField`s where appropriate. Keep the external API stable by dereferencing in serializers if your controllers expect full objects.

**Q: Where do I add new indexes?**
A: In `business_users_models.py` → `meta["indexes"]`. They are idempotent and maintained by MongoDB once created.

---

## Maintainers

* Keep `__init__.py`’s `init_app(app)` wired in the app factory to ensure the registry is populated and lifecycle hooks stay intact.
* Any schema changes must update:

  * Model fields
  * `clean()` validations
  * DAO read/write logic (especially `$inc` or `$set` paths)
  * Example payloads in API docs if applicable

```
```
