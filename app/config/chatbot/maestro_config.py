# app/config/chatbot/maestro_config.py
# ======================================================================
# Maestro feature configuration
#
# Addresses:
# - "personas_dir not found: None" from logs by robustly resolving the
#   personas directory across both spellings: "references" and "refrences".
# - Provides registry-compatible exports for config_registry autoload.
# - Non-fatal if directories are missing; defaults are still provided.
#
# Now also:
# - Optionally aligns personas_dir resolution with the PersonasRegistry
#   config knobs (PERSONAS_ROOT / PERSONAS_EXTRA_ROOTS) when an app
#   instance is available (via register_config).
# - Provides centralized RAG / vector search configuration so agentic
#   Maestro services (MongoDB + embeddings + memory) can consume a
#   single, registry-backed config dict.
# ======================================================================

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Optional, List
from logging import getLogger

log = getLogger(__name__)

# Project anchor
APP_DIR = Path(__file__).resolve().parents[2]  # .../app/config/chatbot -> up 2 => /app
CHATBOT_ROOT = APP_DIR / "api" / "v1" / "chatbot"

# Accept both spellings used in tree(s)
#   .../chatbot/references/personas
#   .../chatbot/refrences/personas   (sic)
PERSONAS_CANDIDATES: List[Path] = [
    CHATBOT_ROOT / "references" / "personas",
    CHATBOT_ROOT / "refrences" / "personas",
]

SYSTEM_CANDIDATES: List[Path] = [
    CHATBOT_ROOT / "references" / "system",
    CHATBOT_ROOT / "refrences" / "system",
]

# ---------------------------------------------------------------------- #
# Defaults
# ---------------------------------------------------------------------- #

DEFAULTS: Dict[str, Any] = {
    # Core Maestro chat settings
    "feature": "maestro",
    "enabled": True,
    "model": "gpt-4.1-mini",
    "temperature": 0.2,
    "top_p": 1.0,
    "max_tokens": 1024,
    "persona_default": "default",
    "timeout_seconds": 60,
    # HR Assistant RAG Integration Settings
    "hr_rag_enabled": True,
    "hr_rag_max_results": 3,
    "hr_rag_strict_mode": True,       # Enforce database results when found
    "hr_roles_debug_endpoints": True, # Enable /hr/roles/search and /hr/roles/get
    # ------------------------------------------------------------------ #
    # Maestro Agentic RAG / Vector Search Settings
    # ------------------------------------------------------------------ #
    # High-level toggle for Maestro's general RAG pipeline
    "rag_enabled": True,
    # MongoDB database and collection names for Maestro RAG
    "rag_db_name": "maestro_ai",
    "rag_vector_collection": "maestro_embeddings",
    "rag_memory_collection": "maestro_chat_history",
    # Vector index configuration (MongoDB Atlas vectorSearch)
    "rag_vector_index_name": "vector_index",
    "rag_vector_path": "embedding",
    "rag_vector_exact": True,
    "rag_vector_limit_default": 5,
    # Embeddings + LLM model identifiers (used by RAG services)
    "rag_embedding_model": "voyage-3-large",
    # By default, align the RAG LLM with the core Maestro model, but
    # keep a separate knob so you can split them later if needed.
    "rag_llm_model": "gpt-4.1-mini",
}


def _first_existing(paths: List[Path]) -> Optional[Path]:
    for p in paths:
        if p.exists() and p.is_dir():
            return p
    return None


@dataclass
class MaestroConfig:
    # Core Maestro chat
    enabled: bool = bool(DEFAULTS["enabled"])
    model: str = str(DEFAULTS["model"])
    temperature: float = float(DEFAULTS["temperature"])
    top_p: float = float(DEFAULTS["top_p"])
    max_tokens: int = int(DEFAULTS["max_tokens"])
    timeout_seconds: int = int(DEFAULTS["timeout_seconds"])
    persona_default: str = str(DEFAULTS["persona_default"])
    personas_dir: Optional[str] = None
    system_dir: Optional[str] = None

    # HR RAG settings
    hr_rag_enabled: bool = bool(DEFAULTS["hr_rag_enabled"])
    hr_rag_max_results: int = int(DEFAULTS["hr_rag_max_results"])
    hr_rag_strict_mode: bool = bool(DEFAULTS["hr_rag_strict_mode"])
    hr_roles_debug_endpoints: bool = bool(DEFAULTS["hr_roles_debug_endpoints"])

    # Maestro Agentic RAG / Vector Search settings
    rag_enabled: bool = bool(DEFAULTS["rag_enabled"])
    rag_db_name: str = str(DEFAULTS["rag_db_name"])
    rag_vector_collection: str = str(DEFAULTS["rag_vector_collection"])
    rag_memory_collection: str = str(DEFAULTS["rag_memory_collection"])
    rag_vector_index_name: str = str(DEFAULTS["rag_vector_index_name"])
    rag_vector_path: str = str(DEFAULTS["rag_vector_path"])
    rag_vector_exact: bool = bool(DEFAULTS["rag_vector_exact"])
    rag_vector_limit_default: int = int(DEFAULTS["rag_vector_limit_default"])
    rag_embedding_model: str = str(DEFAULTS["rag_embedding_model"])
    rag_llm_model: str = str(DEFAULTS["rag_llm_model"])

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------- #
# Core loader
# ---------------------------------------------------------------------- #

