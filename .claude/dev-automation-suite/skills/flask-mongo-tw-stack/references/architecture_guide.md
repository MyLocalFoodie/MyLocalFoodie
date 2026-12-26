# Flask-MongoDB-Tailwind Architecture Guide

## Table of Contents

1. [Application Structure](#application-structure)
2. [Registry Pattern](#registry-pattern)
3. [Blueprint Organization](#blueprint-organization)
4. [Configuration Management](#configuration-management)
5. [Model Organization](#model-organization)
6. [Module System](#module-system)
7. [Utilities Structure](#utilities-structure)

## Application Structure

### Overview

The application follows a **feature-based modular architecture** with clear separation of concerns. This structure enables:

- Independent development of features
- Easy testing and mocking
- Clear dependency tracking
- Hot-reloading in development
- Scalable codebase organization

### Directory Layout

```
app/
├── __init__.py              # Application factory
├── api/                     # API endpoints
│   └── v1/                  # API version 1
│       ├── feature_a/       # Feature module
│       │   ├── __init__.py  # Registry registration
│       │   ├── bp.py        # Blueprint & routes
│       │   └── README.md    # Feature documentation
│       └── feature_b/       # Another feature
├── config/                  # Configuration files
│   ├── __init__.py
│   ├── base_config.py       # Base configuration class
│   ├── mongo/               # MongoDB configs
│   ├── gunicorn/            # Server configs
│   └── feature/             # Feature-specific configs
├── models/                  # MongoEngine models
│   ├── __init__.py
│   ├── business_entities/   # Domain models
│   │   ├── employees_models.py
│   │   └── companies_models.py
│   └── system/              # System models
│       └── users_models.py
├── modules/                 # Business logic
│   ├── __init__.py
│   ├── auth/                # Authentication module
│   │   ├── permissions_system_module.py
│   │   └── oauth_module.py
│   └── validation/          # Validation module
├── registries/              # Component registries
│   ├── __init__.py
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
├── routes/                  # Web routes (non-API)
│   ├── __init__.py
│   └── main_routes.py
├── utils/                   # Utility functions
│   ├── __init__.py
│   ├── validation/
│   │   └── input_validators.py
│   └── formatting/
│       └── response_formatters.py
├── templates/               # Jinja2 templates
│   ├── base.html
│   ├── index.html
│   └── components/          # Reusable components
└── static/                  # Static files
    ├── css/
    │   ├── input.css        # Tailwind input
    │   └── output.css       # Compiled CSS
    ├── js/
    │   ├── main.js
    │   └── components/
    └── img/
```

## Registry Pattern

### Purpose

The Registry Pattern provides:

1. **Centralized Discovery**: All components are registered in one place
2. **Loose Coupling**: Components don't need to know about each other directly
3. **Dynamic Loading**: Components can be loaded at runtime
4. **Single Source of Truth**: One place to manage all component relationships

### Blueprint Registry

**Location**: `app/registries/blueprint/blueprint_registry.py`

```python
from flask import Flask

class BlueprintRegistry:
    """Central registry for all Flask blueprints"""
    
    _blueprints = {}
    
    @classmethod
    def register(cls, name: str, blueprint):
        """
        Register a blueprint
        
        Args:
            name: Unique identifier for the blueprint
            blueprint: Flask Blueprint instance
        """
        if name in cls._blueprints:
            raise ValueError(f"Blueprint '{name}' already registered")
        cls._blueprints[name] = blueprint
    
    @classmethod
    def init_app(cls, app: Flask):
        """
        Register all blueprints with Flask app
        
        Args:
            app: Flask application instance
        """
        for name, blueprint in cls._blueprints.items():
            app.register_blueprint(blueprint)
            app.logger.info(f"Registered blueprint: {name}")
    
    @classmethod
    def get(cls, name: str):
        """Get blueprint by name"""
        return cls._blueprints.get(name)
    
    @classmethod
    def list_all(cls):
        """List all registered blueprints"""
        return list(cls._blueprints.keys())
```

**Usage in Feature Module**:

```python
# app/api/v1/feature_name/__init__.py
from app.registries.blueprint.blueprint_registry import BlueprintRegistry
from .bp import feature_bp

# Register the blueprint
BlueprintRegistry.register('feature_name', feature_bp)
```

**Usage in Application Factory**:

```python
# app/__init__.py
from flask import Flask
from app.registries.blueprint.blueprint_registry import BlueprintRegistry

def create_app():
    app = Flask(__name__)
    
    # Import all feature modules (triggers registration)
    import app.api.v1.feature_name
    
    # Initialize all blueprints
    BlueprintRegistry.init_app(app)
    
    return app
```

### Config Registry

**Location**: `app/registries/config/config_registry.py`

```python
class ConfigRegistry:
    """Central registry for configuration classes"""
    
    _configs = {}
    
    @classmethod
    def register(cls, name: str, config_class):
        """Register a configuration class"""
        cls._configs[name] = config_class
    
    @classmethod
    def get(cls, name: str):
        """Get configuration by name"""
        return cls._configs.get(name)
    
    @classmethod
    def get_instance(cls, name: str, *args, **kwargs):
        """Get instantiated configuration"""
        config_class = cls.get(name)
        if config_class:
            return config_class(*args, **kwargs)
        return None
```

### Models Registry

**Location**: `app/registries/models/models_registry.py`

```python
class ModelsRegistry:
    """Central registry for MongoEngine models"""
    
    _models = {}
    
    @classmethod
    def register(cls, name: str, model_class):
        """Register a model class"""
        cls._models[name] = model_class
    
    @classmethod
    def get(cls, name: str):
        """Get model by name"""
        return cls._models.get(name)
    
    @classmethod
    def list_all(cls):
        """List all registered models"""
        return list(cls._models.keys())
```

## Blueprint Organization

### Feature Structure

Each feature follows a consistent structure:

```
feature_name/
├── __init__.py      # Registry registration
├── bp.py            # Blueprint definition and routes
└── README.md        # Feature documentation
```

### Blueprint Definition

**File**: `bp.py`

```python
from flask import Blueprint, request, jsonify, current_app
from app.modules.auth.permissions_system_module import require_permission
from app.utils.validation.input_validators import validate_input

# Create blueprint
feature_bp = Blueprint(
    'feature_name',                    # Blueprint name
    __name__,                          # Import name
    url_prefix='/api/v1/feature-name'  # URL prefix
)


@feature_bp.route('/items', methods=['GET'])
@require_permission('feature.read')
def list_items():
    """
    List all items
    
    Returns:
        JSON response with items list
    """
    try:
        from app.models.feature.feature_models import Item
        
        items = Item.objects().order_by('-created_at')
        
        return jsonify({
            'success': True,
            'data': [item.to_dict() for item in items]
        }), 200
        
    except Exception as e:
        current_app.logger.error(f'Error listing items: {str(e)}')
        return jsonify({
            'success': False,
            'error': 'Failed to retrieve items'
        }), 500


@feature_bp.route('/items', methods=['POST'])
@require_permission('feature.create')
def create_item():
    """
    Create a new item
    
    Returns:
        JSON response with created item
    """
    try:
        from app.models.feature.feature_models import Item
        
        data = request.get_json()
        
        # Validate input
        validation_result = validate_input(data, {
            'name': {'required': True, 'type': str, 'max_length': 100},
            'description': {'required': False, 'type': str, 'max_length': 500}
        })
        
        if not validation_result['valid']:
            return jsonify({
                'success': False,
                'errors': validation_result['errors']
            }), 400
        
        # Create item
        item = Item(**data)
        item.save()
        
        return jsonify({
            'success': True,
            'data': item.to_dict(),
            'message': 'Item created successfully'
        }), 201
        
    except Exception as e:
        current_app.logger.error(f'Error creating item: {str(e)}')
        return jsonify({
            'success': False,
            'error': 'Failed to create item'
        }), 500


@feature_bp.route('/items/<item_id>', methods=['GET'])
@require_permission('feature.read')
def get_item(item_id):
    """
    Get specific item by ID
    
    Args:
        item_id: Item identifier
        
    Returns:
        JSON response with item data
    """
    try:
        from app.models.feature.feature_models import Item
        from app.utils.mongodb.mongodb_helpers import get_or_404
        
        item = get_or_404(Item, id=item_id)
        
        return jsonify({
            'success': True,
            'data': item.to_dict()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f'Error getting item: {str(e)}')
        return jsonify({
            'success': False,
            'error': str(e)
        }), 404 if 'not found' in str(e).lower() else 500
```

### Blueprint Registration

**File**: `__init__.py`

```python
from app.registries.blueprint.blueprint_registry import BlueprintRegistry
from .bp import feature_bp

# Register blueprint with registry
BlueprintRegistry.register('feature_name', feature_bp)
```

## Configuration Management

### Base Configuration

All feature configurations inherit from BaseConfig:

```python
# app/config/base_config.py
import os
from dotenv import load_dotenv

load_dotenv()


class BaseConfig:
    """Base configuration with common settings"""
    
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # MongoDB
    MONGODB_HOST = os.getenv('MONGODB_HOST', 'localhost')
    MONGODB_PORT = int(os.getenv('MONGODB_PORT', 27017))
    MONGODB_DB = os.getenv('MONGODB_DB')
    MONGODB_USERNAME = os.getenv('MONGODB_USERNAME')
    MONGODB_PASSWORD = os.getenv('MONGODB_PASSWORD')
    MONGODB_AUTH_SOURCE = os.getenv('MONGODB_AUTH_SOURCE', 'admin')
    
    # Server
    PORT = int(os.getenv('PORT', 5000))
    
    @classmethod
    def init_app(cls, app):
        """Initialize app-specific configurations"""
        pass
```

### Feature Configuration

```python
# app/config/feature/feature_config.py
from app.config.base_config import BaseConfig
import os


class FeatureConfig(BaseConfig):
    """Feature-specific configuration"""
    
    # Feature settings
    FEATURE_SETTING_1 = os.getenv('FEATURE_SETTING_1', 'default')
    FEATURE_SETTING_2 = int(os.getenv('FEATURE_SETTING_2', 10))
    
    @classmethod
    def init_app(cls, app):
        """Initialize feature-specific settings"""
        super().init_app(app)
        # Additional feature initialization
        pass
```

## Model Organization

### Domain-Based Organization

Models are organized by business domain:

```
app/models/
├── business_entities/
│   ├── employees_models.py
│   ├── companies_models.py
│   └── departments_models.py
├── financial/
│   ├── invoices_models.py
│   └── payments_models.py
└── system/
    ├── users_models.py
    └── permissions_models.py
```

### Model Standards

All models should follow these standards:

1. **Naming**: Use singular form (Employee, not Employees)
2. **Meta Configuration**: Always include collection name and indexes
3. **Timestamps**: Include created_at and updated_at fields
4. **Serialization**: Implement to_dict() method
5. **Validation**: Use MongoEngine field validators
6. **Documentation**: Include docstrings

## Module System

Modules contain reusable business logic that can be used across features:

```
app/modules/
├── auth/
│   ├── permissions_system_module.py
│   ├── oauth_module.py
│   └── session_module.py
├── email/
│   └── email_service_module.py
└── validation/
    └── data_validation_module.py
```

### Module Pattern

```python
# app/modules/auth/permissions_system_module.py
from functools import wraps
from flask import abort, g

def require_permission(permission):
    """
    Decorator to require specific permission
    
    Args:
        permission: Required permission string (e.g., 'feature.read')
    """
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

## Utilities Structure

Utilities are organized by purpose:

```
app/utils/
├── validation/
│   └── input_validators.py
├── formatting/
│   ├── response_formatters.py
│   └── date_formatters.py
└── mongodb/
    └── query_helpers.py
```

Each utility module should be focused and reusable across the application.
