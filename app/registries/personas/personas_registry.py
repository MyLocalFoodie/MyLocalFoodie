# app/registries/personas/personas_registry.py
# -*- coding: utf-8 -*-
"""
Personas Registry for MyCookBook / Le Repertoire
================================================

Auto-discovers and registers **chatbot persona** definition files from a
configured root directory. This mirrors the global registry pattern used by:

- app/registries/blueprint/blueprint_registry.py
- app/registries/config_registry.py
- app/registries/models_registry.py
- app/registries/modules/modules_registry.py
- app/registries/routes/routes_registry.py
- app/utils/utils_registry.py

Key capabilities
----------------
- Scan one or more root directories for persona files.
- Support `.yaml`, `.yml`, and `.md` (with YAML front-matter) formats.
- Store parsed persona configs in an in-memory registry.
- Provide simple Flask integration helpers (`attach_personas_registry`,
  `get_personas_registry`, `autoload_personas`).

Typical usage
-------------
In your Flask app factory:

    from app.registries.personas.personas_registry import (
        attach_personas_registry,
        autoload_personas,
    )

    def create_app(config_object="config.Config"):
        app = Flask(__name__)
        app.config.from_object(config_object)

        # Attach registry and auto-discover personas
        attach_personas_registry(app)
        autoload_personas(app)

        return app

Elsewhere (e.g. in chatbot blueprints):

    from flask import current_app
    from app.registries.personas.personas_registry import get_personas_registry

    reg = get_personas_registry(current_app)
    maestro = reg.get("maestro")
    all_personas = reg.list()
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import yaml
from flask import Flask

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Config knobs
# ---------------------------------------------------------------------------

# Root directory (relative to app.root_path or absolute filesystem path)
CFG_PERSONAS_ROOT: str = "PERSONAS_ROOT"

# Optional extra roots; list[str] of additional directories to scan
CFG_PERSONAS_EXTRA_ROOTS: str = "PERSONAS_EXTRA_ROOTS"

# Glob patterns to match persona files under each root
CFG_PERSONAS_PATTERNS: str = "PERSONAS_PATTERNS"

# Log level override (DEBUG/INFO/WARNING/ERROR)
CFG_PERSONAS_LOG_LEVEL: str = "PERSONAS_LOG_LEVEL"


# Default roots (relative to app.root_path) – supports both "refrences" and "references"
DEFAULT_PERSONAS_ROOTS: Tuple[str, ...] = (
    "api/v1/chatbot/refrences/personas",
    "api/v1/chatbot/references/personas",
)

# Default file patterns for persona definitions
DEFAULT_PERSONAS_PATTERNS: Tuple[str, ...] = ("*.yaml", "*.yml", "*.md")


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class PersonaMeta:
    """
    Canonical in-memory representation of a persona definition.

    The `config` payload is the raw parsed mapping (from YAML or front-matter).
    """
    id: str
    name: str
    description: str = ""
    path: Path = field(default_factory=Path)
    config: Dict[str, Any] = field(default_factory=dict)

    def to_public_dict(self) -> Dict[str, Any]:
        """
        Minimal, JSON-serialisable representation used by APIs.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "path": str(self.path),
        }


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


