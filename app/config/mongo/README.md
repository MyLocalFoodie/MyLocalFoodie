### `app/config/mongo/README.md`

````md
# MongoDB Configuration

This package provides the application’s MongoDB configuration and helpers.  
It is designed to be **registry-friendly** (auto-discoverable) and **import-safe** (no I/O at import time).

Primary goals:

- Single place to configure the MongoDB client and DB handles
- Clean Flask integration (`init_app`) that attaches `app.mongo`
- Environment-driven behavior with sensible defaults
- Connection pooling and timeouts tuned for production

> **Gun rule:** Do not connect on import. Only connect in `init_app(app)` or explicit `get_client()` calls.

---

## Environment variables

The following keys are read by the config (all optional unless noted). Use your `.env` / platform secrets.

| Key | Purpose | Example / Default |
|---|---|---|
| `USE_CLOUD_DB` | When `"true"`, prefer the cloud URI | `true` |
| `MONGODB_URI` | Mongo connection string (SRV or standard) **(required)** | `mongodb+srv://…/mydb?retryWrites=true&w=majority` |
| `MONGO_DBNAME` | Primary database name | `recipe_dev` |
| `MONGO_SEARCH_DBNAME` | Optional search/aux DB | `search_db` |
| `MONGODB_MAX_POOL_SIZE` | Max pool size | `50` |
| `MONGODB_MIN_POOL_SIZE` | Min pool size | `10` |
| `MONGODB_SERVER_SELECTION_TIMEOUT_MS` | Server selection timeout (ms) | `5000` |
| `MONGODB_TLS` | Force TLS (if not in URI) | `true/false` |
| `MONGODB_DIRECT_CONNECTION` | `directConnection=true/false` override | *(unset)* |

> Pooling/timeout values are conservative; tune per deployment and workload.

---

## What this package exports

The package’s `__init__.py` re-exports the public surface from `mongoDB_config.py` and adds a few registry-oriented helpers:

- **Connection API**
  - `get_client()` → returns a lazily-created `pymongo.MongoClient`
  - `get_database(name: str | None = None)` → returns a `Database`
  - `get_collection(name: str, db: Database | None = None)` → returns a `Collection`
  - `close_client()` → close the shared client
  - `init_app(app)` → attach a light manager to `app.mongo` (e.g., `app.mongo.db`)

- **(Optional) Manager**
  - `MongoDBManager` (if defined in `mongoDB_config.py`), typically exposing `.client`, `.db`, and helper methods

- **Registry metadata**
  - `CONFIG_NAMESPACE = "db.mongo"`
  - `CONFIG_VERSION = "1.0.0"`
  - `CONFIG_PRIORITY = 50`
  - `CONFIGS` → declarative description of keys (names, types, defaults)
  - `validate_config(config)` → sanity checks env/config
  - `register_config(app, registry)` → hook for the central config registry

If your `mongoDB_config.py` already defines any of these, the package will **prefer** your definitions.

---

## Flask integration

Typical application factory:

```python
from flask import Flask
from app.config.mongo import init_app as init_mongo

def create_app():
    app = Flask(__name__)
    # … load config, env, etc.
    init_mongo(app)  # attaches app.mongo with .client and .db
    return app
````

Using the helpers:

```python
from app.config.mongo import get_database, get_collection

db = get_database()               # primary DB (MONGO_DBNAME)
products = get_collection("product_list", db=db)
doc = products.find_one({})
```

---

## Operational tips

* Prefer **SRV URIs** for Atlas: `mongodb+srv://…`
* Keep **timeouts** short; failures should surface fast (`MONGODB_SERVER_SELECTION_TIMEOUT_MS=5000`)
* Use **connection pooling** for concurrency (Gunicorn workers * N threads)
* Set **read preference** and **retryWrites** in your URI if needed
* Create **indexes** at deployment time (e.g., via migration/boot task), not on request paths
* Don’t store secrets in the repo—use your platform’s secrets manager

---

## Troubleshooting

* **`ServerSelectionTimeoutError`** → Incorrect URI, firewall/VPC, DNS/SRV issue, or wrong TLS settings
* **Excessive connections** → Reduce workers/threads or pool sizes; ensure clients are shared (singleton)
* **Hangs on shutdown** → Make sure to call `close_client()` in teardown hooks if you create custom clients

````
