"""
Staff Directory feature package.

Provides employee directory and profile management with role-based access control.

Exports a stable surface for the blueprint registry:
- get_blueprint(): returns the Flask Blueprint instance
- metadata variables: __bpname__, __bpprefix__, __bptag__, __bpdescription__
"""

from .bp import (
    get_blueprint,
    staff_directory_bp,
    blueprint,
    __bpname__,
    __bpprefix__,
    __bptag__,
    __bpdescription__,
)

__all__ = [
    "get_blueprint",
    "staff_directory_bp",
    "blueprint",
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
]
