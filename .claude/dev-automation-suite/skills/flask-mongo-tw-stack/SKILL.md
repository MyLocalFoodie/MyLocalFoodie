---
name: flask-mongo-tw-stack
description: Comprehensive guidance for developing production-ready Le Repertoire applications with Python-Flask backend (auto-discovery registry pattern), MongoDB with MongoEngine ODM, HTML templating with Tailwind CSS, and Vanilla JavaScript. Use this skill when building or maintaining Flask web applications with the Le Repertoire architecture, implementing MongoDB models with registries, creating API endpoints with auto-discovered blueprints, handling authentication and permissions, working with Tailwind CSS for styling, developing frontend functionality with Vanilla JavaScript, or working with the Maestro chatbot system.
license: Apache-2.0 (see LICENSE.txt)
---

# Flask-MongoDB-Tailwind Stack (Le Repertoire)

## Overview

This skill provides comprehensive guidance for developing production-ready applications with the **Le Repertoire** tech stack and architecture. The system uses sophisticated auto-discovery registries for blueprints, models, configs, modules, routes, and utilities.

**Technology Stack:**
- **Backend**: Python-Flask with auto-discovery registry architecture
- **Database**: MongoDB with MongoEngine ODM (PyMongo as fallback)
- **Frontend**: Jinja2 templating, Tailwind CSS, Vanilla JavaScript
- **Authentication**: Google OAuth with permission-based access control
- **Chatbot**: Maestro AI system with YAML-based persona configuration
- **Deployment**: Gunicorn with production-ready configuration

## When To Use This Skill

Use this skill when:
- Building Flask web applications with Le Repertoire architecture
- Implementing auto-discovery registries for blueprints, models, configs, or utils
- Creating or querying MongoDB models using MongoEngine with registry patterns
- Developing RESTful APIs with auto-discovered Flask blueprints
- Working with the Maestro chatbot system and persona configurations
- Creating frontend components with Tailwind CSS and Vanilla JavaScript
- Setting up authentication, authorization, and permission systems
- Configuring production deployment with Gunicorn
- Following Le Repertoire naming conventions and directory structure

## Le Repertoire Architecture

### Directory Structure

```
app/
├── api/v1/
│   ├── feature/              # Feature-based endpoints
│   │   ├── allergen_search/
│   │   ├── auth/
│   │   ├── maestro/
│   │   │   └── personas/     # Nested feature
│   │   ├── product_search/
│   │   └── tags_search/
│   └── chatbot/              # Chatbot grouping
│       ├── core/
│       └── refrences/        # Note: project spelling
│           ├── personas/     # YAML persona configs
│           ├── facts/
│           └── system/
├── config/                   # Configuration by feature
│   ├── chatbot/
│   ├── auth/
│   ├── gunicorn/
│   ├── mongo/
│   ├── payroll/
│   └── redis_langcache/
├── models/                   # MongoEngine models by domain
│   ├── allergens/
│   ├── business_entities/
│   │   └── base_models.py   # Base model classes
│   ├── payroll/
│   ├── recipe/
│   ├── tags/
│   └── users/
│       └── business_users_dao.py  # DAO pattern
├── modules/                  # Business logic modules
│   └── auth/
│       ├── context_vlaidator.py
│       └── permissions_system_module.py
├── registries/               # Auto-discovery registries
│   ├── blueprint/
│   │   └── blueprint_registry.py
│   ├── config/
│   │   └── config_registry.py
│   ├── models/
│   │   └── models_registry.py
│   ├── modules/
│   │   └── modules_registry.py
│   ├── routes/
│   │   └── routes_registry.py
│   └── utils/
│       └── utils_registry.py
├── routes/                   # Web routes (non-API)
└── utils/                    # Utility functions
    ├── chatbot/maestro/
    ├── auth/
    ├── payroll/
    ├── recipe/
    ├── security/
    └── validation/
```

## Auto-Discovery Registry System

