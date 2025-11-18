# app/registries/config_registry.py
"""
Config Registry for MyCookBook / Le Repertoire
==============================================

Auto-discovers and registers configuration modules from `app.config` and its
subpackages. Any module whose basename ends with `_config.py` is imported and
inspected.

Supported export conventions (evaluated in this order):

1) CONFIGS: Dict[str, dict]
   - Named configuration dictionaries to register. Example:
        CONFIGS = {
            "auth": {...},
            "email": {...},
        }
   - Optional per-module CONFIG_PRIORITY (int, higher wins) and
     CONFIG_NAMESPACE (str) to prefix keys, e.g. "payroll", "auth.oauth".

2) CONFIG: dict
   - A single configuration dictionary for the module.
   - Key is derived from module path (or CONFIG_NAMESPACE if provided).

3) register_config(app, registry)
   - Module-level hook to perform custom registration:
        def register_config(app, registry): registry.register_dict("my.feature", {...}, priority=150)

4) Classes ending with "Config" (e.g., DevelopmentConfig, ProductionConfig)
   - Class-based Flask config objects. These are collected and can be applied
     to Flask via `apply_env_class_to_app(app, env_name)` or `apply_selected_class_to_app(app, class_name)`.

Optional exports per module:
- CONFIG_NAMESPACE: str
- CONFIG_PRIORITY: int         (default 100; larger number overrides lower ones)
- VALIDATORS: list[callable]    (each receives `mapping` after merge)
- validate_config(mapping): callable

Global behavior:
- All discovered dict configs are merged into a registry-wide layered mapping,
  honoring priority (higher priority overwrites lower).
- You can fetch merged dictionaries by key or fetch the entire merged mapping.
- You can also apply a chosen class-based config to Flask's `app.config` and
  then overlay any merged dict configs into `app.config["FEATURE_CONFIGS"]`
  (kept separate to avoid polluting top-level Flask settings).

Integration:
-----------
Call once at startup (e.g., in application factory):

    from app.registries.config_registry import autoload_configs, apply_env_class_to_app
    autoload_configs(app)  # discover and register *_config.py
    # Optionally apply a class config based on env:
    apply_env_class_to_app(app, env_name=os.getenv("FLASK_ENV", "development"))

Access:
-------
    from app.registries.config_registry import get_config_registry

    reg = get_config_registry(app)
    # fetch a named dict config
    email_cfg = reg.get_dict("email") or {}
    # fetch merged mapping of all dict configs (flattened by their keys)
    merged = reg.get_merged()

Notes:
------
- This registry is additive and non-destructive: it does not replace your
  central `base_config.py` or `get_config()` flow. It complements it.
- It stores itself in `app.extensions['config_registry']`.
"""

from __future__ import annotations

import importlib
import inspect
import logging
import pkgutil
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Optional, Set, Tuple, Type

from flask import Flask

# Feature flag for optional MongoDB support
FEATURE_MONGO_ENABLED = True
try:
    import pymongo
except ImportError:
    FEATURE_MONGO_ENABLED = False
    pymongo = None  # type: ignore

logger = logging.getLogger(__name__)

