# -*- coding: utf-8 -*-
"""
Product Search feature package.

This package exposes a registry-compatible `get_blueprint()` so the
auto-discovery / auto-registration system can import the blueprint
without side effects at import time.
"""

from .bp import (
    get_blueprint,
    __bpname__,
    __bpprefix__,
    __bptag__,
    __bpdescription__,
    __version__,
)

__all__ = [
    "get_blueprint",
    "__bpname__",
    "__bpprefix__",
    "__bptag__",
    "__bpdescription__",
    "__version__",
]