### Blueprint Registry

**Location**: `app/registries/blueprint/blueprint_registry.py`

Automatically discovers and registers Flask blueprints from configured packages.

**Discovery Pattern**:
```python
# Uses pkgutil.walk_packages() with bounded depth
# Default base: "app.api.v1.feature"
# Configurable via app.config['BLUEPRINT_BASE_PACKAGES']

class BlueprintRegistry:
    def __init__(self, app: Optional[Flask] = None):
        self.registered_blueprints: Dict[str, Dict[str, Any]] = {}
        if app:
            self.init_app(app)
    
    def register_api_v1(self, base_package: str = "app.api.v1.feature"):
        """Auto-discover and register all blueprints"""
        # Discovers blueprints from base package
        # Supports multiple extraction patterns:
        # 1. module.bp variable
        # 2. module.get_blueprint() function
        # 3. module.blueprint variable
        # 4. Any attribute ending with _bp
```

**Blueprint Module Pattern**:
```python
# app/api/v1/feature/allergen_search/bp.py
from flask import Blueprint, request, jsonify

allergen_search_bp = Blueprint(
    'allergen_search',
    __name__,
    url_prefix='/api/v1/allergen-search'
)

@allergen_search_bp.route('/search', methods=['GET'])
def search_allergens():
    """Search allergens endpoint"""
    try:
        query = request.args.get('q', '')
        # Implementation
        return jsonify({'success': True, 'results': results}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Optional: Custom export function
def get_blueprint():
    """Custom blueprint accessor (auto-discovered)"""
    return allergen_search_bp
```

**Feature Initialization**:
```python
# app/api/v1/feature/allergen_search/__init__.py
# Blueprint is auto-discovered - no manual registration needed!
# The registry will find 'bp.py' and extract 'allergen_search_bp'
```

**Configuration**:
```python
# app.config settings for blueprint discovery
app.config['BLUEPRINT_BASE_PACKAGES'] = ['app.api.v1.feature', 'app.api.v1.chatbot']
app.config['BLUEPRINT_URL_PREFIXES'] = {
    'allergen_search': '/api/v1/allergen-search',
    'maestro': '/api/v1/maestro'
}
app.config['BLUEPRINT_AUTO_REGISTER'] = True
app.config['BLUEPRINT_STRICT_MODE'] = False
app.config['BLUEPRINT_ALLOW_DUPLICATES'] = False
app.config['BLUEPRINT_DISCOVERY_MAX_DEPTH'] = 3
```

### Models Registry

**Location**: `app/registries/models/models_registry.py`

Centralized registry for MongoEngine model classes.

**Usage Pattern**:
```python
from flask import current_app
from app.registries.models.models_registry import get_registry

# Get registry
registry = get_registry(current_app)

# Register model (typically done automatically at startup)
registry.register("Recipe", Recipe)

# Retrieve model
Recipe = registry.get("Recipe")
recipe = Recipe.objects(id=recipe_id).first()
```

**Registry Implementation**:
```python
class ModelRegistry:
    def __init__(self):
        self._map: Dict[str, Type[Any]] = {}
    
    def register(self, name: str, cls: Type[Any]):
        """Register a model class by name"""
        if name in self._map and self._map[name] is not cls:
            logger.warning(f"Duplicate registration for '{name}'")
            return
        self._map[name] = cls
    
    def get(self, name: str) -> Optional[Type[Any]]:
        """Retrieve a model class by name"""
        return self._map.get(name)

def attach_registry(app) -> ModelRegistry:
    """Attach registry to app.extensions"""
    reg = app.extensions.get("model_registry")
    if reg is None:
        reg = ModelRegistry()
        app.extensions["model_registry"] = reg
    return reg
```

### Utils Registry

**Location**: `app/registries/utils/utils_registry.py`

Auto-discovers utility functions from modules ending with `_utils.py`.

