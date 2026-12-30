import logging

logger = logging.getLogger(__name__)
# ============================================================================
#                        app/config/base_config.py
#           Configuration for Blueprint Auto-Registration System
# ============================================================================

import os
from datetime import timedelta
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from flask import Flask
    from app.registries.config.config_registry import ConfigRegistry


# ----------------------------------------------------------------------------
# Registry Metadata
# ----------------------------------------------------------------------------
CONFIG_NAMESPACE = "core"           # For registry key: "core.base"
CONFIG_VERSION = "1.0.0"            # For tracking config evolution
CONFIG_DESCRIPTION = "Base configuration and environment variants for the MyCookBook application."
CONFIG_EXPORTS = ["Config", "DevelopmentConfig", "TestingConfig", "ProductionConfig", "get_config"]

# ----------------------------------------------------------------------------
# Base Config Class
# ----------------------------------------------------------------------------
class Config:
    """Base configuration class."""

    # Flask Core Settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    DEBUG = False
    TESTING = False

    # Feature Flags
    FEATURE_MONGO = os.environ.get('FEATURE_MONGO', 'true').lower() in ('true', '1', 'yes')

    # MongoDB Configuration - Base settings (can be overridden by env-specific configs)
    # Note: MONGODB_URI must be set in production. Development/testing configs provide defaults.
    MONGODB_SETTINGS = {
        'host': os.environ.get('MONGODB_URI'),
        'connect': False,  # Handle connection errors gracefully
        'maxPoolSize': int(os.environ.get('MONGODB_MAX_POOL_SIZE', 50)),
        'minPoolSize': int(os.environ.get('MONGODB_MIN_POOL_SIZE', 10)),
        'serverSelectionTimeoutMS': int(os.environ.get('MONGODB_SERVER_SELECTION_TIMEOUT_MS', 5000)),
    }

    # Also expose individual settings for backward compatibility
    MONGO_URI = os.environ.get('MONGODB_URI')
    MONGODB_URI = os.environ.get('MONGODB_URI')
    MONGO_DBNAME = os.environ.get('MONGODB_DBNAME') or os.environ.get('MONGO_DBNAME')
    MONGODB_DBNAME = os.environ.get('MONGODB_DBNAME') or os.environ.get('MONGO_DBNAME')
    MONGODB_MAX_POOL_SIZE = int(os.environ.get('MONGODB_MAX_POOL_SIZE', 50))
    MONGODB_MIN_POOL_SIZE = int(os.environ.get('MONGODB_MIN_POOL_SIZE', 10))
    MONGODB_SERVER_SELECTION_TIMEOUT_MS = int(os.environ.get('MONGODB_SERVER_SELECTION_TIMEOUT_MS', 5000))

    # MongoDB Collection Names
    COLLECTION_BUSINESS_USERS = 'business_users'
    COLLECTION_BUSINESS_VENUES = 'business_venues'
    COLLECTION_AUTH_AUDIT_LOG = 'auth_audit_log'
    COLLECTION_AUTH_LOCKOUTS = 'auth_lockouts'

    # Blueprint Auto-Registration Settings
    BLUEPRINT_BASE_PACKAGES = [
        'app.api.v1.features',
        'app.api.v2.features',  # Support for multiple API versions
    ]

    # Services Registry Auto-Discovery Settings
    SERVICE_PACKAGES = [
        'app.api.v1.features',
        'app.api.v2.features',
        'app.modules',
        'app.services',  # Include standalone services directory
    ]

    # URL Prefix Mapping for Features
    BLUEPRINT_URL_PREFIXES = {
        # Recipe Management Features
        'recipe_search': '/api/v1/recipes/search',
        'recipe_coster': '/api/v1/recipes/costing',
        'recipe_generator': '/api/v1/recipes/generate',
        'recipe_manager': '/api/v1/recipes',
        'recipe_import': '/api/v1/recipes/import',
        'recipe_export': '/api/v1/recipes/export',

        # Ingredient Management
        'ingredient_manager': '/api/v1/ingredients',
        'ingredient_search': '/api/v1/ingredients/search',
        'ingredient_substitution': '/api/v1/ingredients/substitutions',

        # User Features
        'user_preferences': '/api/v1/users/preferences',
        'user_collections': '/api/v1/users/collections',
        'user_ratings': '/api/v1/users/ratings',

        # Meal Planning
        'meal_planner': '/api/v1/meal-plans',
        'shopping_list': '/api/v1/shopping-lists',
        'nutrition_tracker': '/api/v1/nutrition',

        # Authentication & Authorization
        'auth': '/auth',  # Login pages and authentication (not API)
        'user_profile': '/api/v1/users/profile',

        # Analytics & Reports
        'recipe_analytics': '/api/v1/analytics/recipes',
        'user_analytics': '/api/v1/analytics/users',

        # Admin Features
        'admin_dashboard': '/api/v1/admin/dashboard',
        'admin_users': '/api/v1/admin/users',
        'admin_recipes': '/api/v1/admin/recipes',
    }

    # Blueprint Registration Behavior
    BLUEPRINT_AUTO_REGISTER = True
    BLUEPRINT_STRICT_MODE = False
    BLUEPRINT_ALLOW_DUPLICATES = False

    # API Configuration
    API_TITLE = "MyCookBook API"
    API_VERSION = "1.0.0"
    API_DESCRIPTION = "RESTful API for recipe management and meal planning"

    # Rate Limiting (if using Flask-Limiter)
    RATELIMIT_ENABLED = True
    RATELIMIT_DEFAULT = "100 per hour"
    RATELIMIT_STORAGE_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379'

    # CORS Settings
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '').split(',') or ['http://localhost:3000']
    CORS_SUPPORTS_CREDENTIALS = True

    # Logging Configuration
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    # Session Configuration
    SESSION_TYPE = 'mongodb'
    SESSION_PERMANENT = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    # CSRF Protection (Flask-WTF)
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None  # Session-based, no time limit
    WTF_CSRF_SSL_STRICT = True  # Enforce HTTPS in production
    WTF_CSRF_CHECK_DEFAULT = True  # Check CSRF on all POST/PUT/DELETE requests


