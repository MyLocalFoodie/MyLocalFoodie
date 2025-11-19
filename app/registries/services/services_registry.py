# app/registries/services/services_registry.py
"""
Services Registry for MyLocalFoodie / Le Repertoire
====================================================

Auto-discovers and registers service modules from feature packages.
Any module whose basename ends with `_services.py` is imported and inspected.

Supported export conventions (evaluated in this order):

1) SERVICE_EXPORTS: Dict[str, Any]
   - Named service classes/functions to register. Example:
        SERVICE_EXPORTS = {
            "CalendarService": CalendarService,
            "InvitationService": InvitationService,
            "create_event_helper": create_event_helper,
        }
   - Optional per-module SERVICE_PRIORITY (int, higher wins) and
     SERVICE_NAMESPACE (str) to prefix keys, e.g. "calendar", "auth.oauth".

2) __all__: list[str]
   - Names exported by the module to be registered

3) Public classes/callables
   - Heuristic scan of public (non-underscore) classes and functions

Optional per-module hooks:
- SERVICE_NAMESPACE: str     # prefix registry keys
- SERVICE_PRIORITY: int      # default 100; higher priority overwrites lower
- init_services(app, registry)  # module-level initializer for side effects

Global behavior:
- Service classes and functions are stored separately for type safety
- Supports namespacing for clean hierarchical organization
- Idempotent registration (duplicate keys are logged and skipped)
- Integrates with Flask app.extensions

Integration:
-----------
Call once at startup (e.g., in application factory):

    from app.registries.services.services_registry import autoload_services
    autoload_services(app)  # discover and register *_services.py modules

Access:
-------
    from app.registries.services.services_registry import get_services_registry

    reg = get_services_registry(app)
    # fetch a service class
    CalendarService = reg.get_class("calendar.CalendarService")
    # fetch a service function
    helper_fn = reg.get_func("calendar.create_event_helper")

Notes:
------
- This registry complements your existing service layer architecture
- It provides global discovery and access to services across features
- Services remain in their feature packages (app/api/v1/features/*/services/)
- The registry simply indexes them for convenient access
"""

from __future__ import annotations

import importlib
import inspect
import logging
import pkgutil
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Optional, Set, Type

from flask import Flask

logger = logging.getLogger(__name__)

