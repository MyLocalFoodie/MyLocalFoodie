# app/utils/utils_registry.py
"""
Utils Registry for MyCookBook
-----------------------------
Auto-discovers and registers utility functions/classes from packages under
`app.utils` (by default). Any module whose basename ends with `_utils.py`
will be imported and inspected.

Supported export conventions per module (priority order):
  1) UTIL_EXPORTS: Dict[str, Any]       # explicit names -> objects
  2) __all__: list[str]                 # names exported by the module
  3) Public callables/classes           # names not starting with '_' and callable/type

Optional per-module hooks:
  - UTIL_NAMESPACE: str                 # prefix registry keys, e.g. "text.", "db."
  - init_utils(app, registry)           # module-level initializer for side effects

Removal:
  - If a `_utils.py` file is deleted, it simply won't be discovered on next boot.
    No manual unregistration required.

Config (optional, via app.config):
  - UTILS_PACKAGES: list[str]     # default: ["app.utils"]
  - UTILS_EXCLUDE: set[str]       # default: {"__pycache__", "tests", "testing", "contrib", "legacy"}
  - UTILS_ALLOW_OVERWRITE: bool   # default: False (warn & keep existing)
  - UTILS_LOG_LEVEL: str          # default: "INFO"

Access:
    from flask import current_app
    from app.utils.utils_registry import get_utils_registry

    reg = get_utils_registry(current_app)
    slugify = reg.get_func("text.slugify")
    result = slugify("Hello World")

Wire-up:
    from app.utils.utils_registry import autoload_utils
    autoload_utils(app)  # call once during startup
"""

from __future__ import annotations

import importlib
import inspect
import logging
import pkgutil
from types import ModuleType
from typing import Any, Dict, Iterator, Optional, Set, Type

from flask import Flask


# -----------------------------------------------------------------------------
# Registry
# -----------------------------------------------------------------------------
class UtilsRegistry:
    """
    Stores utility modules, functions, and classes discovered at boot.
    - modules:  key -> Python module
    - funcs:    key -> callable
    - classes:  key -> class type
    Keys are strings; may be namespaced via UTIL_NAMESPACE (e.g., "text.slugify").
    """

    def __init__(self, allow_overwrite: bool = False) -> None:
        self._modules: Dict[str, ModuleType] = {}
        self._funcs: Dict[str, Any] = {}
        self._classes: Dict[str, Type[Any]] = {}
        self._allow_overwrite = allow_overwrite
        self._log = logging.getLogger(__name__)
        self._seen: Set[str] = set()  # Idempotency guard: canonical keys

    # ----------------- registration helpers -----------------
    def register_module(self, key: str, module: ModuleType) -> None:
        self._register(self._modules, key, module, kind="module")

    def register_func(self, key: str, func: Any) -> None:
        self._register(self._funcs, key, func, kind="function")

    def register_class(self, key: str, cls: Type[Any]) -> None:
        self._register(self._classes, key, cls, kind="class")

    def _register(self, store: Dict[str, Any], key: str, obj: Any, *, kind: str) -> None:
        canonical_key = key
        if canonical_key in self._seen and store.get(canonical_key) is obj:
            self._log.info(
                f"[registry] component=utils action=register key={canonical_key} decision=dropped reason=already_seen"
            )
            return

        if key in store and store[key] is not obj:
            if self._allow_overwrite:
                self._log.info(
                    f"[registry] component=utils action=register key={canonical_key} decision=kept reason=overwrite_allowed"
                )
            else:
                self._log.info(
                    f"[registry] component=utils action=register key={canonical_key} decision=dropped reason=duplicate"
                )
                return

        store[key] = obj
        self._seen.add(canonical_key)
        self._log.info(
            f"[registry] component=utils action=register key={canonical_key} decision=kept reason=new_registration"
        )

    # ----------------- retrieval API -----------------
    def get_module(self, key: str) -> Optional[ModuleType]:
        return self._modules.get(key)

    def get_func(self, key: str) -> Optional[Any]:
        return self._funcs.get(key)

    def get_class(self, key: str) -> Optional[Type[Any]]:
        return self._classes.get(key)

    def get(self, key: str) -> Optional[Any]:
        """Return function/class/module in that precedence order."""
        return self._funcs.get(key) or self._classes.get(key) or self._modules.get(key)

    # ----------------- introspection -----------------
    def all_modules(self) -> Dict[str, ModuleType]:
        return dict(self._modules)

    def all_funcs(self) -> Dict[str, Any]:
        return dict(self._funcs)

    def all_classes(self) -> Dict[str, Type[Any]]:
        return dict(self._classes)

    def clear(self) -> None:
        self._modules.clear()
        self._funcs.clear()
        self._classes.clear()

    def __len__(self) -> int:
        return len(self._modules) + len(self._funcs) + len(self._classes)

    def __repr__(self) -> str:
        return f"<UtilsRegistry modules={len(self._modules)} funcs={len(self._funcs)} classes={len(self._classes)}>"


