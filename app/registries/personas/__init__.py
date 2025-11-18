# app/registries/personas/__init__.py
# -*- coding: utf-8 -*-
"""
Personas Registry package.

Exports:
- PersonaMeta: dataclass representing a single persona definition.
- PersonasRegistry: in-memory registry for persona configs.
- attach_personas_registry: attach registry instance to Flask app.
- get_personas_registry: retrieve attached registry (creating if needed).
- autoload_personas: discover persona files and register them.
"""

from .personas_registry import (
    PersonaMeta,
    PersonasRegistry,
    attach_personas_registry,
    get_personas_registry,
    autoload_personas,
)

__all__ = [
    "PersonaMeta",
    "PersonasRegistry",
    "attach_personas_registry",
    "get_personas_registry",
    "autoload_personas",
]