class PersonasRegistry:
    """
    Stores persona metadata and configuration.

    The registry is intentionally lightweight and side-effect free; loading
    persona configs does *not* automatically construct model instances or
    vector indexes – that is the responsibility of the chatbot layer.
    """

    def __init__(self, allow_overwrite: bool = False) -> None:
        self._personas: Dict[str, PersonaMeta] = {}
        self._allow_overwrite = allow_overwrite
        self._seen_paths: Dict[str, Path] = {}

    # -- Core operations --------------------------------------------------

    def register(self, meta: PersonaMeta) -> bool:
        """
        Register a persona definition.

        Returns True if the persona was kept/updated, False if dropped due
        to duplicate and overwrite policy.
        """
        key = meta.id or meta.name
        if not key:
            raise ValueError("PersonaMeta must have a non-empty id or name")

        existing = self._personas.get(key)
        canonical_key = key

        if existing is not None and not self._allow_overwrite:
            logger.info(
                f"[registry] component=personas action=register key={canonical_key} "
                f"decision=dropped reason=duplicate allow_overwrite=False existing_path={existing.path}"
            )
            return False

        self._personas[key] = meta
        self._seen_paths[canonical_key] = meta.path
        logger.info(
            f"[registry] component=personas action=register key={canonical_key} "
            f"decision=kept reason={'overwrite' if existing else 'new'} path={meta.path}"
        )
        return True

    def get(self, persona_id: str) -> Optional[PersonaMeta]:
        """
        Retrieve a persona by its ID (or name fallback).
        """
        return self._personas.get(persona_id)

    def list(self) -> List[PersonaMeta]:
        """
        Return all registered personas as a list.
        """
        return list(self._personas.values())

    def keys(self) -> List[str]:
        """
        Return all registered persona IDs/names.
        """
        return list(self._personas.keys())

    def as_dict(self) -> Dict[str, PersonaMeta]:
        """
        Low-level access to the internal mapping.
        """
        return dict(self._personas)

    def __len__(self) -> int:
        return len(self._personas)

    def __iter__(self):
        yield from self._personas.items()

    def __repr__(self) -> str:
        return f"<PersonasRegistry ({len(self._personas)} personas)>"

    # -- Loading helpers --------------------------------------------------

    def load_from_paths(
        self,
        roots: Iterable[Path],
        patterns: Iterable[str] = DEFAULT_PERSONAS_PATTERNS,
    ) -> int:
        """
        Discover and load persona files from the given roots.

        Args:
            roots: Iterable of root directories to scan.
            patterns: Glob patterns (e.g., ['*.yaml', '*.md']).

        Returns:
            Number of personas registered (after duplicate filtering).
        """
        count = 0
        for root in roots:
            if not root.exists() or not root.is_dir():
                logger.debug("[personas-registry] Skip non-existent root %s", root)
                continue

            for pattern in patterns:
                for path in root.rglob(pattern):
                    meta = self._load_persona_file(path)
                    if not meta:
                        continue
                    if self.register(meta):
                        count += 1
        return count

    # ------------------------------------------------------------------
    # Internal parsing
    # ------------------------------------------------------------------

    def _load_persona_file(self, path: Path) -> Optional[PersonaMeta]:
        suffix = path.suffix.lower()
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            logger.warning("[personas-registry] Failed to read %s: %s", path, exc)
            return None

        data: Dict[str, Any] = {}
        try:
            if suffix in (".yaml", ".yml"):
                data = yaml.safe_load(text) or {}
            elif suffix == ".md":
                data = self._parse_markdown_frontmatter(text)
                if not data:
                    logger.debug(
                        "[personas-registry] No YAML front-matter in %s; skipping", path
                    )
                    return None
            else:
                # Unsupported format (should not happen due to patterns)
                return None
        except Exception as exc:
            logger.exception("[personas-registry] Failed to parse %s: %s", path, exc)
            return None

        if not isinstance(data, dict):
            logger.warning(
                "[personas-registry] Persona file %s did not parse to a mapping; got %r",
                path,
                type(data),
            )
            return None

        # Determine persona id/name
        persona_id = (
            data.get("id")
            or data.get("slug")
            or data.get("name")
            or path.stem
        )

        name = data.get("display_name") or data.get("name") or str(persona_id)
        description = data.get("description", "")

        meta = PersonaMeta(
            id=str(persona_id),
            name=str(name),
            description=str(description),
            path=path,
            config=data,
        )

        logger.debug(
            "[personas-registry] Loaded persona id=%s name=%s from %s",
            meta.id,
            meta.name,
            path,
        )
        return meta

    @staticmethod
    def _parse_markdown_frontmatter(text: str) -> Dict[str, Any]:
        """
        Parse YAML front-matter from a Markdown document.

        Expected format at the top of the file:

            ---
            key: value
            ...
            ---

        Returns a dict of parsed keys, or {} if none found.
        """
        stripped = text.lstrip()
        if not stripped.startswith("---"):
            return {}

        # Split into: "", frontmatter, rest
        parts = stripped.split("---", 2)
        if len(parts) < 3:
            return {}

        frontmatter = parts[1]
        try:
            data = yaml.safe_load(frontmatter) or {}
            return data if isinstance(data, dict) else {}
        except Exception:
            logger.exception("[personas-registry] Failed to parse front-matter")
            return {}


