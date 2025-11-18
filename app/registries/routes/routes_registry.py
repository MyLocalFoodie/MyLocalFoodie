# app/registries/routes/routes_registry.py
# =============================================================================
# Auto-discovery and auto-registration for *route* blueprints
# - Scans app.routes/** for modules ending with `_routes.py`
# - Accepts either get_blueprint() or a Blueprint variable (bp / *_bp)
# - Mirrors logging/metadata patterns used by the Blueprint Registry
# =============================================================================

from __future__ import annotations

import importlib
import logging
import pkgutil
from dataclasses import dataclass, field
from types import ModuleType
from typing import Callable, Dict, Iterable, Optional, Set, Tuple

from flask import Flask, Blueprint

logger = logging.getLogger(__name__)


# ----------------------------- Configuration ---------------------------------

DEFAULT_ROUTES_PACKAGES = ["app.routes"]  # roots to scan
DEFAULT_ROUTES_FILE_PATTERNS = ("_routes",)  # modules ending with these basenames
DEFAULT_ROUTES_EXCLUDE = {"__pycache__", "tests", "legacy"}

CFG_ROUTES_PACKAGES = "ROUTES_PACKAGES"
CFG_ROUTES_EXCLUDE = "ROUTES_EXCLUDE"
CFG_ROUTES_FILE_PATTERNS = "ROUTES_FILE_PATTERNS"
CFG_ROUTES_LOG_LEVEL = "ROUTES_LOG_LEVEL"
CFG_ROUTES_REGISTER_ERRORS = "ROUTES_REGISTER_ERRORS"  # bool: skip on errors vs raise


# ------------------------------- Data Model ----------------------------------

@dataclass
class RouteMeta:
    name: str
    import_name: str
    module: str
    url_prefix: Optional[str] = None
    tag: Optional[str] = None
    desc: Optional[str] = None
    version: Optional[str] = None


# -------------------------------- Registry -----------------------------------

