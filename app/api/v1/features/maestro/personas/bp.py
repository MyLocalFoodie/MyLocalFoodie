# app/api/v1/feature/maestro/personas/bp.py
# -*- coding: utf-8 -*-
"""
Maestro Personas — Feature Blueprint (auto-registry compatible)

Auto-discovery compatibility (per BlueprintRegistry._load_blueprint_from_feature):
- Exposes a module attribute named '{module_name}_bp'  -> here: 'personas_bp'
- Also exports common aliases: 'bp', 'blueprint'
- Provides 'get_blueprint()' for registry/DI convenience

IMPORTANT:
- No url_prefix is set here; the registry provides it at registration
- No import-time I/O (filesystem reads happen inside request handlers)

Enhancements:
- Persona discovery now supports nested directories under:
    app/api/v1/chatbot/references/personas/<persona-id>/**
  as well as flat files:
    app/api/v1/chatbot/references/personas/<persona-id>.{md,yml,yaml}
- Labels are derived from (in order): explicit YAML "title", first Markdown H1,
  else a title-cased version of the persona-id.
- Adds a private helper to resolve a persona ID to a prompt file (md/yml/yaml).
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Dict, Optional, Tuple

from flask import Blueprint, current_app, jsonify, session, request

# -------------------------------------------------------------------
# Metadata (harmless for registries that read it; optional)
# -------------------------------------------------------------------
__bpname__ = "maestro_personas"
__bptag__ = "personas"
__bpdescription__ = "Persona selection and discovery endpoints for Maestro assistant."
__version__ = "1.0.1"

# -------------------------------------------------------------------
# Blueprint
#   NOTE: DO NOT set url_prefix here; registry supplies it.
# -------------------------------------------------------------------
personas_bp = Blueprint(__bpname__, __name__)
# Auto-discovery aliases (your registry looks for any of these):
bp = personas_bp
blueprint = personas_bp


def get_blueprint() -> Blueprint:
    """Return the blueprint instance (for registry-style imports)."""
    return personas_bp


# -------------------------------------------------------------------
# Helpers (no import-time I/O)
# -------------------------------------------------------------------
def _personas_dir() -> Path:
    """
    Resolve the personas directory with fallback for misspelled directory name.
    Checks both 'references' (correct) and 'refrences' (legacy misspelling).
    """
    base = Path(current_app.root_path) / "api" / "v1" / "chatbot"

    # Prefer correct spelling
    correct_path = base / "references" / "personas"
    if correct_path.exists() and correct_path.is_dir():
        return correct_path

    # Fallback to misspelled directory (legacy compatibility)
    misspelled_path = base / "refrences" / "personas"
    if misspelled_path.exists() and misspelled_path.is_dir():
        current_app.logger.warning(
            "Using misspelled directory 'refrences' - please rename to 'references'"
        )
        return misspelled_path

    # Return correct path as default (may not exist yet)
    return correct_path


def _normalize_id(name: str) -> str:
    return name.strip().lower().replace(" ", "-")


def _label_from_id(persona_id: str) -> str:
    # HR Manager -> Hr Manager -> HR Manager (keep common acronyms upper-case if present)
    label = persona_id.replace("-", " ").replace("_", " ").strip().title()
    # Quick acronym heuristics (non-breaking)
    for ac in ("HR", "IT", "QA", "R&D", "GP", "AI"):
        label = label.replace(ac.title(), ac)
    return label


def _read_first_h1(md_text: str) -> Optional[str]:
    for line in md_text.splitlines():
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
    return None


def _resolve_persona_file(persona_id: str) -> Optional[Path]:
    """
    Return the best matching persona prompt file for given persona_id.

    Search order:
      1) <root>/<persona-id>/**  (prefer file named *persona*.{md,yml,yaml}, else first md/yaml)
      2) <root>/<persona-id>.{md,yml,yaml}
    """
    base = _personas_dir()
    if not persona_id:
        return None
    pid = _normalize_id(persona_id)

    # 1) directory search
    dir_path = base / pid
    if dir_path.is_dir():
        # Prefer files with "-persona" in the name, then any md/yaml
        candidates: List[Path] = []
        for p in dir_path.rglob("*"):
            if not p.is_file():
                continue
            if p.suffix.lower() not in {".md", ".yml", ".yaml"}:
                continue
            candidates.append(p)
        # Soft ranking
        candidates.sort(key=lambda p: ( "-persona" not in p.stem.lower(), p.name.lower() ))
        if candidates:
            return candidates[0]

    # 2) flat file fallback
    for ext in (".md", ".yml", ".yaml"):
        p = base / f"{pid}{ext}"
        if p.exists() and p.is_file():
            return p

    return None


def _persona_label_and_path(entry: Path) -> Tuple[str, str]:
    """
    Derive a (label, id) pair from a file or directory entry under personas/.
    - For directories: id = directory name; label from contained md/yaml (title/H1) else title-cased id.
    - For files at root: id = file.stem; label similarly.
    """
    root = _personas_dir()
    persona_id = ""
    label = ""

    if entry.is_dir():
        persona_id = entry.name
        # Try to read a title from a representative file
        pf = _resolve_persona_file(persona_id)
        if pf and pf.suffix.lower() == ".md":
            try:
                t = _read_first_h1(pf.read_text(encoding="utf-8", errors="ignore"))
                label = t or _label_from_id(persona_id)
            except Exception:
                label = _label_from_id(persona_id)
        elif pf and pf.suffix.lower() in {".yml", ".yaml"}:
            try:
                import yaml  # type: ignore
                data = yaml.safe_load(pf.read_text(encoding="utf-8", errors="ignore")) or {}
                label = (data.get("title") or data.get("name") or _label_from_id(persona_id)).strip()
            except Exception:
                label = _label_from_id(persona_id)
        else:
            label = _label_from_id(persona_id)
    else:
        # file under root
        persona_id = entry.stem
        if entry.suffix.lower() == ".md":
            try:
                t = _read_first_h1(entry.read_text(encoding="utf-8", errors="ignore"))
                label = t or _label_from_id(persona_id)
            except Exception:
                label = _label_from_id(persona_id)
        elif entry.suffix.lower() in {".yml", ".yaml"}:
            try:
                import yaml  # type: ignore
                data = yaml.safe_load(entry.read_text(encoding="utf-8", errors="ignore")) or {}
                label = (data.get("title") or data.get("name") or _label_from_id(persona_id)).strip()
            except Exception:
                label = _label_from_id(persona_id)
        else:
            label = _label_from_id(persona_id)

    return label, persona_id


def _list_personas() -> List[Dict[str, str]]:
    """
    Discover personas by scanning the references folder.
    Supports both nested directories and flat files.
    """
    path = _personas_dir()
    if not path.exists():
        return [{"id": "default", "label": "Default"}]

    items: List[Dict[str, str]] = []
    # 1) directories
    for d in sorted([p for p in path.iterdir() if p.is_dir()], key=lambda x: x.name.lower()):
        label, persona_id = _persona_label_and_path(d)
        if persona_id:
            items.append({"id": persona_id, "label": label})

    # 2) root files
    for f in sorted([p for p in path.iterdir() if p.is_file() and p.suffix.lower() in {".md", ".yml", ".yaml"}], key=lambda x: x.name.lower()):
        label, persona_id = _persona_label_and_path(f)
        if persona_id and not any(it["id"] == persona_id for it in items):
            items.append({"id": persona_id, "label": label})

    # Sort: Maestro/Default first if present, then alpha for stable UX
    items.sort(key=lambda d: (d["id"] not in {"maestro", "default"}, d["label"].lower()))
    return items or [{"id": "default", "label": "Default"}]


def _current_persona(valid_ids: set[str]) -> str:
    current = session.get("maestro_persona")
    if current and current in valid_ids:
        return current
    return next(iter(valid_ids)) if valid_ids else "default"


# -------------------------------------------------------------------
# Routes (no prefix; registry will mount e.g. '/api/v1/personas')
# -------------------------------------------------------------------
@personas_bp.get("/list")
def list_personas():
    """
    Return discovered personas.
    Response: { "personas": [ { "id": "...", "label": "..." }, ... ] }
    """
    personas = _list_personas()
    return jsonify({"personas": personas}), 200


@personas_bp.get("/active")
def active_persona():
    """
    Return the currently selected persona (session-scoped).
    Response: { "persona": "<id>" }
    """
    personas = _list_personas()
    current = _current_persona({p["id"] for p in personas})
    # Keep session consistent for subsequent calls
    session["maestro_persona"] = current
    return jsonify({"persona": current}), 200


@personas_bp.post("/select")
def select_persona():
    """
    Persist a persona to the session.
    Request: { "persona": "<id>" }
    Response: { "ok": true, "persona": "<id>" } | { "ok": false, "error": "..." }
    """
    data = request.get_json(silent=True) or {}
    persona = _normalize_id((data.get("persona") or "").strip())

    valid = {p["id"] for p in _list_personas()}
    if persona and persona in valid:
        session["maestro_persona"] = persona
        return jsonify({"ok": True, "persona": persona}), 200

    return jsonify({"ok": False, "error": "Invalid persona"}), 400


# -------------------------------------------------------------------
# __all__ for tidy star-imports (optional)
# -------------------------------------------------------------------
__all__ = [
    "personas_bp",
    "bp",
    "blueprint",
    "get_blueprint",
    "__bpname__",
    "__bptag__",
    "__bpdescription__",
    "__version__",
]