# ----------------------------------------------------------------------------
# Environment-Specific Configurations
# ----------------------------------------------------------------------------
class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    TESTING = False
    BLUEPRINT_STRICT_MODE = False

    # MongoDB configuration - Read from environment (required)
    # MONGODB_URI must be set in .env file (local or cloud)
    # Example: MONGODB_URI=mongodb://localhost:27017/mycookbook_dev
    MONGODB_SETTINGS = {
        'host': os.environ.get('MONGODB_URI'),
        'connect': False,
        'maxPoolSize': int(os.environ.get('MONGODB_MAX_POOL_SIZE', 50)),
        'minPoolSize': int(os.environ.get('MONGODB_MIN_POOL_SIZE', 10)),
        'serverSelectionTimeoutMS': int(os.environ.get('MONGODB_SERVER_SELECTION_TIMEOUT_MS', 5000)),
    }

    CORS_ORIGINS = ['http://localhost:3000', 'http://localhost:5000']
    SESSION_COOKIE_SECURE = False
    WTF_CSRF_SSL_STRICT = False  # Allow HTTP in development
    LOG_LEVEL = 'DEBUG'


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    DEBUG = True
    BLUEPRINT_STRICT_MODE = True

    MONGODB_SETTINGS = {
        'host': 'mongodb://localhost:27017/mycookbook_test',
        'connect': False,
    }

    RATELIMIT_ENABLED = False
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    TESTING = False
    BLUEPRINT_STRICT_MODE = True

    MONGODB_SETTINGS = {
        'host': os.environ.get('MONGODB_URI'),
        'connect': False,
        'maxPoolSize': 100,
        'minPoolSize': 20,
        'serverSelectionTimeoutMS': 5000,
        'tls': True,
        'tlsAllowInvalidCertificates': False,
    }

    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Strict'
    LOG_LEVEL = 'WARNING'

    # Note: SECRET_KEY validation should be done at runtime in validate_config()
    # to avoid import-time errors in non-production environments


