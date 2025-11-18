# `/app/utils/recipe/` — Production Utilities

Utilities for **recipe ID generation** and **recipe-related lookups** (ingredients, recipes, tags, allergens, etc.).
These modules are **auto-discovered** and **globally registered** by your `utils_registry` using the namespace **`"recipe"`**.

---

## Contents

* `idGenerator_utils.py` — deterministic, collision-resistant recipe ID helpers.
* `recipe_utils.py` — MongoDB-backed lookups for ingredients, recipes, tags, cuisines, methods, dietary flags, meal types, and allergens.

Both files expose:

* `REGISTRY_NAMESPACE = "recipe"`
* `__all__` with stable exports
* `__registry_exports__` dict for explicit, version-stable registrations

This makes them plug-and-play with your auto-registry.

---

## Auto-Registry Integration

Your `app/registries/utils/utils_registry.py` should:

* scan `app/utils/**` for files ending with `_utils.py`
* import modules safely
* read `REGISTRY_NAMESPACE` and `__registry_exports__`
* register functions into a global registry map

After boot, you can access:

```python
from app.registries.utils.utils_registry import utils

# Namespace "recipe"
gen_id = utils["recipe"]["generate_recipe_id"]
lookup = utils["recipe"]["lookup_ingredient"]
```

---

## Public API

### `idGenerator_utils.py`

```python
generate_recipe_id(title: str, prefix: str = "RCP") -> str
# e.g. "RCP-chicken-soup-1234567890123"

generate_uuid_recipe_id(prefix: str = "RCP") -> str
# e.g. "RCP-550e8400-e29b-41d4-a716-446655440000"

generate_sequential_recipe_id(db, collection_name: str, prefix: str = "RCP") -> str
# e.g. "RCP-2025-00042"
```

**Behavior notes**

* `generate_recipe_id` — lowercase slug from first 3 tokens of title + a monotonic timestamp tail (ns-derived, millisecond length) for low collision probability.
* `generate_uuid_recipe_id` — UUID v4, ideal for cross-system uniqueness.
* `generate_sequential_recipe_id` — prefers **atomic counters** stored in a `counters` collection:

  * key pattern: `"{collection}:{prefix}:{year}"`
  * increments `seq` atomically with `find_one_and_update(..., $inc)`.
  * falls back to scanning `{collection_name}` by regex if the counters collection/driver isn’t available.
  * format: `PREFIX-YEAR-#####` (5-digit zero-padded).

### `recipe_utils.py`

All lookups return **`None`** / empty list on no match, and log errors rather than raising (non-breaking).

```python
lookup_ingredient(db, ingredient_name: str) -> Optional[dict]
# Returns: {"SUPPLIER","INGREDIENT","PU","PUC","RU","RUC"}

lookup_recipeIngredient(db, recipeIngredient_name: str) -> Optional[list]
# Returns matching docs from db.global_recipes (search in "ingredients")

lookup_globalRecipe(db, globalRecipe_name: Optional[str], filters: Optional[dict] = None) -> list
# Filters may include: ingredient, cuisine, method, dietary

lookup_tag(db, tag_name: str) -> Optional[str]
lookup_cuisine(db, cuisine_name: str) -> Optional[str]
lookup_method(db, method_name: str) -> Optional[str]
lookup_dietary(db, dietary_name: str) -> Optional[str]
lookup_mealtype(db, mealtype_name: str) -> Optional[str]

lookup_allergen(db, ingredient_name: str) -> Optional[list]
# Returns allergen docs from db.allergens
```

**Security**

* All user-supplied strings used in regex are **escaped** with `re.escape` to prevent regex / NoSQL injection.
* Case-insensitive matches mimic prior behavior.

---

## Expected MongoDB Collections

`recipe_utils.py` assumes these collections exist (field names shown where relevant):

* `product_list` — `SUPPLIER`, `INGREDIENT`, `PU`, `PUC`, `RU`, `RUC`
* `global_recipes` — `title`, `ingredients`, `cuisine`, `method`, `dietaryRequirement`, …
* `tags` — `name`
* `cuisine` — `name`
* `method` — `name`
* `dietary` — `name`
* `mealtype` — `name`
* `allergens` — `ingredient`, `severity`, `symptoms`, …

`idGenerator_utils.py` (sequential mode):

* `counters` — `{ _id, seq, created_at }` maintained by the helper

> Tip: Pair this with your DB bootstrap to ensure collections/indexes exist.

---

## Usage Examples

### Through the registry

```python
from app.registries.utils.utils_registry import utils

rid = utils["recipe"]["generate_recipe_id"]("Roast Chicken (Family Size)")
uuid_rid = utils["recipe"]["generate_uuid_recipe_id"]()

# If you have a PyMongo Database handle "db":
seq_rid = utils["recipe"]["generate_sequential_recipe_id"](db, "global_recipes")

ing = utils["recipe"]["lookup_ingredient"](db, "flour")
glb = utils["recipe"]["lookup_globalRecipe"](db, "pesto", {"ingredient": "basil"})
allr = utils["recipe"]["lookup_allergen"](db, "peanut")
```

### Direct import (bypassing the registry)

```python
from app.utils.recipe.idGenerator_utils import generate_uuid_recipe_id
from app.utils.recipe.recipe_utils import lookup_tag

rid = generate_uuid_recipe_id()
tag = lookup_tag(db, "vegan")
```

---

## Configuration & Environment

No required environment variables for these utilities.
Logging integrates with your app’s root logging configuration:

```python
import logging
logging.basicConfig(level=logging.INFO)
# Set DEBUG for verbose traces in development
```

---

## Testing Checklist

* Supply a test database (PyMongo `Database`) fixture.
* Seed minimal documents to collections listed above.
* Validate:

  * ID formats and uniqueness under concurrency (sequential and uuid paths).
  * Lookups return expected shapes and handle “not found” gracefully.
  * Regex escaping works (inputs like `$where:1` don’t break queries).
* If using the counters path, verify `find_one_and_update` with `ReturnDocument.AFTER`.

---

## Backwards Compatibility

* Function names, parameters, and return shapes **preserved**.
* Replaced `print()` with `logging` (no behavior change for callers).
* Regex is escaped (safer) but keeps prior case-insensitive partial/exact semantics.

---

## Versioning

* Initial hardened release: **v1.0.0** (production-ready).
* Track changes in your project-wide CHANGELOG; exports are stabilized via `__registry_exports__`.

---

## Troubleshooting

* **Sequential ID not incrementing**: ensure app user has write access to `counters`, and that the DB handle is the **database** (not client).
* **No results on lookups**: confirm collection names/fields match the expected schema; check for typos in filter keys (`method` vs `cookery_method`).
* **Performance**: consider adding indexes on fields commonly searched (e.g., `global_recipes.title`, `global_recipes.ingredients`, `product_list.INGREDIENT`).

---

## Security Notes

* Inputs are sanitized for regex to reduce injection risks.
* These modules do **not** execute raw JavaScript or `$where` queries.
* Use with least-privilege DB credentials in production.

---

**Maintainers:** Le Repertoire / TechCorp25
**Namespace:** `recipe`
**Exports:** via `__all__` and `__registry_exports__`
