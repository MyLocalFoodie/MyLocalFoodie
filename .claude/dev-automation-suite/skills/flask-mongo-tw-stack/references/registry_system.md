# Le Repertoire Registry System Reference

## Table of Contents

1. [Registry System Overview](#registry-system-overview)
2. [Blueprint Registry](#blueprint-registry)
3. [Models Registry](#models-registry)
4. [Utils Registry](#utils-registry)
5. [Routes Registry](#routes-registry)
6. [Modules Registry](#modules-registry)
7. [Config Registry](#config-registry)
8. [Common Patterns](#common-patterns)

## Registry System Overview

The Le Repertoire architecture uses a sophisticated auto-discovery registry system for managing all application components. This eliminates manual registration and enables true modular architecture.

###

 Core Principles

1. **Auto-Discovery**: Components are automatically discovered via `pkgutil.walk_packages()`
2. **Convention-Based**: Uses naming conventions (`*_utils.py`, `bp.py`, etc.)
3. **Configuration-Driven**: Customizable via `app.config` settings
4. **Graceful Failures**: Comprehensive error handling with warnings
5. **Extension Storage**: All registries store in `app.extensions`
6. **Logging**: Detailed debug/info/warning logs for transparency

### Registry Types

```
app/registries/
├── blueprint/blueprint_registry.py  # Auto-discovers Flask blueprints
├── config/config_registry.py        # Configuration management
├── models/models_registry.py        # MongoEngine model registry
├── modules/modules_registry.py      # Business logic modules
├── routes/routes_registry.py        # Web route blueprints
└── utils/utils_registry.py          # Utility functions/classes
```

## Blueprint Registry

### Purpose

Auto-discovers and registers Flask blueprints from feature packages without manual registration.

### Discovery Mechanism

**File**: `app/registries/blueprint/blueprint_registry.py`

```python
class BlueprintRegistry:
    """
    Auto-discovers blueprints using pkgutil.walk_packages().
    
    Discovery patterns (in priority order):
    1. module.get_blueprint() function returning Blueprint
    2. module.bp variable
    3. module.blueprint variable
    4. Any attribute ending with _bp
    """
    
    def __init__(self, app: Optional[Flask] = None):
        self.registered_blueprints: Dict[str, Dict[str, Any]] = {}
        self._registered_names: Set[str] = set()
        if app:
            self.init_app(app)
```

### Configuration Options

```python
# Default configurations
app.config.setdefault('BLUEPRINT_BASE_PACKAGES', [])
app.config.setdefault('BLUEPRINT_URL_PREFIXES', {})
app.config.setdefault('BLUEPRINT_AUTO_REGISTER', True)
app.config.setdefault('BLUEPRINT_STRICT_MODE', False)
app.config.setdefault('BLUEPRINT_ALLOW_DUPLICATES', False)
app.config.setdefault('BLUEPRINT_DISCOVERY_MAX_DEPTH', 3)
```

### Usage Example

**Application Factory**:
```python
# app/__init__.py
from flask import Flask
from app.registries.blueprint.blueprint_registry import BlueprintRegistry

def create_app():
    app = Flask(__name__)
    
    # Configure blueprint discovery
    app.config['BLUEPRINT_BASE_PACKAGES'] = [
        'app.api.v1.feature',
        'app.api.v1.chatbot'
    ]
    app.config['BLUEPRINT_URL_PREFIXES'] = {
        'allergen_search': '/api/v1/allergen-search',
        'maestro': '/api/v1/maestro'
    }
    
    # Initialize registry and auto-discover
    registry = BlueprintRegistry(app)
    count = registry.register_api_v1('app.api.v1.feature')
    
    app.logger.info(f"Registered {count} blueprints")
    
    return app
```

**Feature Module** (NO manual registration needed!):
```python
# app/api/v1/feature/allergen_search/bp.py
from flask import Blueprint, jsonify

allergen_search_bp = Blueprint(
    'allergen_search',
    __name__,
    url_prefix='/api/v1/allergen-search'
)

@allergen_search_bp.route('/search', methods=['GET'])
def search():
    return jsonify({'success': True})

# The registry will automatically discover allergen_search_bp!
```

### Discovery Process

1. **Package Traversal**: Uses `pkgutil.walk_packages()` with bounded depth
2. **Base Normalization**: Strips `.features` → `.feature`, removes `.bp`/`.routes`
3. **Module Import**: Safely imports each discovered module
4. **Blueprint Extraction**: Tries multiple patterns in priority order
5. **Validation**: Checks for duplicates, valid prefixes, conflicts
6. **Registration**: Registers with Flask app and stores metadata

### Advanced Features

**Nested Features**:
```python
# Supports nested structures like:
# app/api/v1/feature/maestro/personas/bp.py
# The registry will discover this automatically!
```

**Optional Bases**:
```python
# Bases that don't exist are logged as warnings, not errors
# Unless BLUEPRINT_STRICT_MODE = True
```

**Post-Registration Hooks**:
```python
# Optional hook in feature module
def register_blueprint(app):
    """Called after blueprint registration"""
    app.logger.info("Custom initialization for feature")
```

## Models Registry

### Purpose

Provides centralized name-based access to MongoEngine models, avoiding circular imports.

### Implementation

**File**: `app/registries/models/models_registry.py`

```python
class ModelRegistry:
    """Stores model classes by name"""
    
    def __init__(self):
        self._map: Dict[str, Type[Any]] = {}
    
    def register(self, name: str, cls: Type[Any]):
        """Register a model class"""
        if name in self._map and self._map[name] is not cls:
            logger.warning(f"Duplicate registration for '{name}'")
            return
        self._map[name] = cls
        logger.debug(f"Registered model '{name}'")
    
    def get(self, name: str) -> Optional[Type[Any]]:
        """Retrieve model by name"""
        return self._map.get(name)
    
    def all(self) -> Dict[str, Type[Any]]:
        """Get all registered models"""
        return dict(self._map)
```

### Usage Pattern

**Model Registration**:
```python
# app/models/recipe/recipe_models.py
from mongoengine import Document, StringField
from flask import current_app
from app.registries.models.models_registry import get_registry

class Recipe(Document):
    name = StringField(required=True)
    # ... model definition

# Register at module level
def init_models(app):
    registry = get_registry(app)
    registry.register("Recipe", Recipe)
```

**Model Retrieval**:
```python
# In any module
from flask import current_app
from app.registries.models.models_registry import get_registry

registry = get_registry(current_app)
Recipe = registry.get("Recipe")

# Use the model
recipe = Recipe.objects(id=recipe_id).first()
```

### Flask Integration

```python
def attach_registry(app) -> ModelRegistry:
    """Attach registry to app.extensions"""
    reg = app.extensions.get("model_registry")
    if reg is None:
        reg = ModelRegistry()
        app.extensions["model_registry"] = reg
        logger.info("Attached model registry to Flask app")
    return reg

def get_registry(app) -> ModelRegistry:
    """Get or create registry"""
    reg = app.extensions.get("model_registry")
    if reg is None:
        reg = attach_registry(app)
    return reg
```

## Utils Registry

### Purpose

Auto-discovers and registers utility functions and classes from `*_utils.py` modules.

### Discovery Mechanism

**File**: `app/registries/utils/utils_registry.py`

```python
class UtilsRegistry:
    """
    Stores utilities discovered from *_utils.py modules.
    
    Discovery patterns (priority order):
    1. UTIL_EXPORTS: Dict[str, Any] - explicit exports
    2. __all__: List[str] - standard Python exports
    3. Public callables/classes - heuristic discovery
    """
    
    def __init__(self, allow_overwrite: bool = False):
        self._modules: Dict[str, ModuleType] = {}
        self._funcs: Dict[str, Any] = {}
        self._classes: Dict[str, Type[Any]] = {}
        self._allow_overwrite = allow_overwrite
```

### Configuration Options

```python
# app.config settings
app.config['UTILS_PACKAGES'] = ['app.utils']
app.config['UTILS_EXCLUDE'] = {'__pycache__', 'tests', 'testing', 'contrib', 'legacy'}
app.config['UTILS_ALLOW_OVERWRITE'] = False
app.config['UTILS_LOG_LEVEL'] = 'INFO'
```

### Utils Module Patterns

**Pattern 1: Explicit Exports** (Recommended):
```python
# app/utils/recipe/recipe_utils.py

# Optional namespace (prefixes all keys)
UTIL_NAMESPACE = "recipe"

def generate_recipe_id(name: str) -> str:
    """Generate unique recipe ID"""
    return f"RCP_{name.upper()[:3]}_{int(time.time())}"

def calculate_cost(ingredients: list) -> float:
    """Calculate total recipe cost"""
    return sum(ing['cost'] * ing['quantity'] for ing in ingredients)

# Explicit export dict
UTIL_EXPORTS = {
    "generate_id": generate_recipe_id,
    "calculate_cost": calculate_cost
}

# Optional initialization hook
def init_utils(app, registry):
    """Called during registry initialization"""
    app.logger.info("Recipe utils initialized")
    # Can perform app-specific setup here
```

**Pattern 2: __all__ Declaration**:
```python
# app/utils/validation/input_validators.py

__all__ = ['validate_input', 'sanitize_input']

def validate_input(data, schema):
    """Validate input data"""
    pass

def sanitize_input(value):
    """Sanitize string input"""
    pass
```

**Pattern 3: Heuristic Discovery**:
```python
# app/utils/formatting/response_formatters.py
# All public (non-underscore) callables are auto-discovered

def success_response(data=None, message=None):
    """Generate success response"""
    pass

def error_response(error, status_code=400):
    """Generate error response"""
    pass
```

### Usage

**Initialization**:
```python
# app/__init__.py
from app.registries.utils.utils_registry import autoload_utils

def create_app():
    app = Flask(__name__)
    
    # Auto-discover and register all utils
    count = autoload_utils(app)
    app.logger.info(f"Registered {count} utility items")
    
    return app
```

**Accessing Utils**:
```python
from flask import current_app
from app.registries.utils.utils_registry import get_utils_registry

# Get registry
reg = get_utils_registry(current_app)

# Access by namespaced key
generate_id = reg.get_func("recipe.generate_id")
recipe_id = generate_id("Pasta Carbonara")

# Or get any type
calculate_cost = reg.get("recipe.calculate_cost")
total = calculate_cost(ingredients)

# Introspection
all_funcs = reg.all_funcs()
all_classes = reg.all_classes()
```

## Routes Registry

### Purpose

Auto-discovers and registers web route blueprints (non-API pages).

### Discovery Mechanism

Similar to blueprint registry but scans `app.routes` for `*_routes.py` files.

**File**: `app/registries/routes/routes_registry.py`

```python
class RoutesRegistry:
    """
    Discovers route blueprints from app.routes/*_routes.py
    
    Configuration:
    - ROUTES_PACKAGES: ['app.routes']
    - ROUTES_EXCLUDE: {'__pycache__', 'tests', 'legacy'}
    - ROUTES_FILE_PATTERNS: ('_routes',)
    """
    
    def discover_routes(self, app: Flask):
        """Yield (module, blueprint, metadata) for each route"""
        # Uses pkgutil.walk_packages() to find *_routes.py
        # Supports both module.bp and module.get_blueprint()
```

### Usage

```python
# app/__init__.py
from app.registries.routes.routes_registry import autoload_routes

def create_app():
    app = Flask(__name__)
    
    # Auto-discover route blueprints
    count = autoload_routes(app)
    app.logger.info(f"Registered {count} route blueprints")
    
    return app
```

## Modules Registry

### Purpose

Auto-discovers and imports business logic modules from `app.modules`.

### Implementation

**File**: `app/registries/modules/modules_registry.py`

```python
def discover_modules(namespace: str = "app.modules") -> List[str]:
    """Discover subpackages under namespace"""
    pkg = importlib.import_module(namespace)
    return [
        mod.name for mod in pkgutil.iter_modules(pkg.__path__, pkg.__name__ + ".")
        if mod.ispkg
    ]

def load_modules(namespace: str = "app.modules") -> Dict[str, Any]:
    """Import all discovered modules"""
    loaded = {}
    for import_path in discover_modules(namespace):
        try:
            module = importlib.import_module(import_path)
            loaded[import_path] = module
        except Exception as exc:
            logger.error(f"Failed to load module {import_path}: {exc}")
    return loaded
```

### Usage

```python
# app/__init__.py
from app.registries.modules.modules_registry import load_modules

def create_app():
    app = Flask(__name__)
    
    # Load all business logic modules
    modules = load_modules()
    app.logger.info(f"Loaded {len(modules)} modules")
    
    return app
```

## Config Registry

### Purpose

Manages configuration classes and settings discovery.

### Usage Pattern

```python
# app/config/chatbot/maestro_config.py
from app.config.base_config import BaseConfig

class MaestroConfig(BaseConfig):
    """Maestro chatbot configuration"""
    
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
    MODEL = 'claude-sonnet-4-20250514'
    MAX_TOKENS = 4000
    
    @classmethod
    def init_app(cls, app):
        """Initialize feature-specific settings"""
        super().init_app(app)
        # Additional setup
```

## Common Patterns

### Pattern 1: pkgutil Discovery

All registries use `pkgutil.walk_packages()` for traversal:

```python
import pkgutil
import importlib

pkg = importlib.import_module("app.api.v1.feature")
for modinfo in pkgutil.walk_packages(pkg.__path__, prefix=pkg.__name__ + "."):
    # modinfo.name = full import path
    # Import and process module
    module = importlib.import_module(modinfo.name)
```

### Pattern 2: Flask Extensions Storage

All registries store in `app.extensions`:

```python
def attach_registry(app):
    reg = app.extensions.get("registry_name")
    if reg is None:
        reg = Registry()
        app.extensions["registry_name"] = reg
    return reg
```

### Pattern 3: Graceful Error Handling

```python
try:
    module = importlib.import_module(name)
except Exception as exc:
    if app.config.get('STRICT_MODE'):
        raise
    logger.warning(f"Failed to import {name}: {exc}")
    continue
```

### Pattern 4: Configuration-Driven Behavior

```python
packages = app.config.get('REGISTRY_PACKAGES', DEFAULT_PACKAGES)
exclude = set(app.config.get('REGISTRY_EXCLUDE', DEFAULT_EXCLUDE))
log_level = app.config.get('REGISTRY_LOG_LEVEL', 'INFO')
```

### Pattern 5: Metadata Extraction

```python
# Extract from module attributes
name = getattr(module, "__bpname__", default_name)
version = getattr(module, "__version__", None)
namespace = getattr(module, "UTIL_NAMESPACE", None)
```

### Pattern 6: Optional Hooks

```python
# Call optional module-level hooks
init_fn = getattr(module, "init_utils", None)
if callable(init_fn):
    try:
        init_fn(app, registry)
    except Exception as e:
        logger.warning(f"Hook failed: {e}")
```

## Best Practices

### 1. Use Explicit Exports

```python
# Preferred: Explicit UTIL_EXPORTS
UTIL_EXPORTS = {
    "function_name": actual_function,
    "class_name": ActualClass
}
```

### 2. Add Namespace Prefixes

```python
# Prevents key conflicts
UTIL_NAMESPACE = "recipe"  # Functions become "recipe.generate_id"
```

### 3. Implement Init Hooks

```python
def init_utils(app, registry):
    """Optional initialization"""
    # Set up connections, validate config, etc.
```

### 4. Use Module Metadata

```python
# Document your modules
__bpname__ = "custom_name"
__version__ = "1.0.0"
__bpdescription__ = "Feature description"
```

### 5. Follow Naming Conventions

- Utils: `*_utils.py`
- Routes: `*_routes.py`
- Blueprints: `bp.py`
- Models: `*_models.py`
- Configs: `*_config.py`

### 6. Log Appropriately

```python
logger.info("Important lifecycle events")
logger.debug("Discovery details")
logger.warning("Non-fatal issues")
logger.error("Fatal errors")
```

## Troubleshooting

### Issue: Blueprint Not Discovered

**Symptoms**: Blueprint not registered, no errors

**Solutions**:
1. Check filename is `bp.py` or contains `_bp`
2. Verify variable name is `bp`, `blueprint`, or ends with `_bp`
3. Check base package is correct in config
4. Increase BLUEPRINT_DISCOVERY_MAX_DEPTH
5. Check module doesn't have syntax errors

### Issue: Utils Not Found

**Symptoms**: `get_func()` returns None

**Solutions**:
1. Verify filename ends with `_utils.py`
2. Check UTIL_EXPORTS dict or __all__ list
3. Verify namespace prefix if used
4. Check module in configured UTILS_PACKAGES
5. Look for import errors in logs

### Issue: Circular Import

**Symptoms**: ImportError during registry initialization

**Solutions**:
1. Use lazy imports (import inside functions)
2. Use registry.get() instead of direct imports
3. Move imports to function scope
4. Check for module-level code execution

### Issue: Duplicate Registration

**Symptoms**: Warning about duplicate names

**Solutions**:
1. Check for naming conflicts
2. Use unique blueprint/util names
3. Set ALLOW_DUPLICATES = True if intentional
4. Review discovery base packages for overlaps