# Default scan roots and filters (overridable via app.config)
DEFAULT_SERVICE_PACKAGES = [
    "app.api.v1.features",
    "app.api.v2.features",
    "app.modules",
]
DEFAULT_EXCLUDE = {"__pycache__", "tests", "testing", "contrib", "legacy"}


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
class ServicesRegistry:
    """
    Stores service classes and functions discovered from *_services.py modules.

    - classes:  key -> service class type
    - funcs:    key -> service function/callable
    - modules:  module_name -> ModuleType

    Keys are strings; may be namespaced via SERVICE_NAMESPACE (e.g., "calendar.CalendarService").
    """

    def __init__(self, allow_overwrite: bool = False) -> None:
        self._classes: Dict[str, Type[Any]] = {}
        self._funcs: Dict[str, Callable[..., Any]] = {}
        self._modules: Dict[str, ModuleType] = {}
        self._allow_overwrite = allow_overwrite
        self._seen: Set[str] = set()  # Idempotency guard: canonical keys

    # ----- registration API -----
    def register_module(self, module: ModuleType) -> None:
        canonical_key = module.__name__
        if canonical_key in self._seen:
            logger.info(
                f"[registry] component=services action=register_module key={canonical_key} "
                f"decision=dropped reason=already_seen"
            )
            return
        self._modules[canonical_key] = module
        self._seen.add(canonical_key)
        logger.info(
            f"[registry] component=services action=register_module key={canonical_key} "
            f"decision=kept reason=new_registration"
        )

    def register_class(self, key: str, cls: Type[Any]) -> None:
        """Register a service class (idempotent)."""
        if not key or not isinstance(cls, type):
            raise ValueError("register_class requires a non-empty key and a class type")

        canonical_key = key
        if canonical_key in self._seen and self._classes.get(canonical_key) is cls:
            logger.info(
                f"[registry] component=services action=register_class key={canonical_key} "
                f"decision=dropped reason=already_seen"
            )
            return

        if key in self._classes and self._classes[key] is not cls:
            if self._allow_overwrite:
                logger.info(
                    f"[registry] component=services action=register_class key={canonical_key} "
                    f"decision=kept reason=overwrite_allowed"
                )
            else:
                logger.info(
                    f"[registry] component=services action=register_class key={canonical_key} "
                    f"decision=dropped reason=duplicate"
                )
                return

        self._classes[key] = cls
        self._seen.add(canonical_key)
        logger.info(
            f"[registry] component=services action=register_class key={canonical_key} "
            f"decision=kept reason=new_registration"
        )

    def register_func(self, key: str, func: Callable[..., Any]) -> None:
        """Register a service function (idempotent)."""
        if not key or not callable(func):
            raise ValueError("register_func requires a non-empty key and a callable")

        canonical_key = key
        if canonical_key in self._seen and self._funcs.get(canonical_key) is func:
            logger.info(
                f"[registry] component=services action=register_func key={canonical_key} "
                f"decision=dropped reason=already_seen"
            )
            return

        if key in self._funcs and self._funcs[key] is not func:
            if self._allow_overwrite:
                logger.info(
                    f"[registry] component=services action=register_func key={canonical_key} "
                    f"decision=kept reason=overwrite_allowed"
                )
            else:
                logger.info(
                    f"[registry] component=services action=register_func key={canonical_key} "
                    f"decision=dropped reason=duplicate"
                )
                return

        self._funcs[key] = func
        self._seen.add(canonical_key)
        logger.info(
            f"[registry] component=services action=register_func key={canonical_key} "
            f"decision=kept reason=new_registration"
        )

    # ----- retrieval API -----
    def get_module(self, key: str) -> Optional[ModuleType]:
        """Retrieve a service module by key."""
        return self._modules.get(key)

    def get_class(self, key: str) -> Optional[Type[Any]]:
        """Retrieve a service class by key."""
        return self._classes.get(key)

    def get_func(self, key: str) -> Optional[Callable[..., Any]]:
        """Retrieve a service function by key."""
        return self._funcs.get(key)

    def get(self, key: str) -> Optional[Any]:
        """Return class/func/module in that precedence order."""
        return self._classes.get(key) or self._funcs.get(key) or self._modules.get(key)

    # ----- introspection -----
    def all_modules(self) -> Dict[str, ModuleType]:
        return dict(self._modules)

    def all_classes(self) -> Dict[str, Type[Any]]:
        return dict(self._classes)

    def all_funcs(self) -> Dict[str, Callable[..., Any]]:
        return dict(self._funcs)

    def clear(self) -> None:
        self._modules.clear()
        self._classes.clear()
        self._funcs.clear()
        self._seen.clear()

    def __len__(self) -> int:
        return len(self._modules) + len(self._classes) + len(self._funcs)

    def __repr__(self) -> str:
        return (
            f"<ServicesRegistry modules={len(self._modules)} "
            f"classes={len(self._classes)} funcs={len(self._funcs)}>"
        )


# ---------------------------------------------------------------------------
# Flask integration
# ---------------------------------------------------------------------------
def attach_services_registry(app: Flask) -> ServicesRegistry:
    """Attach (or return existing) ServicesRegistry under app.extensions['services_registry']."""
    reg: Optional[ServicesRegistry] = app.extensions.get("services_registry")  # type: ignore[assignment]
    if reg is None:
        allow_overwrite = bool(app.config.get("SERVICES_ALLOW_OVERWRITE", False))
        reg = ServicesRegistry(allow_overwrite=allow_overwrite)
        app.extensions["services_registry"] = reg
        logger.info("[services-registry] Attached registry to Flask app")
    return reg


def get_services_registry(app: Flask) -> ServicesRegistry:
    """Retrieve the current application's ServicesRegistry, creating one if necessary."""
    reg = app.extensions.get("services_registry")  # type: ignore[assignment]
    if reg is None:
        reg = attach_services_registry(app)
    return reg


