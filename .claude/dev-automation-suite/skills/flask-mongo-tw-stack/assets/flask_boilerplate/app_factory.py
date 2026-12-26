"""
Flask Application Factory

This file provides the create_app() factory function for initializing
a Flask application with all necessary extensions and configurations.
"""

from flask import Flask
from dotenv import load_dotenv
import logging
import os

# Load environment variables
load_dotenv()


def create_app(config_name='default'):
    """
    Create and configure Flask application
    
    Args:
        config_name: Configuration name (default, development, production)
        
    Returns:
        Configured Flask application instance
    """
    app = Flask(__name__)
    
    # Configure application
    configure_app(app, config_name)
    
    # Initialize extensions
    init_extensions(app)
    
    # Register blueprints
    register_blueprints(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    # Setup logging
    setup_logging(app)
    
    return app


def configure_app(app, config_name):
    """Load application configuration"""
    from app.config.base_config import BaseConfig
    
    # Load base configuration
    app.config.from_object(BaseConfig)
    
    # Environment-specific configuration
    if config_name == 'development':
        app.config['DEBUG'] = True
    elif config_name == 'production':
        app.config['DEBUG'] = False
    
    app.logger.info(f'Application configured for: {config_name}')


def init_extensions(app):
    """Initialize Flask extensions"""
    
    # Initialize MongoDB
    from app.config.mongo.mongoDB_config import init_mongodb
    init_mongodb(app)
    app.logger.info('MongoDB initialized')
    
    # Initialize other extensions as needed
    # Example: init_redis(app), init_celery(app), etc.


def register_blueprints(app):
    """Register all application blueprints"""
    
    # Import blueprint registry
    from app.registries.blueprint.blueprint_registry import BlueprintRegistry
    
    # Import all feature modules to trigger registration
    # This ensures all blueprints are registered before init_app is called
    import_all_features(app)
    
    # Initialize all blueprints with app
    BlueprintRegistry.init_app(app)
    
    app.logger.info(f'Registered {len(BlueprintRegistry.list_all())} blueprints')


def import_all_features(app):
    """
    Dynamically import all feature modules
    
    This function walks through the api/v1 directory and imports
    all feature modules, which triggers their blueprint registration.
    """
    import importlib
    from pathlib import Path
    
    api_path = Path(app.root_path) / 'api' / 'v1'
    
    if not api_path.exists():
        app.logger.warning('API directory not found')
        return
    
    for feature_dir in api_path.iterdir():
        if feature_dir.is_dir() and not feature_dir.name.startswith('_'):
            try:
                module_name = f'app.api.v1.{feature_dir.name}'
                importlib.import_module(module_name)
                app.logger.debug(f'Imported feature: {feature_dir.name}')
            except ImportError as e:
                app.logger.error(f'Failed to import {feature_dir.name}: {str(e)}')


def register_error_handlers(app):
    """Register error handlers for common HTTP errors"""
    from flask import jsonify
    
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({
            'success': False,
            'error': 'Bad request',
            'message': str(e)
        }), 400
    
    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({
            'success': False,
            'error': 'Unauthorized',
            'message': 'Authentication required'
        }), 401
    
    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({
            'success': False,
            'error': 'Forbidden',
            'message': 'Insufficient permissions'
        }), 403
    
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({
            'success': False,
            'error': 'Not found',
            'message': 'Resource not found'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(e):
        app.logger.error(f'Internal error: {str(e)}')
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': 'An unexpected error occurred'
        }), 500


def setup_logging(app):
    """Configure application logging"""
    
    if not app.debug:
        # Production logging
        handler = logging.StreamHandler()
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)
    else:
        # Development logging
        app.logger.setLevel(logging.DEBUG)
    
    app.logger.info('Logging configured')