class RoutesRegistry:
    """
    Registry that discovers and registers *endpoint/ui* blueprints for pages/routes.
    Discovery targets modules within `app.routes` whose filename ends with `_routes.py`.
    """

    def __init__(self) -> None:
        self._registered: Dict[str, RouteMeta] = {}
        self._attached_app: Optional[Flask] = None
        self._seen: Set[str] = set()  # Idempotency guard: canonical keys

    # -- App attachment --

    def attach(self, app: Flask) -> None:
        self._attached_app = app
        app.extensions["routes_registry"] = self
        # Allow per-app log level override
        level = getattr(logging, str(app.config.get(CFG_ROUTES_LOG_LEVEL, "INFO")).upper(), logging.INFO)
        logger.setLevel(level)
        logger.info("[routes-registry] attached to Flask app")

    # -- Discovery --

    def discover_routes(self, app: Flask) -> Iterable[Tuple[ModuleType, Blueprint, RouteMeta]]:
        """
        Yield (module, blueprint, metadata) for each discovered route module.
        Results are sorted for determinism.
        """
        packages = app.config.get(CFG_ROUTES_PACKAGES, DEFAULT_ROUTES_PACKAGES)
        excludes = set(app.config.get(CFG_ROUTES_EXCLUDE, DEFAULT_ROUTES_EXCLUDE))
        name_suffixes = tuple(app.config.get(CFG_ROUTES_FILE_PATTERNS, DEFAULT_ROUTES_FILE_PATTERNS))

        for root_pkg in packages:
            try:
                pkg = importlib.import_module(root_pkg)
            except Exception as exc:
                logger.error("[routes-registry] cannot import root package '%s': %s", root_pkg, exc, exc_info=True)
                continue

            logger.info("[routes-registry] scanning %s ...", root_pkg)
            # Sort modules for deterministic order
            modinfos = sorted(pkgutil.walk_packages(pkg.__path__, prefix=pkg.__name__ + "."), key=lambda x: x[1])
            for modinfo in modinfos:
                mod_name = modinfo.name.split(".")[-1]
                if (mod_name in excludes) or any(p in modinfo.name for p in excludes):
                    continue
                # Must end with an allowed suffix (e.g., *_routes)
                if not any(modinfo.name.endswith(suf) for suf in name_suffixes):
                    continue

                module = None
                try:
                    module = importlib.import_module(modinfo.name)
                except Exception as exc:
                    if app.config.get(CFG_ROUTES_REGISTER_ERRORS, True):
                        logger.warning("[routes-registry] import skipped for %s: %s", modinfo.name, exc)
                        continue
                    raise

                bp, meta = self._extract_blueprint_and_meta(module)
                if not bp:
                    logger.debug("[routes-registry] no blueprint export found in %s", modinfo.name)
                    continue

                yield (module, bp, meta)

    # -- Extraction helpers --

    def _extract_blueprint_and_meta(self, module: ModuleType) -> Tuple[Optional[Blueprint], RouteMeta]:
        """
        Accepts either:
          - get_blueprint() -> Blueprint
          - a variable named bp / blueprint / *_bp referencing a Blueprint
        Metadata: __bpname__, __bpprefix__, __bptag__, __bpdescription__, __version__
        """
        # 1) Function-based accessor
        get_bp: Optional[Callable[[], Blueprint]] = getattr(module, "get_blueprint", None)
        if callable(get_bp):
            try:
                bp = get_bp()
                meta = self._meta_from(module, bp)
                return bp, meta
            except Exception as exc:
                logger.error("[routes-registry] get_blueprint() failed in %s: %s", module.__name__, exc, exc_info=True)
                return None, RouteMeta(name=module.__name__, import_name=module.__name__, module=module.__name__)

        # 2) Variable-based discovery
        # Prefer 'bp', then 'blueprint', then any attr ending with '_bp'
        candidates = []
        for attr_name in ("bp", "blueprint"):
            if isinstance(getattr(module, attr_name, None), Blueprint):
                candidates.append(attr_name)
        # *_bp fallback
        if not candidates:
            for attr_name in dir(module):
                if attr_name.endswith("_bp") and isinstance(getattr(module, attr_name), Blueprint):
                    candidates.append(attr_name)

        if candidates:
            chosen = candidates[0]
            bp = getattr(module, chosen)
            meta = self._meta_from(module, bp)
            return bp, meta

        return None, RouteMeta(name=module.__name__, import_name=module.__name__, module=module.__name__)

    def _meta_from(self, module: ModuleType, bp: Blueprint) -> RouteMeta:
        name = getattr(module, "__bpname__", bp.name)
        prefix = getattr(module, "__bpprefix__", getattr(bp, "url_prefix", None))
        tag = getattr(module, "__bptag__", None)
        desc = getattr(module, "__bpdescription__", None)
        ver = getattr(module, "__version__", None)
        return RouteMeta(
            name=name,
            import_name=bp.import_name,
            module=module.__name__,
            url_prefix=prefix,
            tag=tag,
            desc=desc,
            version=ver,
        )

    # -- Registration --

    def register(self, app: Flask, bp: Blueprint, meta: RouteMeta) -> None:
        canonical_key = meta.name
        if canonical_key in self._seen:
            logger.info(
                f"[registry] component=routes action=register key={canonical_key} decision=dropped reason=already_seen"
            )
            return

        try:
            app.register_blueprint(bp)
            self._seen.add(canonical_key)
            self._registered[meta.name] = meta
            logger.info(
                f"[registry] component=routes action=register key={canonical_key} decision=kept reason=new_registration"
            )
            # Optional post-hook
            register_hook = getattr(importlib.import_module(meta.module), "register_blueprint", None)
            if callable(register_hook):
                try:
                    register_hook(app)
                except Exception as exc:
                    logger.warning("[routes-registry] register_blueprint() hook failed in %s: %s", meta.module, exc)
        except Exception as exc:
            logger.error(
                f"[registry] component=routes action=register key={canonical_key} decision=dropped reason=exception: {exc}"
            )
            if not app.config.get(CFG_ROUTES_REGISTER_ERRORS, True):
                raise

    # -- Summary/Introspection --

    def get_all(self) -> Dict[str, RouteMeta]:
        return dict(self._registered)

    def summary(self) -> str:
        lines = ["", "===============================================================================", "REGISTERED ROUTE BLUEPRINTS", "===============================================================================", ""]
        for name, meta in sorted(self._registered.items(), key=lambda kv: kv[0].lower()):
            lines.append(f"• {name}")
            lines.append(f"   Module:     {meta.module}")
            lines.append(f"   ImportName: {meta.import_name}")
            lines.append(f"   Prefix:     {meta.url_prefix}")
            if meta.tag:
                lines.append(f"   Tag:        {meta.tag}")
            if meta.version:
                lines.append(f"   Version:    {meta.version}")
        lines.append("===============================================================================");
        return "\n".join(lines)


# ---------------------------- Public API helpers -----------------------------

def autoload_routes(app: Flask) -> int:
    """
    Discover and register all *route* blueprints under app.routes.
    Returns the count of registered blueprints.
    """
    reg = get_routes_registry(app)
    count = 0
    discovered = list(reg.discover_routes(app))
    for _module, bp, meta in discovered:
        reg.register(app, bp, meta)
        count += 1

    # Log a neat summary at the end
    if count:
        logger.info("Route registration complete. Registered %d route blueprints from %s", count, ", ".join(app.config.get(CFG_ROUTES_PACKAGES, DEFAULT_ROUTES_PACKAGES)))
        logger.info(reg.summary())
    else:
        logger.info("No route blueprints discovered under %s", ", ".join(app.config.get(CFG_ROUTES_PACKAGES, DEFAULT_ROUTES_PACKAGES)))
    return count


def get_routes_registry(app: Flask) -> RoutesRegistry:
    reg = app.extensions.get("routes_registry")
    if not isinstance(reg, RoutesRegistry):
        reg = RoutesRegistry()
        reg.attach(app)
    return reg