# Default scan roots and filters (overridable via app.config)
DEFAULT_CONFIG_PACKAGES = ["app.config"]
DEFAULT_EXCLUDE = {"__pycache__", "tests", "testing", "contrib", "legacy"}


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
class ConfigRegistry:
    """
    Stores configuration dictionaries and config classes discovered from *_config.py modules.

    - dicts:   key -> (priority, mapping)
    - classes: name -> class (e.g., 'DevelopmentConfig')
    - modules: module_name -> ModuleType

    Higher priority overwrites lower when merging dicts with the same key.
    """

    def __init__(self, allow_overwrite: bool = True) -> None:
        self._dicts: Dict[str, Tuple[int, Dict[str, Any]]] = {}
        self._classes: Dict[str, Type[Any]] = {}
        self._modules: Dict[str, ModuleType] = {}
        self._validators: List[Callable[[Dict[str, Any]], None]] = []
        self._allow_overwrite = allow_overwrite
        self._seen: Set[str] = set()  # Idempotency guard: canonical keys

    # ----- registration API -----
    def register_module(self, module: ModuleType) -> None:
        canonical_key = module.__name__
        if canonical_key in self._seen:
            logger.info(f"[registry] component=config action=register_module key={canonical_key} decision=dropped reason=already_seen")
            return
        self._modules[canonical_key] = module
        self._seen.add(canonical_key)
        logger.info(f"[registry] component=config action=register_module key={canonical_key} decision=kept reason=new_registration")

    def register_dict(self, key: str, mapping: Dict[str, Any], priority: int = 100, **kwargs) -> None:
        """
        Register a config dictionary with optional metadata (idempotent).

        Args:
            key: Config key identifier
            mapping: Configuration dictionary
            priority: Priority level (higher overwrites lower)
            **kwargs: Additional metadata (e.g., metadata={...})
        """
        if not key or not isinstance(mapping, dict):
            raise ValueError("register_dict requires a non-empty key and a dict mapping")

        canonical_key = key
        entry = {"mapping": mapping}
        if "metadata" in kwargs:
            entry["metadata"] = kwargs["metadata"]

        if key in self._dicts:
            old_pri, _ = self._dicts[key]
            if priority >= old_pri or self._allow_overwrite:
                logger.info(f"[registry] component=config action=register_dict key={canonical_key} decision=kept reason=priority_override (old={old_pri}, new={priority})")
                self._dicts[key] = (priority, entry if "metadata" in kwargs else mapping)
            else:
                logger.info(f"[registry] component=config action=register_dict key={canonical_key} decision=dropped reason=lower_priority (existing={old_pri}, new={priority})")
        else:
            self._dicts[key] = (priority, entry if "metadata" in kwargs else mapping)
            logger.info(f"[registry] component=config action=register_dict key={canonical_key} decision=kept reason=new_registration")

    def register_dicts(self, items: Dict[str, Dict[str, Any]], priority: int = 100, namespace: Optional[str] = None) -> None:
        for name, mapping in items.items():
            k = f"{namespace}.{name}" if namespace else name
            self.register_dict(k, mapping, priority=priority)

    def register_class(self, cls: Type[Any]) -> None:
        name = getattr(cls, "__name__", None)
        if not name:
            raise ValueError("register_class requires a named class")
        if name in self._classes and self._classes[name] is not cls and not self._allow_overwrite:
            logger.warning(f"[config-registry] duplicate class ignored: {name}")
            return
        self._classes[name] = cls
        logger.info(f"[config-registry] class registered: {name}")

    def register_validator(self, fn: Callable[[Dict[str, Any]], None]) -> None:
        self._validators.append(fn)

    # ----- retrieval / merge API -----
    def get_dict(self, key: str) -> Optional[Dict[str, Any]]:
        item = self._dicts.get(key)
        return dict(item[1]) if item else None

    def all_dicts(self) -> Dict[str, Dict[str, Any]]:
        return {k: dict(v) for k, (_, v) in self._dicts.items()}

    def get_merged(self) -> Dict[str, Any]:
        """
        Produce a single merged mapping of all *dict* configs:
        - Each top-level key is the dict-key itself (e.g., "auth", "email", "payroll.accrual")
        - Value is the dict registered for that key with the highest priority
          (i.e., last-writer-wins based on priority).
        """
        merged: Dict[str, Any] = {}
        # Reconstruct a priority ordering without losing info:
        items = [(k, pri, m) for k, (pri, m) in self._dicts.items()]
        items.sort(key=lambda x: x[1])  # lowest priority first
        for key, _, mapping in items:
            merged[key] = dict(mapping)  # overwrite by increasing priority
        # Validators (post-merge)
        for val in self._validators:
            try:
                val(merged)
            except Exception as e:
                logger.warning(f"[config-registry] validator raised: {e}")
        return merged

    def get_classes(self) -> Dict[str, Type[Any]]:
        return dict(self._classes)

    def get_class(self, name: str) -> Optional[Type[Any]]:
        return self._classes.get(name)

    # ----- Flask application helpers -----
    def mount_feature_configs(self, app: Flask) -> None:
        """
        Mount merged dict configs under app.config['FEATURE_CONFIGS'] to avoid polluting
        Flask's top-level app.config namespace.
        """
        merged = self.get_merged()
        app.config.setdefault("FEATURE_CONFIGS", {})
        app.config["FEATURE_CONFIGS"].update(merged)
        logger.info("[config-registry] FEATURE_CONFIGS updated with %d entries", len(merged))

    def __len__(self) -> int:
        return len(self._dicts) + len(self._classes)

    def __repr__(self) -> str:
        return f"<ConfigRegistry dicts={len(self._dicts)} classes={len(self._classes)} modules={len(self._modules)}>"


