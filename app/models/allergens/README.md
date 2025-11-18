---

### `app/models/resources/README.md`

````
# Resources Models Package

This package contains **MongoEngine** models for “resources” domain data.  
It is **registry-compatible** and designed for **auto-discover / auto-register** startup.

## What’s inside

- `allergens_models.py` – Production-grade `Allergen` document and embedded structures with:
  - Case-insensitive uniqueness via `ingredient_key` (partial unique index)
  - Optional `$text` index on `ingredient` + `symptoms`
  - Clean normalization in `clean()` and a guard in `pre_save` signal
  - Safe DAO helpers: `create_allergen()`, `get_allergen_by_ingredient()`
  - Registry metadata/exports: `__models__`, `get_models()`, `register_models()`

- `__init__.py` – Lightweight package aggregator that:
  - **Does not** perform DB I/O at import time
  - Collects models from submodules using `__models__` or `get_models()`
  - Exposes package-level `get_models()` and `register_models(app)`

## Auto-discovery / Auto-registration

Your **models registry** should:
1. **Discover** modules named `*_models.py`.
2. Import module and read `__models__` or call `get_models()` to obtain Document classes.
3. Optionally call `register_models(app)` to ensure indexes.

This package also offers package-level `get_models()` and `register_models(app)` that aggregate submodules; either approach works.

## Conventions

- **File naming:** Use `*_models.py` for discoverability.
- **No import-time I/O:** Do not open DB connections or perform heavy work at import.
- **Indexes:** Use `background: true` and keep `ensure_indexes()` calls inside `register_models()` only.
- **Normalization:** Perform string trimming / key derivation in `clean()` and guard in signals.

## Adding a new resources model

1. Create `yourthing_models.py` in this folder.
2. Define your `mongoengine.Document` classes.
3. Export them via:
   - `__models__ = [YourDoc]` **or** `def get_models(): return [YourDoc]`
4. (Optional) Add a `register_models(app)` hook to call `YourDoc.ensure_indexes()`.
5. Add the submodule name to `_SUBMODULES` in `__init__.py` **or** rely on your global models registry to import all `*_models.py` automatically (recommended).

## Example: minimal model skeleton

```python
# app/models/resources/yourthing_models.py
from mongoengine import Document, StringField

__version__ = "1.0.0"

class YourThing(Document):
    meta = {"collection": "your_things", "indexes": [{"fields": ["name"], "background": True}]}
    name = StringField(required=True)

__models__ = [YourThing]

def register_models(app=None):
    YourThing.ensure_indexes()
````

## Testing locally

```python
from app.models.resources import get_models, register_models
models = get_models()
print([m.__name__ for m in models])  # ['Allergen', ...]
register_models()  # ensures indexes (fast & idempotent)
```

## Notes

* Works with existing **models registry** alongside other packages (e.g., `business_entities`, `users`, etc.).
* All logging is conservative (warnings on failures, info on success).