def load_maestro_config(app: Optional[Any] = None) -> Dict[str, Any]:
    """
    Compose Maestro configuration from defaults + optional JSON override
    + resolved paths for personas/system dirs.

    If `app` is provided (e.g., via config_registry's register_config hook),
    personas_dir resolution will first honour:
        app.config["PERSONAS_ROOT"]
        app.config["PERSONAS_EXTRA_ROOTS"]
    which matches the PersonasRegistry behaviour, then falls back to
    the static PERSONAS_CANDIDATES.

    If `app` is None, the original PERSONAS_CANDIDATES behaviour is used.
    Non-fatal if not present.

    RAG-related keys (rag_*) are also merged from DEFAULTS and optional
    JSON overrides; no additional behaviour is required here. RAG services
    can consume them directly from the returned dict.
    """
    cfg: Dict[str, Any] = dict(DEFAULTS)

    # Optional local JSON override (same directory as this file)
    json_override = Path(__file__).with_name("config.json")
    if json_override.exists():
        try:
            override = json.loads(json_override.read_text(encoding="utf-8"))
            if isinstance(override, dict):
                cfg.update(override)
        except Exception as e:
            log.warning("[Maestro] failed reading %s: %s", json_override, e)

    # --- Resolve personas_dir ---

    persona_search_roots: List[Path] = []

    if app is not None:
        # Prefer the same knobs used by the PersonasRegistry
        root_cfg = app.config.get("PERSONAS_ROOT")
        extra_cfg = app.config.get("PERSONAS_EXTRA_ROOTS", [])

        if root_cfg:
            root_path = Path(root_cfg)
            if not root_path.is_absolute():
                root_path = Path(app.root_path) / root_path
            persona_search_roots.append(root_path)

        if isinstance(extra_cfg, (list, tuple)):
            for extra in extra_cfg:
                extra_path = Path(extra)
                if not extra_path.is_absolute():
                    extra_path = Path(app.root_path) / extra_path
                persona_search_roots.append(extra_path)

    # If nothing configured or app is None, fall back to static candidates
    if not persona_search_roots:
        persona_search_roots.extend(PERSONAS_CANDIDATES)

    personas_dir_path = _first_existing(persona_search_roots)

    # --- Resolve system_dir (same behaviour as before) ---
    system_dir_path = _first_existing(SYSTEM_CANDIDATES)

    if not personas_dir_path:
        # Preserve the familiar error log but include candidates for easier debugging
        log.error(
            "[Maestro] personas_dir not found. candidates=%s",
            [str(p) for p in persona_search_roots],
        )
    else:
        cfg["personas_dir"] = str(personas_dir_path)

    if system_dir_path:
        cfg["system_dir"] = str(system_dir_path)

    return cfg


# ---------------------------------------------------------------------- #
# Registry integration (autoload by app.registries.config.config_registry)
# ---------------------------------------------------------------------- #
#
# The config registry looks for:
#   - CONFIGS / CONFIG dicts
#   - register_config(app, registry) hooks
#   - classes ending with 'Config'
#
# Here we:
#   - Keep the legacy MAESTRO_CONFIG + Maestro alias for direct imports.
#   - Expose CONFIG + CONFIG_NAMESPACE so ConfigRegistry can merge this
#     under a stable key (e.g., "chatbot.maestro").
#   - Provide register_config(app, reg) so the registry can build a dict
#     using the same personas roots as the PersonasRegistry.
# ---------------------------------------------------------------------- #

# Namespace / priority hints for ConfigRegistry (optional but useful)
CONFIG_NAMESPACE = "chatbot.maestro"
CONFIG_PRIORITY = 100  # Medium/default priority


def maestro_config_dict() -> Dict[str, Any]:
    """Exported factory that legacy callers can import & call (no app context)."""
    return load_maestro_config(app=None)


# Legacy global dict (kept for backwards-compat direct imports)
MAESTRO_CONFIG: Dict[str, Any] = maestro_config_dict()

# Alias for clarity/compatibility with class-based lookups
Maestro = MaestroConfig


# ConfigRegistry-visible single CONFIG dict
# (this will be registered under CONFIG_NAMESPACE if provided)
CONFIG: Dict[str, Any] = MAESTRO_CONFIG


def register_config(app: Any, reg: Any) -> None:
    """
    Hook for app.registries.config.config_registry._register_from_module.

    This will:
      - Build a Maestro config dict using `load_maestro_config(app)` so
        personas_dir honours PERSONAS_ROOT / PERSONAS_EXTRA_ROOTS.
      - Register it under CONFIG_NAMESPACE (or a derived module key).

    RAG-related config (rag_*) is included in the dict and therefore
    automatically visible to RAG/vector-search services that resolve
    configuration via the registry.
    """
    try:
        cfg = load_maestro_config(app=app)
        key = CONFIG_NAMESPACE or None
        priority = CONFIG_PRIORITY

        if hasattr(reg, "register_dict"):
            if key is None:
                # Derive a reasonable default key from module path if needed
                # (This mirrors config_registry._module_key semantics loosely.)
                key = "chatbot.maestro"
            reg.register_dict(key, cfg, priority=priority)
            log.info(
                "[Maestro] registered config with registry key=%s priority=%s "
                "personas_dir=%s system_dir=%s rag_enabled=%s",
                key,
                priority,
                cfg.get("personas_dir"),
                cfg.get("system_dir"),
                cfg.get("rag_enabled"),
            )
        else:
            log.debug("[Maestro] registry object has no register_dict; skipping registration")

    except Exception as e:
        log.warning("[Maestro] register_config failed: %s", e)


# For defensive direct import use:
__all__ = [
    "MaestroConfig",
    "Maestro",
    "load_maestro_config",
    "maestro_config_dict",
    "MAESTRO_CONFIG",
    "CONFIG",
    "CONFIG_NAMESPACE",
    "CONFIG_PRIORITY",
    "register_config",
]
