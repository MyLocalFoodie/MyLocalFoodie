# app/api/v1/feature/maestro/personas/__init__.py
# -*- coding: utf-8 -*-
"""
Maestro Personas feature package initializer (registry-compatible)

Exports a stable surface for the blueprint registry and callers:

- get_blueprint() -> Blueprint          # required by blueprint registry
- bp (Blueprint)                        # convenience alias of the module blueprint
- maestro_personas_bp (Blueprint)       # compatibility alias for legacy imports
- __bpname__, __bpprefix__, __bptag__, __bpdescription__  # metadata for discovery
- __version__                           # feature version (no Flask import required)

Notes:
- Keep import-time side effects to zero (no I/O).
- All public symbols are imported from .bp to keep a single source of truth.
"""

# Import the real blueprint symbol names from bp.py
from .bp import (  # type: ignore[F401]
    personas_bp as bp,          # canonical symbol in bp.py
    get_blueprint,              # callable returning the blueprint
    __bpname__,                 # "maestro_personas"
    __bptag__,                  # expected to be "personas" if defined in bp.py
    __bpdescription__,          # human-readable description
)

# ----------------------------------------------------------------------
# Compatibility alias for legacy imports expecting `maestro_personas_bp`
# ----------------------------------------------------------------------
# Some parts of the codebase (or logs) referenced `maestro_personas_bp`.
# Provide an alias so those imports keep working without touching callers.
maestro_personas_bp = bp  # alias to the same Blueprint instance

# ----------------------------------------------------------------------
# Optional: stable default prefix metadata for discovery/diagnostics
# (The registry will still supply the actual url_prefix at register time.)
# ----------------------------------------------------------------------
try:
    __bpprefix__  # type: ignore[name-defined]
except NameError:
    __bpprefix__ = "/api/v1/personas"

# Feature version (readable without importing Flask)
__version__ = "1.0.0"

__all__ = [
    "bp",
    "maestro_personas_bp",
    "get_blueprint",
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
    "__version__",
]
