# app/registries/blueprint/blueprint_registry.py
# -*- coding: utf-8 -*-
"""
Blueprint Auto-Registration System for MyLocalFoodie
- Compatible drop-in replacement.
- Preserves public API and config keys.
- Adds base normalization, bounded recursive discovery, idempotent attach,
  and robust multi-pattern blueprint extraction.
"""

import importlib
import pkgutil
import logging
import importlib.util
from typing import Dict, Optional, List, Any, Iterable, Tuple, Set
from flask import Blueprint, Flask

# Feature flag for optional MongoDB support
FEATURE_MONGO_ENABLED = True
try:
    import pymongo
except ImportError:
    FEATURE_MONGO_ENABLED = False
    pymongo = None  # type: ignore


class BlueprintRegistry:
    """
    Auto-discovers and registers Flask blueprints from feature packages.

    Features:
    - Automatic blueprint discovery from configured base packages
    - Configurable URL prefixes per feature
    - Comprehensive error handling and logging
    - Support for multiple registration strategies
    - Blueprint validation and health checks
    - Duplicate detection and conflict prevention

    Backwards-compatible API:
        registry = BlueprintRegistry(app)
        registry.register_api_v1()  # Auto-discovers and registers all v1 features

    New hardenings (non-breaking):
    - Idempotent attach (per-process) to avoid noisy double-inits.
    - Base normalization: ".features" -> ".feature", strip ".bp"/".routes".
    - Bounded recursive discovery (configurable).
    - Quieter logs for optional bases.
    """

    _EXT_KEY = "blueprint_registry_attached"

    def __init__(self, app: Optional[Flask] = None) -> None:
        """
        Initialize the blueprint registry.

        Args:
            app: Flask application instance (optional, can be set later)
        """
        self.app: Optional[Flask] = app
        self.registered_blueprints: Dict[str, Dict[str, Any]] = {}
        self._registered_names: Set[str] = set()
        self._seen: Set[str] = set()  # Idempotency guard: canonical keys
        self.logger: logging.Logger = logging.getLogger(__name__)

        if app is not None:
            self.init_app(app)

    def init_app(self, app: Flask) -> None:
        """
        Initialize the registry with a Flask application.

        Args:
            app: Flask application instance
        """
        self.app = app

        # Set default configuration if not present
        app.config.setdefault('BLUEPRINT_BASE_PACKAGES', [])
        app.config.setdefault('BLUEPRINT_URL_PREFIXES', {})
        app.config.setdefault('BLUEPRINT_AUTO_REGISTER', True)
        app.config.setdefault('BLUEPRINT_STRICT_MODE', False)
        app.config.setdefault('BLUEPRINT_ALLOW_DUPLICATES', False)
        # New (bounded recursion)
        app.config.setdefault('BLUEPRINT_DISCOVERY_MAX_DEPTH', 3)

        # Idempotent attach guard (per-process)
        if getattr(app, "extensions", None) is None:
            app.extensions = {}
        if not app.extensions.get(self._EXT_KEY):
            app.extensions[self._EXT_KEY] = True
            self.logger.info("BlueprintRegistry initialized for Flask app")
        else:
            self.logger.info("BlueprintRegistry already attached; continuing")

    # ------------------------------------------------------------------ #
    # Public entrypoint (kept for compatibility)
    # ------------------------------------------------------------------ #
    def register_api_v1(self, base_package: str = "app.api.v1.features") -> int:
        """
        Auto-discover and register all API v1 feature blueprints.

        Args:
            base_package: Base package path for feature discovery

        Returns:
            Number of successfully registered blueprints

        Raises:
            RuntimeError: If Flask app not initialized
        """
        if not self.app:
            raise RuntimeError("Flask app not initialized. Call init_app() first.")

        # Merge explicit argument with configured extra bases
        raw_bases: List[str] = [base_package] + list(
            self.app.config.get("BLUEPRINT_BASE_PACKAGES", [])
        )

        # Gate optional v2 base on availability to avoid noisy import errors
        gated_bases: List[str] = []
        for b in raw_bases:
            if b == "app.api.v2.features":
                # Only keep v2 if app.api.v2 is importable
                if importlib.util.find_spec("app.api.v2") is not None:
                    gated_bases.append(b)
                else:
                    self.logger.debug(
                        "Skipping optional base 'app.api.v2.features': "
                        "module 'app.api.v2' not present"
                    )
            else:
                gated_bases.append(b)

        # Normalize all bases
        bases: List[str] = self._normalize_bases(gated_bases)
        url_prefixes = self.app.config.get("BLUEPRINT_URL_PREFIXES", {})
        max_depth: int = int(self.app.config.get("BLUEPRINT_DISCOVERY_MAX_DEPTH", 3))

        total = 0
        for base in bases:
            total += self._discover_and_register(base, url_prefixes, max_depth=max_depth)

        self.logger.info(
            f"Blueprint registration complete. "
            f"Registered {total} blueprints from {', '.join(bases) if bases else base_package}"
        )
        return total

    # ------------------------------------------------------------------ #
    # Core discovery & registration
    # ------------------------------------------------------------------ #
    def _discover_and_register(
        self,
        base_package: str,
        url_prefixes: Dict[str, str],
        max_depth: int = 3,
    ) -> int:
        """
        Discover and register blueprints under a (normalized) base package.

        Args:
            base_package: Base package path for feature discovery (normalized)
            url_prefixes: Dictionary mapping feature names to URL prefixes
            max_depth:    Max recursion depth for package traversal

        Returns:
            Number of successfully registered blueprints
        """
        registered_count: int = 0
        package = self._safe_import(base_package, warn=True)
        if package is None:
            # Optional base: do not treat as error unless strict mode
            if self.app and self.app.config.get('BLUEPRINT_STRICT_MODE'):
                raise ImportError(f"Failed to import base package '{base_package}'")
            return 0

        # If the imported object is not a package, nothing to traverse
        if not hasattr(package, "__path__"):
            self.logger.debug(f"Base '{base_package}' is a module, not a package; skipping traversal")
            return 0

        # Bounded DFS over subpackages (includes the base package itself first)
        for feature_package, module_name in self._iter_feature_packages(package.__name__, max_depth=max_depth):
            # §7.2: Skip MongoDB-dependent packages if FEATURE_MONGO is disabled
            mongo_packages = {'product_search', 'tags_search'}
            if module_name in mongo_packages and not FEATURE_MONGO_ENABLED:
                self.logger.info(
                    f"[registry] component=blueprint action=skip key={module_name} "
                    f"decision=dropped reason=mongo_unavailable"
                )
                continue

            self.logger.debug(f"Scanning feature package: {feature_package}")

            # URL prefix for this feature (fallback to '/api/v1/<kebab-name>')
            url_prefix = url_prefixes.get(
                module_name,
                f"/api/v1/{module_name.replace('_', '-')}"
            )

            blueprint = self._load_blueprint_from_feature(feature_package, module_name)
            if blueprint is None:
                self.logger.debug(f"No blueprint found in feature package: {feature_package}")
                continue

            if not self._validate_blueprint(blueprint, module_name, url_prefix):
                continue

            try:
                self._register_blueprint(blueprint, module_name, url_prefix, feature_package)
                registered_count += 1
            except Exception as e:
                self.logger.error(f"Failed to register blueprint from {feature_package}: {e}")
                if self.app and self.app.config.get('BLUEPRINT_STRICT_MODE'):
                    raise
                continue

        return registered_count

    # ------------------------------------------------------------------ #
    # Helpers: base normalization & traversal
    # ------------------------------------------------------------------ #
    def _normalize_bases(self, bases: List[str]) -> List[str]:
        """
        Normalize a list of base package strings:
        - Strip trailing dots/spaces.
        - Convert '.features' -> '.feature'.
        - Strip accidental '.bp' / '.routes' suffixes.
        - De-duplicate while preserving order.
        """
        out: List[str] = []
        seen: Set[str] = set()
        for raw in bases:
            if not raw:
                continue
            b = raw.strip().rstrip(".")
            # Strip known module suffixes often misconfigured as base
            for suffix in (".bp", ".routes"):
                if b.endswith(suffix):
                    parent = b[: -len(suffix)]
                    self.logger.warning(f"Ignoring non-package base '{b}'; using parent '{parent}'")
                    b = parent
            # FIX: Removed incorrect plural->singular normalization that broke 'features' directory
            # The original logic assumed 'features' was wrong and converted to 'feature', which is backwards.
            # The actual directory is 'features' (plural), so this normalization was causing the bug.
            # Commenting out the broken normalization:
            # if b.endswith(".features"):
            #     singular = b[:-1]  # remove trailing 's'
            #     self.logger.warning(f"Base '{b}' does not exist; switching to '{singular}'")
            #     b = singular
            if b and b not in seen:
                out.append(b)
                seen.add(b)
        return out

    def _iter_feature_packages(self, base_name: str, max_depth: int) -> Iterable[Tuple[str, str]]:
        """
        Scan both 'app.api.v1.feature' and 'app.api.v1.features', returning canonical list.
        Prefers 'feature' on conflicts, sorts deterministically, logs remapping decisions.
        Yields (package_path, module_name) tuples for direct children + bounded recursion.
        """
        # Compatibility scanner: scan both feature and features directories
        bases_to_scan = ['app.api.v1.feature', 'app.api.v1.features']
        seen: Dict[str, str] = {}  # canonical_key -> full_package_path

        for scan_base in bases_to_scan:
            try:
                base_mod = importlib.import_module(scan_base)
            except Exception:
                # Optional back-compat; log quietly
                continue

            if not hasattr(base_mod, "__path__"):
                continue

            # Depth 1: direct children, sorted for determinism
            children = sorted([m for _, m, _ in pkgutil.iter_modules(base_mod.__path__, scan_base + ".")])
            for name in children:
                module_name = name.rsplit(".", 1)[-1]
                canon_key = f"app.api.v1.feature.{module_name}"

                # Prefer canonical 'feature' over 'features' back-compat
                if canon_key not in seen or scan_base == 'app.api.v1.feature':
                    if canon_key in seen and scan_base == 'app.api.v1.feature':
                        self.logger.info(
                            f"[registry] component=blueprint action=remap key={canon_key} "
                            f"decision=prefer_canonical reason=feature_over_features"
                        )
                    seen[canon_key] = name

        # Yield canonical packages sorted by key, with bounded recursion
        for canon_key in sorted(seen.keys()):
            full_path = seen[canon_key]
            module_name = canon_key.rsplit(".", 1)[-1]
            yield (full_path, module_name)

            # Depth 2..N: bounded recursion into subpackages
            try:
                pkg_mod = importlib.import_module(full_path)
                if hasattr(pkg_mod, "__path__") and max_depth > 1:
                    yield from self._iter_subpackages(full_path, current_depth=2, max_depth=max_depth)
            except Exception as exc:
                self.logger.debug(f"Could not recursively scan '{full_path}': {exc}")

    def _iter_subpackages(self, parent: str, current_depth: int, max_depth: int) -> Iterable[Tuple[str, str]]:
        """Recursive helper for bounded traversal. Results are sorted for determinism."""
        try:
            parent_mod = importlib.import_module(parent)
        except Exception as exc:
            self.logger.debug(f"Skipping package '{parent}': {exc}")
            return

        if not hasattr(parent_mod, "__path__"):
            return

        subpkgs = sorted(pkgutil.iter_modules(parent_mod.__path__, parent + "."), key=lambda x: x[1])
        for _, name, is_pkg in subpkgs:
            module_name = name.rsplit(".", 1)[-1]
            yield (name, module_name)
            if is_pkg and current_depth < max_depth:
                yield from self._iter_subpackages(name, current_depth + 1, max_depth)

    # ------------------------------------------------------------------ #
    # Blueprint loading (keeps & extends original patterns)
    # ------------------------------------------------------------------ #
    def _load_blueprint_from_feature(
        self,
        feature_package: str,
        module_name: str
    ) -> Optional[Blueprint]:
        """
        Attempt to load a blueprint from a feature package.

        Tries multiple common blueprint naming patterns:
        1. {module_name}_bp from __init__.py
        2. blueprint from __init__.py
        3. {module_name}_bp from bp.py
        4. blueprint from bp.py
        5. 'bp' from bp.py (critical addition kept)
        6. {module_name}_bp from routes.py
        7. blueprint from routes.py
        8. get_blueprint() callable returning a Blueprint (extra safety)
        """
        blueprint_attr_name = f"{module_name}_bp"

        # Pattern 1/2/8: __init__.py
        try:
            init_module = importlib.import_module(feature_package)

            # name-specific
            blueprint = getattr(init_module, blueprint_attr_name, None)
            if isinstance(blueprint, Blueprint):
                self.logger.debug(f"Found blueprint '{blueprint_attr_name}' in {feature_package}.__init__")
                return blueprint

            # generic
            blueprint = getattr(init_module, 'blueprint', None)
            if isinstance(blueprint, Blueprint):
                self.logger.debug(f"Found blueprint 'blueprint' in {feature_package}.__init__")
                return blueprint

            # callable
            get_bp = getattr(init_module, 'get_blueprint', None)
            if callable(get_bp):
                try:
                    candidate = get_bp()
                    if isinstance(candidate, Blueprint):
                        self.logger.debug(f"Found blueprint via get_blueprint() in {feature_package}.__init__")
                        return candidate
                except Exception as exc:
                    self.logger.warning(f"get_blueprint() raised in {feature_package}.__init__: {exc}")

        except (ImportError, AttributeError) as e:
            self.logger.warning(f"Could not load blueprint from {feature_package}.__init__: {e}")
            import traceback
            self.logger.debug(f"Import traceback: {traceback.format_exc()}")

        # Pattern 3/4/5/8: bp.py
        try:
            bp_module = importlib.import_module(f"{feature_package}.bp")

            blueprint = getattr(bp_module, blueprint_attr_name, None)
            if isinstance(blueprint, Blueprint):
                self.logger.debug(f"Found blueprint '{blueprint_attr_name}' in {feature_package}.bp")
                return blueprint

            blueprint = getattr(bp_module, 'blueprint', None)
            if isinstance(blueprint, Blueprint):
                self.logger.debug(f"Found blueprint 'blueprint' in {feature_package}.bp")
                return blueprint

            blueprint = getattr(bp_module, 'bp', None)
            if isinstance(blueprint, Blueprint):
                self.logger.debug(f"Found blueprint 'bp' in {feature_package}.bp")
                return blueprint

            get_bp = getattr(bp_module, 'get_blueprint', None)
            if callable(get_bp):
                try:
                    candidate = get_bp()
                    if isinstance(candidate, Blueprint):
                        self.logger.debug(f"Found blueprint via get_blueprint() in {feature_package}.bp")
                        return candidate
                except Exception as exc:
                    self.logger.warning(f"get_blueprint() raised in {feature_package}.bp: {exc}")

        except (ImportError, AttributeError) as e:
            self.logger.warning(f"Could not load blueprint from {feature_package}.bp: {e}")
            import traceback
            self.logger.debug(f"Import traceback: {traceback.format_exc()}")

        # Pattern 6/7/8: routes.py
        try:
            routes_module = importlib.import_module(f"{feature_package}.routes")

            blueprint = getattr(routes_module, blueprint_attr_name, None)
            if isinstance(blueprint, Blueprint):
                self.logger.debug(f"Found blueprint '{blueprint_attr_name}' in {feature_package}.routes")
                return blueprint

            blueprint = getattr(routes_module, 'blueprint', None)
            if isinstance(blueprint, Blueprint):
                self.logger.debug(f"Found blueprint 'blueprint' in {feature_package}.routes")
                return blueprint

            get_bp = getattr(routes_module, 'get_blueprint', None)
            if callable(get_bp):
                try:
                    candidate = get_bp()
                    if isinstance(candidate, Blueprint):
                        self.logger.debug(f"Found blueprint via get_blueprint() in {feature_package}.routes")
                        return candidate
                except Exception as exc:
                    self.logger.warning(f"get_blueprint() raised in {feature_package}.routes: {exc}")

        except (ImportError, AttributeError) as e:
            self.logger.warning(f"Could not load blueprint from {feature_package}.routes: {e}")
            import traceback
            self.logger.debug(f"Import traceback: {traceback.format_exc()}")

        return None

    # ------------------------------------------------------------------ #
    # Validation & registration (compatible)
    # ------------------------------------------------------------------ #
    def _validate_blueprint(
        self,
        blueprint: Blueprint,
        module_name: str,
        url_prefix: str
    ) -> bool:
        """
        Validate blueprint before registration.

        Checks for:
        - Valid blueprint name
        - No duplicate blueprint names (unless allowed)
        - Valid URL prefix format
        - No conflicting URL prefixes
        """
        if not self.app:
            self.logger.error("Cannot validate blueprint without Flask app")
            return False

        if not getattr(blueprint, 'name', None):
            self.logger.error(f"Blueprint from module '{module_name}' has no name attribute")
            return False

        # Duplicate names (global)
        if blueprint.name in [bp.name for bp in self.app.blueprints.values()]:
            allow_duplicates = self.app.config.get('BLUEPRINT_ALLOW_DUPLICATES', False)
            if not allow_duplicates:
                # Downgrade to DEBUG to avoid noisy error logs during overlapping scans.
                self.logger.debug(
                    f"Duplicate blueprint '{blueprint.name}' encountered in module '{module_name}'; skipping"
                )
                return False
            else:
                self.logger.warning(f"Duplicate blueprint name '{blueprint.name}' detected but allowed")

        # URL prefix format
        if not url_prefix.startswith('/'):
            self.logger.error(
                f"Invalid URL prefix '{url_prefix}' for blueprint '{blueprint.name}'. Must start with '/'"
            )
            return False

        # Conflict with previously registered metadata
        for existing_module, info in self.registered_blueprints.items():
            if info['url_prefix'] == url_prefix and existing_module != module_name:
                self.logger.error(
                    f"URL prefix conflict: '{url_prefix}' already used by '{existing_module}' blueprint"
                )
                return False

        self.logger.debug(f"Blueprint '{blueprint.name}' validated successfully")
        return True

    def _register_blueprint(
        self,
        blueprint: Blueprint,
        module_name: str,
        url_prefix: str,
        feature_package: str
    ) -> None:
        """
        Register a blueprint with the Flask application (idempotent).
        """
        if not self.app:
            raise RuntimeError("Flask app not initialized")

        # Idempotency: use canonical key (module_name)
        canonical_key = module_name
        if canonical_key in self._seen:
            self.logger.info(
                f"[registry] component=blueprint action=register key={canonical_key} decision=dropped "
                f"reason=already_seen"
            )
            return

        # Check for duplicate blueprint name or module in registry
        if (blueprint.name in self._registered_names) or (module_name in self.registered_blueprints):
            self.logger.info(
                f"[registry] component=blueprint action=register key={canonical_key} decision=dropped "
                f"reason=duplicate_name"
            )
            return

        try:
            self.app.register_blueprint(blueprint, url_prefix=url_prefix)
            self._seen.add(canonical_key)
            self.registered_blueprints[module_name] = {
                'name': blueprint.name,
                'url_prefix': url_prefix,
                'package': feature_package,
                'routes': self._get_blueprint_routes(blueprint),
            }
            self._registered_names.add(blueprint.name)

            self.logger.info(
                f"[registry] component=blueprint action=register key={canonical_key} decision=kept "
                f"reason=new_registration"
            )

        except Exception as e:
            self.logger.error(
                f"[registry] component=blueprint action=register key={canonical_key} decision=dropped "
                f"reason=exception: {e}"
            )
            raise

    def _get_blueprint_routes(self, blueprint: Blueprint) -> List[str]:
        """
        Extract registered routes from a blueprint (best-effort).
        """
        routes: List[str] = []
        # Blueprint routes are stored in deferred_functions before app registration
        # After registration, they're accessible via app.url_map
        if hasattr(blueprint, 'deferred_functions'):
            for func_or_tuple in getattr(blueprint, 'deferred_functions', []):
                # Skip non-route callables
                if callable(func_or_tuple):
                    continue
                if isinstance(func_or_tuple, tuple) and len(func_or_tuple) >= 2:
                    func, options = func_or_tuple[0], func_or_tuple[1]
                    if isinstance(options, dict) and 'rule' in options:
                        routes.append(options['rule'])
        return routes

    # ------------------------------------------------------------------ #
    # Introspection API (unchanged)
    # ------------------------------------------------------------------ #
    def get_registered_blueprints(self) -> Dict[str, Dict[str, Any]]:
        """Return copy of registered blueprints metadata."""
        return self.registered_blueprints.copy()

    def get_blueprint_info(self, feature_name: str) -> Optional[Dict[str, Any]]:
        """Return metadata for a specific registered blueprint, or None."""
        return self.registered_blueprints.get(feature_name)

    def print_registered_routes(self) -> None:
        """Log a summary of all registered blueprints and their routes."""
        if not self.registered_blueprints:
            self.logger.info("No blueprints registered")
            return

        self.logger.info("=" * 80)
        self.logger.info("REGISTERED BLUEPRINTS")
        self.logger.info("=" * 80)

        for feature_name, info in sorted(self.registered_blueprints.items()):
            self.logger.info(f"\n📦 Feature: {feature_name}")
            self.logger.info(f"   Blueprint Name: {info['name']}")
            self.logger.info(f"   URL Prefix: {info['url_prefix']}")
            self.logger.info(f"   Package: {info['package']}")

            if info['routes']:
                self.logger.info(f"   Routes ({len(info['routes'])}):")
                for route in info['routes']:
                    full_route = f"{info['url_prefix']}{route}"
                    self.logger.info(f"      - {full_route}")
            else:
                self.logger.info("   Routes: (routes will be visible after app startup)")

        self.logger.info("=" * 80)
        self.logger.info(f"Total: {len(self.registered_blueprints)} blueprints registered")
        self.logger.info("=" * 80)

    # ------------------------------------------------------------------ #
    # Utilities
    # ------------------------------------------------------------------ #
    def _safe_import(self, module_path: str, warn: bool = False):
        try:
            return importlib.import_module(module_path)
        except Exception as exc:
            if warn:
                self.logger.warning(f"Could not import base package '{module_path}': {exc}")
            else:
                self.logger.debug(f"Could not import module '{module_path}': {exc}")
            return None


# Convenience function for quick setup (signature preserved)
def register_api_v1(app: Flask, base_package: str = "app.api.v1.features") -> BlueprintRegistry:
    """
    Convenience function to quickly register API v1 blueprints.

    Example:
        app = Flask(__name__)
        registry = register_api_v1(app)

    Args:
        app: Flask application instance
        base_package: Base package path for feature discovery

    Returns:
        BlueprintRegistry instance for further customization
    """
    registry = BlueprintRegistry(app)
    count = registry.register_api_v1(base_package)

    app.logger.info(f"Registered {count} API v1 blueprints")

    if app.debug:
        registry.print_registered_routes()

    return registry