# -----------------------------------------------------------------------------
# Flask integration
# -----------------------------------------------------------------------------
def attach_utils_registry(app: Flask) -> UtilsRegistry:
    """Attach (or return existing) UtilsRegistry under app.extensions['utils_registry']."""
    reg: Optional[UtilsRegistry] = app.extensions.get("utils_registry")  # type: ignore[assignment]
    if reg is None:
        allow_overwrite = bool(app.config.get("UTILS_ALLOW_OVERWRITE", False))
        reg = UtilsRegistry(allow_overwrite=allow_overwrite)
        app.extensions["utils_registry"] = reg
        logging.getLogger(__name__).info("[utils-registry] Attached registry to Flask app")
    return reg


def get_utils_registry(app: Flask) -> UtilsRegistry:
    reg = app.extensions.get("utils_registry")  # type: ignore[assignment]
    if reg is None:
        reg = attach_utils_registry(app)
    return reg


# -----------------------------------------------------------------------------
# Discovery / autoload
# -----------------------------------------------------------------------------
def autoload_utils(app: Flask) -> int:
    """
    Discover and register utilities from configured packages.
    Only modules whose basename ends with `_utils` are considered.

    Returns: total registered items (modules + funcs + classes)
    """
    log = logging.getLogger(__name__)
    reg = attach_utils_registry(app)

    packages = app.config.get("UTILS_PACKAGES", ["app.utils"])
    exclude = set(app.config.get("UTILS_EXCLUDE", {"__pycache__", "tests", "testing", "contrib", "legacy"}))
    log_level = app.config.get("UTILS_LOG_LEVEL", "INFO")
    _set_logger_level(log, log_level)

    modules_scanned = 0
    mods_registered = 0
    items_registered = 0

    for pkg_name in packages:
        for mod in _iter_utils_modules(pkg_name, exclude):
            modules_scanned += 1

            # Default key: module's qualified name (can be overridden by namespace usage)
            module_key = mod.__name__
            reg.register_module(module_key, mod)
            mods_registered += 1

            # Determine namespace (optional)
            ns = getattr(mod, "UTIL_NAMESPACE", None)
            ns_prefix = f"{ns.strip()}." if isinstance(ns, str) and ns.strip() else ""

            # 1) Explicit UTIL_EXPORTS dict
            exports = getattr(mod, "UTIL_EXPORTS", None)
            if isinstance(exports, dict):
                for name, obj in exports.items():
                    _register_object(reg, f"{ns_prefix}{name}", obj, log)
                continue  # explicit exports take precedence; skip heuristic export

            # 2) Respect __all__ if present
            names: Optional[list[str]] = getattr(mod, "__all__", None)
            if isinstance(names, list) and names:
                for name in names:
                    obj = getattr(mod, name, None)
                    _register_object(reg, f"{ns_prefix}{name}", obj, log)
            else:
                # 3) Heuristic: public callables/classes only
                for name, obj in vars(mod).items():
                    if name.startswith("_"):
                        continue
                    if inspect.isfunction(obj) or inspect.isclass(obj):
                        _register_object(reg, f"{ns_prefix}{name}", obj, log)

            # 4) Optional per-module initializer
            init_fn = getattr(mod, "init_utils", None)
            if callable(init_fn):
                try:
                    init_fn(app, reg)
                except Exception as e:
                    log.warning(f"[utils-registry] init_utils failed in {mod.__name__}: {e}")

    items_registered = len(reg.all_modules()) + len(reg.all_funcs()) + len(reg.all_classes())
    log.info(
        "[utils-registry] scanned %d modules, registered %d modules, %d total items",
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


def _iter_utils_modules(package_name: str, exclude: set[str]) -> Iterator[ModuleType]:
    """
    Walk a package and import modules whose basename ends with `_utils`.
    Includes direct package module itself if it is a single module (no __path__).
    Results are sorted for determinism.
    """
    log = logging.getLogger(__name__)

    try:
        pkg = importlib.import_module(package_name)
    except Exception as e:
        log.debug(f"[utils-registry] skip package {package_name}: {e}")
        return iter(())

    # If it's a plain module (not a package), consider it if endswith _utils
    if not hasattr(pkg, "__path__"):
        base = package_name.rsplit(".", 1)[-1]
        if base.endswith("_utils"):
            yield pkg
        return iter(())

    # Walk submodules (sorted for determinism)
    found: list[ModuleType] = []
    modules = sorted(pkgutil.walk_packages(pkg.__path__, prefix=pkg.__name__ + "."), key=lambda x: x[1])
    for _, name, _ in modules:
        base = name.rsplit(".", 1)[-1]
        if base in exclude:
            continue
        if not base.endswith("_utils"):
            continue
        try:
            mod = importlib.import_module(name)
            found.append(mod)
        except Exception as e:
            log.warning(f"[utils-registry] failed importing {name}: {e}")

    # Yield in import order for stability
    for mod in found:
        yield mod


def _register_object(reg: UtilsRegistry, key: str, obj: Any, log: logging.Logger) -> None:
    try:
        if inspect.isfunction(obj):
            reg.register_func(key, obj)
        elif inspect.isclass(obj):
            reg.register_class(key, obj)
        elif isinstance(obj, ModuleType):
            reg.register_module(key, obj)
        else:
            # Non-callable/class export: we still expose it as a module entry
            reg.register_module(key, obj)  # type: ignore[arg-type]
    except Exception as e:
        log.warning(f"[utils-registry] registration failed for {key}: {e}")
