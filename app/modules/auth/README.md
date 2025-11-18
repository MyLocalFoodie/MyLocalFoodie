---

# `modules.auth` — Business Context Validation & Permissions

## Overview

The `modules.auth` package provides:

* **`BusinessContextValidator`** — validates `{ business_id, venue_id?, work_area_id? }` against your MongoDB business hierarchy and can bootstrap helpful indexes. 
* **`BusinessValidationError`** — a typed exception for validation failures. 
* **`PermissionManager`** — a thin façade for permission checks (defined in `modules/permissionsManager_module.py`, re-exported here for convenience). 

The package re-exports these symbols from `modules.auth.__init__`, allowing simple imports:

```python
from modules.auth import BusinessContextValidator, BusinessValidationError, PermissionManager
```

Under import failure scenarios (e.g., partial deploys), `modules.auth.__init__` safely falls back to minimal placeholder classes so that **auto-discovery doesn’t break app startup**. In normal operation, the real classes are imported. 

---

## Collections & Configuration

`BusinessContextValidator` reads collection names from your central `Config`, with safe defaults:

* `Config.COLLECTION_BUSINESSES` → defaults to `"businesses"`
* `Config.COLLECTION_BUSINESS_USERS` → defaults to `"business_users"` 

**ID formats enforced (regex):**

* `business_id`: `^CNY-\d{4}$`
* `venue_id`: `^VEN-\d{4}$`
* `work_area_id`: `^WAI-\d{4}$` 

---

## Index Bootstrap (Idempotent)

Call once on startup (e.g., in your app factory) to ensure efficient lookups:

```python
from modules.auth import BusinessContextValidator

BusinessContextValidator.setup_db_indexes(app.mongo.db)
```

Indexes created include:

* `businesses.company_id` (unique)
* `businesses.venues.venue_id`
* `businesses.venues.workareas.work_area_id`
* `business_users.payroll_id` (unique), `linking_id` (unique), and helpful secondary keys. 

---

## Validation API

```python
ok, reason = validator.validate_business_context({
    "business_id": "CNY-0001",
    "venue_id": "VEN-0001",         # optional
    "work_area_id": "WAI-0001"      # optional
})
```

* Returns `(True, None)` when valid; `(False, <reason>)` when invalid.
* Reasons include missing/invalid IDs, not found, or invalid nested structure. 

### Convenience Lookups

* `get_business_by_id(company_id)`
* `get_venue_by_id(company_id, venue_id)`
* `get_work_area_by_id(company_id, venue_id, work_area_id)` 

---

## Permissions

`PermissionManager` is provided by `modules/permissionsManager_module.py` and re-exported via `modules.auth` for a single import surface. Keep your permission rules there; this package just provides the interface. 

---

## Integration with Auto-Discovery (Modules Registry)

Your **modules registry** (e.g., `app/registries/modules/modules_registry.py`) will import/load this package so your modules are available app-wide. Because `modules.auth.__init__` exports a clean surface and includes safe fallbacks, discovery remains robust even if a downstream module is temporarily unavailable. 

Minimal registry usage example:

```python
# somewhere in startup after DB is ready
from modules.auth import BusinessContextValidator, PermissionManager

validator = BusinessContextValidator(app.mongo.db)
PermissionManager(app.mongo.db)  # or inject services as your implementation requires
```

---

## Error Handling

* Validation errors can be handled via `(ok, reason)` or by raising/handling `BusinessValidationError` where appropriate.
* Database errors are caught and logged; callers receive a generic failure reason. 

---

## Logging

Both modules use the standard `logging` package. The `__init__` module logs import state; the validator logs DB/index activity and errors. Configure loggers centrally via your app config.

---
