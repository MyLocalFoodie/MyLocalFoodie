# Product Search API (v1)

**Location:** `app/api/v1/features/product_search/`
**Entry point:** `bp.py` (auto-discovered and registered by `app/registries/blueprint/blueprint_registry.py`)

This feature exposes read-only endpoints for searching products, suppliers, categories, and fetching product details from the `product_list` collection.

---

## At a glance

* **Blueprint name:** `feature_product_search`
* **URL prefix (default):** `/api/v1/products`
* **Exports (for registry):** `bp`, `__bpname__`, `__version__`, `__url_prefix__`
* **Storage:** MongoDB (`current_app.mongo.db` via `MongoDBManager`, with safe fallback)

---

## Endpoints

### 1) Search products

`GET /api/v1/products/search`

Query params:

* `query` *(string, optional)* — fuzzy match against `INGREDIENT`, `SUPPLIER`, `name`
* `supplier` *(string, optional)* — case-insensitive exact supplier filter
* `page` *(int, optional, default 1)*
* `per_page` *(int, optional, default 10, max 100)*

Response:

```json
{
  "items": [
    {
      "_id": "665f1b…",
      "name": "Olive Oil",
      "category": ["oils"],
      "INGREDIENT": "Olive Oil",
      "SUPPLIER": "Acme Foods",
      "PU": "1L",
      "SU": "Bottle",
      "SUC": 1,
      "RU": "100ml",
      "RUC": 10,
      "currency": "AUD",
      "availability": "in_stock"
    }
  ],
  "page": 1,
  "per_page": 10,
  "pages": 3,
  "total": 28
}
```

Notes:

* User input is safely escaped in regex filters.
* Sorting defaults to `INGREDIENT` (then `name`).

---

### 2) Search suppliers

`GET /api/v1/products/suppliers/search`

Query params:

* `query` *(string, required)* — fuzzy match on supplier names

Response:

```json
["Acme Foods", "Best Produce", "Fine Imports"]
```

---

### 3) All suppliers

`GET /api/v1/products/suppliers`

Response:

```json
["Acme Foods", "Best Produce", "Fine Imports", "..."]
```

---

### 4) Product details

`GET /api/v1/products/details/<product_id>`

* Validates `product_id` as a MongoDB `ObjectId`.
* Returns **404** if not found.

Response:

```json
{
  "_id": "665f1b…",
  "name": "Olive Oil",
  "category": ["oils"],
  "INGREDIENT": "Olive Oil",
  "SUPPLIER": "Acme Foods",
  "PU": "1L",
  "SU": "Bottle",
  "SUC": 1,
  "RU": "100ml",
  "RUC": 10,
  "currency": "AUD",
  "availability": "in_stock",
  "...": "all other schema fields if present"
}
```

---

### 5) Bulk product lookup

`POST /api/v1/products/bulk`

Body:

```json
{ "product_ids": ["665f1b…", "665f1c…"] }
```

Response:

```json
[
  { "_id": "665f1b…", "name": "…" },
  { "_id": "665f1c…", "name": "…" }
]
```

---

### 6) Categories

`GET /api/v1/products/categories`

* Unwinds `category` (array) and returns distinct values (sorted).

Response:

```json
["baking", "dairy", "oils", "produce"]
```

---

## Configuration

This feature resolves the collection name with the following precedence:

1. `current_app.config["COLLECTION_PRODUCT_LIST"]`
2. `current_app.config["PRODUCT_LIST_COLLECTION"]`
3. Fallback: `"product_list"`

**Recommended app config:**

```python
COLLECTION_PRODUCT_LIST = "product_list"
```

MongoDB connection comes from the **MongoDBManager** attached to the Flask app (`current_app.mongo.db`).
If absent, it lazily falls back to `app.config.mongo.mongoDB_config.get_database()`.

---

## Indexing recommendations

For best performance:

```js
// Name/ingredient/supplier lookups
db.product_list.createIndex({ INGREDIENT: 1 })
db.product_list.createIndex({ SUPPLIER: 1 })
db.product_list.createIndex({ name: 1 })

// If you plan to use text search more heavily:
db.product_list.createIndex(
  { name: "text", INGREDIENT: "text", SUPPLIER: "text" },
  { name: "product_text_search", default_language: "english" }
)

// Category lookups
db.product_list.createIndex({ category: 1 })
```

---

## Error handling

* Structured JSON errors:

  * `400` — invalid `product_id`
  * `404` — product not found
  * `500` — internal server error (logs contain details)
* Feature-level error handlers are included; global app handlers still apply.

---

## Security & robustness

* All user inputs used in regex are escaped (`re.escape`) to prevent regex injection/ReDoS.
* Pagination is capped (`per_page <= 100`) to protect the database.
* No side-effects at import time (blueprint is safe for auto-discovery).

---

## Example requests

```bash
# search products (paged)
curl -s 'http://localhost:5000/api/v1/products/search?query=olive&page=1&per_page=10'

# search suppliers
curl -s 'http://localhost:5000/api/v1/products/suppliers/search?query=acme'

# list all suppliers
curl -s 'http://localhost:5000/api/v1/products/suppliers'

# product details
curl -s 'http://localhost:5000/api/v1/products/details/665f1b000000000000000000'

# bulk lookup
curl -s -X POST 'http://localhost:5000/api/v1/products/bulk' \
  -H 'Content-Type: application/json' \
  -d '{"product_ids":["665f1b000000000000000000","665f1c000000000000000000"]}'

# categories
curl -s 'http://localhost:5000/api/v1/products/categories'
```

---

## Versioning

* `__version__ = "1.0.0"`
* Breaking changes to routes or response shapes should bump the minor/major version and be introduced under a new API prefix (e.g., `/api/v2/products`).

---

## Troubleshooting

* **No results but data exists**
  Check collection name via `COLLECTION_PRODUCT_LIST` and verify indexes.

* **DB errors at runtime**
  Ensure `MongoDBManager` is initialized (preferred) or that environment variables support `get_database()` fallback.

* **Auto-registration didn’t pick it up**
  Confirm:

  * Module path: `app/api/v1/features/product_search/bp.py`
  * Exports: `bp`, `__bpname__`, `__version__` (and optional `__url_prefix__`)
  * Your `blueprint_registry` base package includes `app.api.v1.features`.

---

## Maintainers

* **Owner:** MyCookBook API team
* **Code style:** Follows project-wide lint/format settings
* **Tests:** Add integration tests for search filters and pagination under `tests/api/v1/product_search/`