**Discovery Pattern**:
```python
# Discovers modules matching *_utils.py pattern
# Default base: "app.utils"
# Supports multiple export conventions:
# 1. UTIL_EXPORTS: Dict[str, Any]
# 2. __all__: List[str]
# 3. Public callables/classes (not starting with '_')
```

**Utils Module Pattern**:
```python
# app/utils/recipe/recipe_utils.py

# Optional namespace (prefixes all exports)
UTIL_NAMESPACE = "recipe"

# Explicit exports (recommended)
def generate_recipe_id(name: str) -> str:
    """Generate unique recipe ID"""
    return f"RCP_{name.upper()[:3]}_{int(time.time())}"

def calculate_cost(ingredients: list) -> float:
    """Calculate total recipe cost"""
    return sum(ing['cost'] * ing['quantity'] for ing in ingredients)

# Explicit export mapping
UTIL_EXPORTS = {
    "generate_id": generate_recipe_id,
    "calculate_cost": calculate_cost
}

# Optional initialization hook
def init_utils(app, registry):
    """Called during registry initialization"""
    app.logger.info("Recipe utils initialized")
```

**Accessing Utils**:
```python
from flask import current_app
from app.registries.utils.utils_registry import get_utils_registry

reg = get_utils_registry(current_app)

# Access with namespace prefix
generate_id = reg.get_func("recipe.generate_id")
recipe_id = generate_id("Pasta Carbonara")

# Or direct access
calculate_cost = reg.get_func("recipe.calculate_cost")
total = calculate_cost(ingredients)
```

## MongoDB with MongoEngine

### Model Definition (Le Repertoire Style)

**Base Models** (`app/models/business_entities/base_models.py`):
```python
from mongoengine import Document, StringField, DateTimeField, BooleanField
from datetime import datetime

class BaseModel(Document):
    """Base model with common fields"""
    meta = {'abstract': True}
    
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    is_active = BooleanField(default=True)
    is_deleted = BooleanField(default=False)
    
    def save(self, *args, **kwargs):
        self.updated_at = datetime.utcnow()
        return super(BaseModel, self).save(*args, **kwargs)
    
    def to_dict(self):
        """Base serialization"""
        return {
            'id': str(self.id),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'is_active': self.is_active,
            'is_deleted': self.is_deleted
        }
```

**Domain Models** (`app/models/recipe/recipe_models.py`):
```python
from mongoengine import StringField, ListField, FloatField, ReferenceField
from app.models.business_entities.base_models import BaseModel

class Recipe(BaseModel):
    meta = {
        'collection': 'recipes',
        'indexes': [
            'name',
            'recipe_id',
            {'fields': ['category', 'created_at'], 'unique': False}
        ]
    }
    
    recipe_id = StringField(required=True, unique=True)
    name = StringField(required=True, max_length=200)
    category = StringField(max_length=100)
    ingredients = ListField()
    total_cost = FloatField(default=0.0)
    
    def to_dict(self):
        data = super().to_dict()
        data.update({
            'recipe_id': self.recipe_id,
            'name': self.name,
            'category': self.category,
            'ingredients': self.ingredients,
            'total_cost': self.total_cost
        })
        return data
```

### DAO Pattern (Users Module)

**Location**: `app/models/users/business_users_dao.py`

```python
from typing import List, Optional
from app.models.users.business_users_models import BusinessUser

class BusinessUserDAO:
    """Data Access Object for BusinessUser operations"""
    
    @staticmethod
    def find_by_email(email: str) -> Optional[BusinessUser]:
        """Find user by email"""
        return BusinessUser.objects(email=email, is_deleted=False).first()
    
    @staticmethod
    def find_active_users() -> List[BusinessUser]:
        """Get all active users"""
        return list(BusinessUser.objects(is_active=True, is_deleted=False))
    
    @staticmethod
    def create_user(data: dict) -> BusinessUser:
        """Create new user"""
        user = BusinessUser(**data)
        user.save()
        return user
```