# ---------------------------------------------------------------------------
# Flask integration helpers
# ---------------------------------------------------------------------------


def _resolve_roots(app: Flask) -> List[Path]:
    """
    Resolve search roots for persona files, based on app.config and defaults.
    """
    root_paths: List[Path] = []

    cfg_root = app.config.get(CFG_PERSONAS_ROOT)
    if cfg_root:
        root = Path(cfg_root)
        if not root.is_absolute():
            root = Path(app.root_path) / root
        root_paths.append(root)

    extra_roots = app.config.get(CFG_PERSONAS_EXTRA_ROOTS, [])
    for extra in extra_roots:
        extra_path = Path(extra)
        if not extra_path.is_absolute():
            extra_path = Path(app.root_path) / extra_path
        root_paths.append(extra_path)

    # If nothing explicitly configured, fall back to defaults
    if not root_paths:
        base = Path(app.root_path)
        for rel in DEFAULT_PERSONAS_ROOTS:
            root_paths.append(base / rel)

    return root_paths


def attach_personas_registry(app: Flask) -> PersonasRegistry:
    """
    Attach (or return existing) PersonasRegistry under app.extensions['personas_registry'].
    """
    reg: Optional[PersonasRegistry] = app.extensions.get("personas_registry")  # type: ignore[assignment]
    if reg is None:
        allow_overwrite = bool(app.config.get("PERSONAS_ALLOW_OVERWRITE", False))
        reg = PersonasRegistry(allow_overwrite=allow_overwrite)
        app.extensions["personas_registry"] = reg
        logger.info("[personas-registry] Attached registry to Flask app")
    return reg


def get_personas_registry(app: Flask) -> PersonasRegistry:
    """
    Retrieve the current application's PersonasRegistry, attaching one if needed.
    """
    reg: Optional[PersonasRegistry] = app.extensions.get("personas_registry")  # type: ignore[assignment]
    if not isinstance(reg, PersonasRegistry):
        reg = attach_personas_registry(app)
    return reg


def autoload_personas(app: Flask) -> int:
    """
    Discover persona files and register them in the PersonasRegistry.

    Config knobs (optional, via app.config):
      - PERSONAS_ROOT: str or Path, primary root directory
      - PERSONAS_EXTRA_ROOTS: list[str], additional roots
      - PERSONAS_PATTERNS: list[str], glob patterns (default: ['*.yaml', '*.yml', '*.md'])
      - PERSONAS_LOG_LEVEL: str, log level (DEBUG/INFO/WARNING/ERROR)

    Returns:
        Number of persona definitions successfully registered.
    """
    reg = attach_personas_registry(app)

    level_name = str(app.config.get(CFG_PERSONAS_LOG_LEVEL, "INFO")).upper()
    level = getattr(logging, level_name, logging.INFO)
    logger.setLevel(level)

    roots = _resolve_roots(app)
    patterns = app.config.get(CFG_PERSONAS_PATTERNS, list(DEFAULT_PERSONAS_PATTERNS))

    count = reg.load_from_paths(roots=roots, patterns=patterns)
    logger.info(
        "[personas-registry] Loaded %d persona(s) from roots=%s patterns=%s",
        count,
        ", ".join(str(r) for r in roots),
        patterns,
    )
    return count