# ---------------------------------------------------------------------------
# Discovery / autoload
# ---------------------------------------------------------------------------
def autoload_services(app: Flask) -> int:
    """
    Discover and register services from configured packages.
    Only modules whose basename ends with `_services` or whose parent directory is named 'services'
    are considered.

    Returns: total registered items (modules + classes + funcs)
    """
    log = logging.getLogger(__name__)
    reg = attach_services_registry(app)

    packages = app.config.get("SERVICE_PACKAGES", DEFAULT_SERVICE_PACKAGES)
    exclude = set(app.config.get("SERVICE_EXCLUDE", DEFAULT_EXCLUDE))
    log_level = app.config.get("SERVICE_LOG_LEVEL", "INFO")
    _set_logger_level(log, log_level)

    modules_scanned = 0
    mods_registered = 0

    for pkg_name in packages:
        for mod in _iter_service_modules(pkg_name, exclude):
            modules_scanned += 1

            # Default key: module's qualified name
            module_key = mod.__name__
            reg.register_module(module_key)
            mods_registered += 1

            # Determine namespace (optional)
            ns = getattr(mod, "SERVICE_NAMESPACE", None)
            ns_prefix = f"{ns.strip()}." if isinstance(ns, str) and ns.strip() else ""

            # 1) Explicit SERVICE_EXPORTS dict
            exports = getattr(mod, "SERVICE_EXPORTS", None)
            if isinstance(exports, dict):
                for name, obj in exports.items():
                    _register_object(reg, f"{ns_prefix}{name}", obj, log)
                # Optional per-module initializer
                _call_init_hook(app, reg, mod, log)
                continue  # explicit exports take precedence

            # 2) Respect __all__ if present
            names: Optional[List[str]] = getattr(mod, "__all__", None)
            if isinstance(names, list) and names:
                for name in names:
                    obj = getattr(mod, name, None)
                    if obj is not None:
                        _register_object(reg, f"{ns_prefix}{name}", obj, log)
            else:
                # 3) Heuristic: public classes/functions only
                for name, obj in vars(mod).items():
                    if name.startswith("_"):
                        continue
                    if inspect.isclass(obj) or inspect.isfunction(obj):
                        _register_object(reg, f"{ns_prefix}{name}", obj, log)

            # 4) Optional per-module initializer
            _call_init_hook(app, reg, mod, log)

    items_registered = len(reg.all_modules()) + len(reg.all_classes()) + len(reg.all_funcs())
    log.info(
        "[services-registry] scanned %d modules, registered %d modules, %d total items",
        modules_scanned,
        mods_registered,
        items_registered,
    )
    return items_registered


def _set_logger_level(log: logging.Logger, level: str) -> None:
    try:
        log.setLevel(getattr(logging, (level or "INFO").upper(), logging.INFO))
    except Exception:
        log.setLevel(logging.INFO)


def _iter_service_modules(package_name: str, exclude: Set[str]) -> Iterator[ModuleType]:
    """
    Walk a package and import modules whose:
    - basename ends with `_services`, OR
    - parent directory is named 'services'

    Results are sorted for determinism.
    """
    log = logging.getLogger(__name__)

    try:
        pkg = importlib.import_module(package_name)
    except Exception as e:
        log.debug(f"[services-registry] skip package {package_name}: {e}")
        return iter(())

    # If it's a plain module (not a package), consider it if it matches pattern
    if not hasattr(pkg, "__path__"):
        base = package_name.rsplit(".", 1)[-1]
        if base.endswith("_services") or base == "services":
            yield pkg
        return iter(())

    # Walk submodules (sorted for determinism)
    found: List[ModuleType] = []
    modules = sorted(
        pkgutil.walk_packages(pkg.__path__, prefix=pkg.__name__ + "."),
        key=lambda x: x[1]
    )
    for _, name, _ in modules:
        base = name.rsplit(".", 1)[-1]
        if base in exclude:
            continue

        # Check if module ends with _services OR is in a 'services' directory
        parts = name.split(".")
        is_services_dir = "services" in parts
        is_services_file = base.endswith("_services")

        if not (is_services_file or is_services_dir):
            continue

        # Skip __init__.py of services directories (we want the actual service modules)
        if base == "services":
            continue

        try:
            mod = importlib.import_module(name)
            found.append(mod)
        except Exception as e:
            log.warning(f"[services-registry] failed importing {name}: {e}")

    # Yield in import order for stability
    for mod in found:
        yield mod


def _register_object(
    reg: ServicesRegistry,
    key: str,
    obj: Any,
    log: logging.Logger
) -> None:
    """Register a single object (class or function)."""
    try:
        if inspect.isclass(obj):
            reg.register_class(key, obj)
        elif inspect.isfunction(obj) or callable(obj):
            reg.register_func(key, obj)
        else:
            # Non-class/callable export: register as module entry
            log.debug(f"[services-registry] skipping non-callable export: {key}")
    except Exception as e:
        log.warning(f"[services-registry] registration failed for {key}: {e}")


def _call_init_hook(
    app: Flask,
    reg: ServicesRegistry,
    mod: ModuleType,
    log: logging.Logger
) -> None:
    """Call optional init_services hook if present."""
    init_fn = getattr(mod, "init_services", None)
    if callable(init_fn):
        try:
            init_fn(app, reg)
        except Exception as e:
            log.warning(f"[services-registry] init_services failed in {mod.__name__}: {e}")