# ---------------------------------------------------------------------------
# Flask integration
# ---------------------------------------------------------------------------
def attach_config_registry(app: Flask) -> ConfigRegistry:
    reg: Optional[ConfigRegistry] = app.extensions.get("config_registry")  # type: ignore[assignment]
    if reg is None:
        allow_overwrite = bool(app.config.get("CONFIG_ALLOW_OVERWRITE", True))
        reg = ConfigRegistry(allow_overwrite=allow_overwrite)
        app.extensions["config_registry"] = reg
        logger.info("[config-registry] attached to Flask app")
    return reg


def get_config_registry(app: Flask) -> ConfigRegistry:
    reg: Optional[ConfigRegistry] = app.extensions.get("config_registry")  # type: ignore[assignment]
    if reg is None:
        reg = attach_config_registry(app)
    return reg


# ---------------------------------------------------------------------------
# Discovery & Loading
# ---------------------------------------------------------------------------
def autoload_configs(app: Flask) -> int:
    """
    Discover *_config.py modules and register their dicts/classes.

    Config knobs (optional, via app.config):
      - CONFIG_PACKAGES: list[str] roots to scan (default: ["app.config"])
      - CONFIG_EXCLUDE: set[str] of module basenames to ignore
      - CONFIG_LOG_LEVEL: str logging level (default INFO)

    Returns: number of modules successfully scanned.
    """
    reg = attach_config_registry(app)
    packages = app.config.get("CONFIG_PACKAGES", DEFAULT_CONFIG_PACKAGES)
    exclude = set(app.config.get("CONFIG_EXCLUDE", DEFAULT_EXCLUDE))
    log_level = app.config.get("CONFIG_LOG_LEVEL", "INFO")
    _set_logger_level(logger, log_level)

    scanned = 0
    for pkg_name in packages:
        for mod in _iter_config_modules(pkg_name, exclude):
            scanned += 1
            reg.register_module(mod)
            try:
                _register_from_module(app, reg, mod)
            except Exception as e:
                logger.warning(f"[config-registry] registration failed for {mod.__name__}: {e}")

    # Optional per-app validator hook:
    app_validator = getattr(app, "validate_feature_configs", None)
    if callable(app_validator):
        try:
            app_validator(reg.get_merged())
        except Exception as e:
            logger.warning(f"[config-registry] app-level validator raised: {e}")

    logger.info("[config-registry] scanned %d modules", scanned)
    # Mount merged feature configs into app.config
    reg.mount_feature_configs(app)
    return scanned


def _iter_config_modules(package_name: str, exclude: set[str]) -> Iterator[ModuleType]:
    """
    Walk a package and import modules whose basename ends with `_config`.
    Includes direct module if package_name refers to a single module.
    Results are sorted for determinism.
    """
    try:
        pkg = importlib.import_module(package_name)
    except Exception as e:
        logger.debug(f"[config-registry] skip package {package_name}: {e}")
        return iter(())

    # If it's a plain module (not a package)
    if not hasattr(pkg, "__path__"):
        base = package_name.rsplit(".", 1)[-1]
        if base.endswith("_config"):
            yield pkg
        return iter(())

    # Walk submodules (sorted for determinism)
    found: List[ModuleType] = []
    modules = sorted(pkgutil.walk_packages(pkg.__path__, prefix=pkg.__name__ + "."), key=lambda x: x[1])
    for _, name, _ in modules:
        base = name.rsplit(".", 1)[-1]
        if base in exclude:
            continue
        if not base.endswith("_config"):
            continue
        try:
            mod = importlib.import_module(name)
            found.append(mod)
        except Exception as e:
            logger.warning(f"[config-registry] failed importing {name}: {e}")

    for mod in found:
        yield mod


