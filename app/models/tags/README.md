# Tags Model

- MongoEngine `Tag` in `tags` collection with unique index on `(name, type)`.
- Text index on `name` + `type` for search.
- Registers into the global ModelRegistry via `register_models(app)`. :contentReference[oaicite:5]{index=5}

## Usage
```python
from app.models.tags import register_models, Tag, TagType

def init_app(app):
  register_models(app)  # adds 'Tag' to ModelRegistry
