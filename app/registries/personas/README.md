---

### `app/registries/personas/README.md`

````markdown
# Personas Registry

Centralised auto-discovery and registration of **chatbot personas**.

This registry mirrors the pattern used by your other global registries:

- `app/registries/blueprint/blueprint_registry.py`
- `app/registries/config_registry.py`
- `app/registries/models_registry.py`
- `app/registries/modules/modules_registry.py`
- `app/registries/routes/routes_registry.py`
- `app/utils/utils_registry.py`

and adds:

- `app/registries/personas/personas_registry.py`
- `app/registries/personas/__init__.py`

so persona definitions become first-class citizens in the backend.

---

## Discovery Rules

### Roots

By default (relative to `app.root_path`):

- `api/v1/chatbot/refrences/personas`
- `api/v1/chatbot/references/personas`

Both spellings are supported to stay backwards-compatible.

You can override or extend this via `app.config`:

```python
app.config["PERSONAS_ROOT"] = "api/v1/chatbot/references/personas"
app.config["PERSONAS_EXTRA_ROOTS"] = [
    "api/v1/chatbot/references/facts/hr-pro/personas",
]
````

### File Types

The registry scans for persona definitions using glob patterns:

* `.yaml`
* `.yml`
* `.md` (with YAML front-matter)

Defaults:

```python
app.config["PERSONAS_PATTERNS"] = ["*.yaml", "*.yml", "*.md"]
```

### Expected Schema (minimum)

Each persona file should provide at least:

* `id`: canonical persona identifier (e.g. `maestro`, `hr-pro`)
* `name` or `display_name`: human-readable name
* `description`: short summary of the persona
* any additional keys required by the chatbot layer (tone, role, knowledgebase, etc.)

If `id` is omitted, the registry falls back to:

1. `slug`
2. `name`
3. filename stem

---

## Example Persona Definitions

### YAML

```yaml
# api/v1/chatbot/references/personas/maestro.yaml
id: maestro
display_name: "Maestro"
description: "Primary culinary and operations assistant for Le Repertoire."
role: "Culinary & Ops Assistant"
knowledgebase:
  index: maestro-index
  top_k: 8
tone:
  style: "direct, professional, friendly"
```

### Markdown with Front-Matter

```markdown
---
id: hr-pro
display_name: "HR-Pro"
description: "Professional, ethical HR partner for hiring and employee relations."
role: "HR Assistant"
knowledgebase:
  index: hr-pro-index
  top_k: 10
---

# HR-Pro Persona

Extended documentation and guidance for this persona can go here.
The registry will only consume the YAML front-matter block.
```

---

## Integration with Flask

### App Factory

```python
from app.registries.personas import (
    attach_personas_registry,
    autoload_personas,
)

def create_app(config_object="config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_object)

    # Attach registry and discover personas
    attach_personas_registry(app)
    autoload_personas(app)

    return app
```

### Accessing the Registry

```python
from flask import current_app
from app.registries.personas import get_personas_registry

def list_personas():
    reg = get_personas_registry(current_app)
    return [p.to_public_dict() for p in reg.list()]

def get_persona_config(persona_id: str):
    reg = get_personas_registry(current_app)
    meta = reg.get(persona_id)
    return meta.config if meta else None
```

---

## Config Knobs

All optional, via `app.config`:

* `PERSONAS_ROOT`: `str | Path`

  * Primary root directory (relative to `app.root_path` or absolute).
* `PERSONAS_EXTRA_ROOTS`: `list[str | Path]`

  * Additional roots to scan for persona definitions.
* `PERSONAS_PATTERNS`: `list[str]`

  * Glob patterns to match persona files (default: `["*.yaml", "*.yml", "*.md"]`).
* `PERSONAS_ALLOW_OVERWRITE`: `bool`

  * If `True`, later files with the same `id` overwrite earlier ones.
* `PERSONAS_LOG_LEVEL`: `str`

  * Log level for the registry (`"DEBUG"`, `"INFO"`, `"WARNING"`, `"ERROR"`).

---

## Notes

* The registry is **read-only** at runtime from the app’s perspective:
  it doesn’t mutate persona configs, just stores what it discovers.
* Any higher-level logic (prompt construction, KB routing, etc.) should
  consume the `PersonaMeta.config` mapping and remain decoupled from how
  personas are discovered and registered.
* The logging format (`[registry] component=personas ...`) is aligned with
  your existing registries for consistent diagnostics.

```
```