def _register_from_module(app: Flask, reg: ConfigRegistry, mod: ModuleType) -> None:
    """
    Read exports in a module and register dicts/classes/validators as needed.
    """
    # §7.2: Skip MongoDB-dependent packages if FEATURE_MONGO is disabled
    mongo_packages = {'product_search', 'tags_search'}
    mod_basename = mod.__name__.split('.')[-1]
    if mod_basename in mongo_packages and not FEATURE_MONGO_ENABLED:
        logger.info(
            f"[registry] component=blueprint action=skip key={mod_basename} "
            f"decision=dropped reason=mongo_unavailable"
        )
        return

    ns = getattr(mod, "CONFIG_NAMESPACE", None)
    priority = getattr(mod, "CONFIG_PRIORITY", 100)
    validators = getattr(mod, "VALIDATORS", None)
    if isinstance(validators, list):
        for v in validators:
            if callable(v):
                reg.register_validator(v)

    # 1) CONFIGS dict (preferred explicit)
    configs = getattr(mod, "CONFIGS", None)
    if isinstance(configs, dict) and configs:
        reg.register_dicts(configs, priority=priority, namespace=ns)

    # 2) CONFIG single dict
    single = getattr(mod, "CONFIG", None)
    if isinstance(single, dict) and single:
        key = ns or _module_key(mod)
        reg.register_dict(key, single, priority=priority)

    # 3) register_config hook
    reg_fn = getattr(mod, "register_config", None)
    if callable(reg_fn):
        try:
            reg_fn(app, reg)
        except Exception as e:
            logger.warning(f"[config-registry] register_config failed in {mod.__name__}: {e}")

    # 4) classes ending with 'Config'
    for _, obj in inspect.getmembers(mod, inspect.isclass):
        if obj.__module__ != mod.__name__:
            continue
        if obj.__name__.endswith("Config"):
            reg.register_class(obj)

    # 5) module-level validate_config(mapping)
    validate_fn = getattr(mod, "validate_config", None)
    if callable(validate_fn):
        # Wrap into registry validators to run post-merge
        reg.register_validator(lambda merged, _fn=validate_fn: _safe_validate(_fn, merged, mod.__name__))


def _module_key(mod: ModuleType) -> str:
    """
    Derive a sensible default key for a CONFIG dict from a module path.
    e.g., 'app.config.auth.oauth_config' -> 'auth.oauth'
    """
    parts = mod.__name__.split(".")
    try:
        idx = parts.index("config")
        tail = parts[idx + 1 :]
        if not tail:
            return "config"
        base = ".".join(tail)
    except ValueError:
        base = parts[-1]
    if base.endswith("_config"):
        base = base[: -len("_config")]
    return base or "config"


def _safe_validate(fn: Callable[[Dict[str, Any]], None], merged: Dict[str, Any], modname: str) -> None:
    try:
        fn(merged)
    except Exception as e:
        logger.warning(f"[config-registry] validate_config failed for {modname}: {e}")


def _set_logger_level(log: logging.Logger, level: str) -> None:
    try:
        log.setLevel(getattr(logging, (level or "INFO").upper(), logging.INFO))
    except Exception:
        log.setLevel(logging.INFO)


# ---------------------------------------------------------------------------
# Application helpers for class-based configs
# ---------------------------------------------------------------------------
def apply_env_class_to_app(app: Flask, env_name: Optional[str] = None) -> Optional[str]:
    """
    Apply a class-based config to the Flask app based on an environment name.
    Matches (case-insensitive) against known class names:
        - DevelopmentConfig
        - TestingConfig
        - ProductionConfig
        - <Custom>Config

    Returns the class name applied, or None if not found.
    """
    reg = get_config_registry(app)
    env = (env_name or "").strip().lower()
    if not env:
        return None

    classes = reg.get_classes()
    # Simple heuristic: pick first class whose lowercase name starts with env
    # e.g., "development" -> "DevelopmentConfig"
    target = None
    for name in sorted(classes.keys()):
        if name.lower().startswith(env):
            target = name
            break

    if not target:
        logger.info(f"[config-registry] no config class matched env '{env}'")
        return None

    apply_selected_class_to_app(app, target)
    return target


def apply_selected_class_to_app(app: Flask, class_name: str) -> None:
    """
    Apply the named class-based config to Flask's app.config (uppercase attributes only).
    """
    reg = get_config_registry(app)
    cls = reg.get_class(class_name)
    if not cls:
        raise KeyError(f"Config class '{class_name}' not found in registry")

    obj = cls()  # instantiate
    applied = 0
    for k in dir(obj):
        if k.isupper():
            app.config[k] = getattr(obj, k)
            applied += 1
    logger.info(f"[config-registry] applied class '{class_name}' to app.config ({applied} keys)")

    # Re-mount feature dict configs (in case class changes toggles)
    reg.mount_feature_configs(app)


# ---------------------------------------------------------------------------
# Optional convenience
# ---------------------------------------------------------------------------
def apply_and_mount_all(app: Flask, env_name: Optional[str] = None) -> None:
    """
    Convenience wrapper to:
      1) autoload all *_config.py
      2) apply a class-based config for the given env (if provided)
      3) mount merged dict configs into app.config['FEATURE_CONFIGS']
    """
    autoload_configs(app)
    if env_name:
        apply_env_class_to_app(app, env_name=env_name)
    get_config_registry(app).mount_feature_configs(app)