# ----------------------------------------------------------------------------
# Config Registry Integration Hooks
# ----------------------------------------------------------------------------
config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config(config_name=None):
    """Return the config class for a given name."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    if config_name not in config:
        raise ValueError("Unknown FLASK_ENV. Use development, testing or production")
    return config[config_name]


def register_config(app: "Flask", registry: "ConfigRegistry") -> None:
    """
    Registry hook — executed by config_registry.py on discovery.
    Registers environment configurations for global lookup.

    Args:
        app (Flask): Current Flask app
        registry (ConfigRegistry): Active configuration registry
    """
    # Provide a unified map for environment variants
    registry.register_dict(
        key="core.config",
        mapping={
            "default": get_config(),
            "development": DevelopmentConfig,
            "testing": TestingConfig,
            "production": ProductionConfig,
        },
        metadata={
            "version": CONFIG_VERSION,
            "namespace": CONFIG_NAMESPACE,
            "description": CONFIG_DESCRIPTION,
            "source": __file__,
        },
    )


def validate_flask_config(app: "Flask", config_obj: Optional[type] = None) -> bool:
    """
    Flask app-level validation hook (not for config_registry auto-discovery).
    Returns True if configuration is valid for runtime use.

    Note: Renamed from validate_config to avoid registry autodiscovery collision.
    The registry expects validate_config(merged: Dict) signature, but this function
    serves a different purpose for Flask app validation.

    Args:
        app (Flask): Current Flask application instance
        config_obj (type, optional): Configuration class to validate. If None, uses app.config.__class__

    Returns:
        bool: True if configuration is valid, False otherwise
    """
    try:
        # If no config_obj provided, get it from the app
        if config_obj is None:
            config_obj = app.config.__class__

        # Simple validation: ensure MongoDB host exists
        mongo_cfg = getattr(config_obj, "MONGODB_SETTINGS", {})
        if not mongo_cfg.get("host"):
            raise ValueError("MONGODB_SETTINGS.host is missing")

        # Validate production-specific requirements
        if config_obj is ProductionConfig:
            if not getattr(config_obj, "SESSION_COOKIE_SECURE", True):
                raise ValueError("Production config must have SESSION_COOKIE_SECURE=True")

            # Ensure SECRET_KEY is set and strong in production
            secret_key = os.environ.get('SECRET_KEY', '')
            weak_keys = [
                'change-me-in-production',
                'dev-secret-key-change-in-production',
                'changeme',
                'secret',
                'password',
                ''
            ]
            if not secret_key or secret_key in weak_keys or secret_key.startswith('dev-'):
                raise ValueError(
                    "SECRET_KEY must be set to a strong random value in production. "
                    f"Generate with: python -c 'import secrets; print(secrets.token_urlsafe(64))'"
                )

            # Ensure SECRET_KEY has minimum length (64 characters minimum)
            if len(secret_key) < 64:
                raise ValueError(
                    f"SECRET_KEY must be at least 64 characters (current: {len(secret_key)}). "
                    f"Generate with: python -c 'import secrets; print(secrets.token_urlsafe(64))'"
                )

            # Validate JWT_SECRET_KEY if used
            jwt_secret = os.environ.get('JWT_SECRET_KEY', '')
            jwt_weak_keys = ['change-me-jwt', 'changeme', 'secret', '']
            if jwt_secret and (jwt_secret in jwt_weak_keys or len(jwt_secret) < 64):
                raise ValueError(
                    "JWT_SECRET_KEY must be a strong random value (64+ chars) in production. "
                    f"Generate with: python -c 'import secrets; print(secrets.token_urlsafe(64))'"
                )

        return True
    except Exception as e:
        import logging
        logging.getLogger("app.config").error(f"Config validation failed: {e}")
        return False