## Maestro Chatbot System

### Architecture

The Maestro chatbot uses a YAML-based persona system with sophisticated configuration.

**Directory Structure**:
```
app/api/v1/chatbot/
├── core/
│   ├── bp.py              # Chatbot API endpoints
│   └── chatbot.py         # Core chatbot logic
└── refrences/             # Note: project spelling
    ├── personas/
    │   ├── hr-pro/
    │   │   └── hr-persona.md
    │   ├── compliance-pro/
    │   │   └── compliance-persona.md
    │   ├── payroll-pro/
    │   │   └── payroll-persona.md
    │   ├── maestro.yaml
    │   ├── training.md
    │   └── index.yaml
    ├── facts/
    │   └── index.yaml
    └── system/
        └── maestro/
            ├── maestro_system_settings.yaml
            └── README.txt
```

### Persona Configuration

**Example** (`app/api/v1/chatbot/refrences/personas/maestro.yaml`):
```yaml
personas:
  hr_pro:
    name: "HR Professional"
    description: "Expert in Australian employment law and HR practices"
    system_prompt: "You are an expert HR professional..."
    temperature: 0.7
    capabilities:
      - employee_relations
      - policy_development
      - compliance
  
  payroll_pro:
    name: "Payroll Specialist"
    description: "Expert in Australian payroll and award interpretation"
    system_prompt: "You are a payroll specialist..."
    temperature: 0.5
    capabilities:
      - award_rates
      - tax_calculations
      - superannuation
```

### Chatbot Integration

**Configuration** (`app/config/chatbot/maestro_config.py`):
```python
import os
from pathlib import Path

class MaestroConfig:
    """Configuration for Maestro chatbot"""
    
    # API Configuration
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
    MODEL = 'claude-sonnet-4-20250514'
    
    # Paths
    BASE_PATH = Path(__file__).parent.parent.parent / 'api' / 'v1' / 'chatbot'
    PERSONAS_PATH = BASE_PATH / 'refrences' / 'personas'
    SYSTEM_PATH = BASE_PATH / 'refrences' / 'system' / 'maestro'
    
    # Settings
    MAX_TOKENS = 4000
    TEMPERATURE = 0.7
    
    @classmethod
    def load_persona(cls, persona_name: str) -> dict:
        """Load persona configuration from YAML"""
        import yaml
        persona_file = cls.PERSONAS_PATH / 'maestro.yaml'
        with open(persona_file, 'r') as f:
            personas = yaml.safe_load(f)
        return personas['personas'].get(persona_name, {})
```

## Frontend Development

### Tailwind CSS Integration

**Configuration** (`tailwind.config.js`):
```javascript
module.exports = {
  content: [
    "./app/templates/**/*.html",
    "./static/js/**/*.js"
  ],
  theme: {
    extend: {
      colors: {
        primary: {...},
        secondary: {...}
      }
    }
  }
}
```

**Component Structure**:
```
static/
├── css/
│   ├── components/
│   │   ├── _allergen_search.css
│   │   └── carousel.css
│   ├── input.css           # Tailwind input
│   └── output.css          # Compiled CSS
└── js/
    ├── allergens/
    │   └── allergen_search.js
    ├── auth/
    │   ├── auth.js
    │   └── google_auth.js
    ├── chatbot/maestro/
    │   └── maestro.js
    └── components/
        ├── allergen_search/
        │   └── _allergen_search.js
        └── sidebar/
            └── _sidebar.js
```

### Vanilla JavaScript Patterns

**Module Pattern** (`static/js/recipe_coster/recipe_coster.js`):
```javascript
const RecipeCoster = (function() {
    // Private state
    let ingredients = [];
    let totalCost = 0;
    
    // Private methods
    function updateCost() {
        totalCost = ingredients.reduce((sum, ing) => 
            sum + (ing.cost * ing.quantity), 0
        );
        updateUI();
    }
    
    // Public API
    return {
        async loadIngredients() {
            const response = await fetch('/api/v1/ingredients');
            const result = await response.json();
            if (result.success) {
                ingredients = result.data;
                updateCost();
            }
        },
        
        addIngredient(ingredient) {
            ingredients.push(ingredient);
            updateCost();
        },
        
        getTotalCost() {
            return totalCost;
        }
    };
})();
```

