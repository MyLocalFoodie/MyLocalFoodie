# app/api/v1/feature/maestro/__init__.py
# -*- coding: utf-8 -*-
"""
Maestro feature package.
Exports canonical `bp` for auto-discovery.
"""
from .bp import bp  # re-export for registry discovery

__all__ = ["bp"]
