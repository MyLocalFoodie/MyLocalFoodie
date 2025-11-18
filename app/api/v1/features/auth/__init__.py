# app/api/v1/feature/auth/__init__.py
# -*- coding: utf-8 -*-
"""
Auth feature package initializer (registry-compatible)

Exports:
- get_blueprint() -> Blueprint            # required by blueprint registry
- bp (Blueprint)                          # optional convenience export
- __bpname__, __bpprefix__, __bptag__, __bpdescription__
- __version__                             

Notes:
- No I/O at import time.
- All symbols are imported from the local bp.py to keep a single source of truth.
"""

from .bp import (  # type: ignore F401
    auth_bp as bp,
    get_blueprint,
    __bpname__,
    __bpprefix__,
    __bptag__,
    __bpdescription__,
)

# Feature version (keep here so the registry can read it without importing Flask)
__version__ = "1.0.0"

__all__ = [
    "bp",
    "get_blueprint",
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
    "__version__",
]