## Naming Conventions (Le Repertoire)

### File Naming
- **Models**: `{domain}_models.py` (e.g., `employees_models.py`)
- **Configs**: `{feature}_config.py` (e.g., `maestro_config.py`)
- **Utils**: `{purpose}_utils.py` (e.g., `taxRates_utils.py`)
- **Blueprints**: `bp.py` (consistent across all features)
- **Routes**: `{feature}_routes.py`
- **JavaScript**: `{feature}.js` or `_{component}.js` for partials
- **CSS**: `{feature}.css` or `_{component}.css` for partials
- **DAOs**: `{entity}_dao.py`

### Import Patterns
```python
# Absolute imports from app root
from app.models.recipe.recipe_models import Recipe
from app.models.business_entities.base_models import BaseModel
from app.config.chatbot.maestro_config import MaestroConfig
from app.utils.validation.input_validators import validate_input
from app.registries.models.models_registry import get_registry

# Relative imports within package
from .bp import allergen_search_bp
from ..base_models import BaseModel
```

### URL Patterns
- API routes: `/api/v1/{feature}/{endpoint}`
- Web routes: `/{feature}/{action}`
- Chatbot: `/api/v1/maestro/{endpoint}`

## Security and Validation

### Permission System

**Module**: `app/modules/auth/permissions_system_module.py`

```python
from functools import wraps
from flask import abort, g

def require_permission(permission: str):
    """Decorator requiring specific permission"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(g, 'user'):
                abort(401)
            if not g.user.has_permission(permission):
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator
```

### Input Validation

**Module**: `app/utils/validation/input_validators.py`

```python
def validate_input(data: dict, schema: dict) -> dict:
    """Validate input against schema"""
    errors = {}
    
    for field, rules in schema.items():
        value = data.get(field)
        
        if rules.get('required') and value is None:
            errors[field] = f'{field} is required'
            continue
        
        if value is None:
            continue
        
        if 'type' in rules and not isinstance(value, rules['type']):
            errors[field] = f'{field} must be {rules["type"].__name__}'
    
    return {
        'valid': len(errors) == 0,
        'errors': errors
    }
```

## Production Deployment

### Gunicorn Configuration

**Location**: `app/config/gunicorn/gunicorn_config.py`

```python
import multiprocessing
import os

bind = f"0.0.0.0:{os.getenv('PORT', 8000)}"
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = 'sync'
timeout = 30
keepalive = 2

accesslog = '-'
errorlog = '-'
loglevel = 'info'
```

### Environment Configuration

**Critical environment variables in `.env`**:
```bash
# Flask
FLASK_APP=run.py
FLASK_ENV=production
SECRET_KEY=your-secret-key
DEBUG=False

# MongoDB
MONGODB_HOST=localhost
MONGODB_PORT=27017
MONGODB_DB=le_repertoire
MONGODB_USERNAME=username
MONGODB_PASSWORD=password
MONGODB_AUTH_SOURCE=admin

# Redis LangCache
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Chatbot
ANTHROPIC_API_KEY=your-api-key

# Server
PORT=8000
```

## Resources

This skill includes additional resources:

### scripts/
- `mongodb_helpers.py` - MongoDB utilities
- `validate_models.py` - Model validation
- `setup_dev_env.py` - Environment setup

### references/
- `architecture_guide.md` - Detailed architecture
- `api_patterns.md` - API best practices
- `frontend_components.md` - Frontend patterns

### assets/
- `flask_boilerplate/` - Flask templates
- `tailwind_config/` - Tailwind setup
- `model_templates/` - Model templates
