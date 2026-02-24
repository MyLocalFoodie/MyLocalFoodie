"""
Blueprint Registry

Centralized registry for managing Flask blueprints.
Provides discovery, registration, and initialization of all application blueprints.
"""

from flask import Flask
import logging

logger = logging.getLogger(__name__)


class BlueprintRegistry:
    """
    Central registry for all Flask blueprints
    
    This registry pattern enables:
    - Centralized blueprint management
    - Dynamic blueprint loading
    - Loose coupling between components
    - Easy testing and mocking
    """
    
    _blueprints = {}
    _initialized = False
    
    @classmethod
    def register(cls, name: str, blueprint):
        """
        Register a blueprint with the registry
        
        Args:
            name: Unique identifier for the blueprint
            blueprint: Flask Blueprint instance
            
        Raises:
            ValueError: If blueprint name is already registered
        """
        if name in cls._blueprints:
            raise ValueError(
                f"Blueprint '{name}' is already registered. "
                f"Use a unique name for each blueprint."
            )
        
        cls._blueprints[name] = blueprint
        logger.debug(f"Blueprint registered: {name}")
    
    @classmethod
    def init_app(cls, app: Flask):
        """
        Register all blueprints with Flask application
        
        This method should be called once during application initialization.
        
        Args:
            app: Flask application instance
        """
        if cls._initialized:
            logger.warning("Blueprints already initialized")
            return
        
        registered_count = 0
        
        for name, blueprint in cls._blueprints.items():
            try:
                app.register_blueprint(blueprint)
                logger.info(f"Registered blueprint: {name} at {blueprint.url_prefix}")
                registered_count += 1
            except Exception as e:
                logger.error(f"Failed to register blueprint '{name}': {str(e)}")
        
        cls._initialized = True
        logger.info(f"Initialized {registered_count} blueprints")
    
    @classmethod
    def get(cls, name: str):
        """
        Get blueprint by name
        
        Args:
            name: Blueprint name
            
        Returns:
            Blueprint instance or None if not found
        """
        return cls._blueprints.get(name)
    
    @classmethod
    def list_all(cls):
        """
        List all registered blueprint names
        
        Returns:
            List of blueprint names
        """
        return list(cls._blueprints.keys())
    
    @classmethod
    def unregister(cls, name: str):
        """
        Unregister a blueprint
        
        Useful for testing or dynamic blueprint management.
        
        Args:
            name: Blueprint name to unregister
            
        Returns:
            True if unregistered, False if not found
        """
        if name in cls._blueprints:
            del cls._blueprints[name]
            logger.debug(f"Blueprint unregistered: {name}")
            return True
        return False
    
    @classmethod
    def clear(cls):
        """
        Clear all registered blueprints
        
        Warning: This should only be used in testing environments.
        """
        cls._blueprints = {}
        cls._initialized = False
        logger.debug("All blueprints cleared from registry")
    
    @classmethod
    def get_info(cls):
        """
        Get information about all registered blueprints
        
        Returns:
            Dictionary with blueprint information
        """
        info = {
            'total': len(cls._blueprints),
            'initialized': cls._initialized,
            'blueprints': []
        }
        
        for name, blueprint in cls._blueprints.items():
            info['blueprints'].append({
                'name': name,
                'url_prefix': blueprint.url_prefix,
                'import_name': blueprint.import_name
            })
        
        return info
