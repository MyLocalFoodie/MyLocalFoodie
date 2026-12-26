"""
MongoDB Configuration and Initialization

Provides MongoDB connection setup and configuration using MongoEngine.
"""

from mongoengine import connect, disconnect
from pymongo.errors import ServerSelectionTimeoutError, ConnectionFailure
from flask import Flask
import logging

logger = logging.getLogger(__name__)


def init_mongodb(app: Flask):
    """
    Initialize MongoDB connection with MongoEngine
    
    Args:
        app: Flask application instance
        
    Returns:
        MongoDB connection object
        
    Raises:
        ConnectionFailure: If MongoDB connection fails
    """
    try:
        # Build MongoDB connection settings from app config
        mongodb_settings = {
            'host': app.config.get('MONGODB_HOST', 'localhost'),
            'port': app.config.get('MONGODB_PORT', 27017),
            'db': app.config.get('MONGODB_DB'),
            'username': app.config.get('MONGODB_USERNAME'),
            'password': app.config.get('MONGODB_PASSWORD'),
            'authentication_source': app.config.get('MONGODB_AUTH_SOURCE', 'admin'),
            'connect': True,
            'maxPoolSize': 50,
            'minPoolSize': 10,
            'serverSelectionTimeoutMS': 5000,
            'connectTimeoutMS': 10000,
            'socketTimeoutMS': 10000
        }
        
        # Remove None values
        mongodb_settings = {k: v for k, v in mongodb_settings.items() if v is not None}
        
        # Connect to MongoDB
        connection = connect(**mongodb_settings)
        
        logger.info(
            f"MongoDB connected successfully to database: {mongodb_settings['db']}"
        )
        
        # Test connection
        connection.admin.command('ping')
        logger.info("MongoDB connection verified")
        
        return connection
        
    except ServerSelectionTimeoutError as e:
        error_msg = f"MongoDB server selection timeout: {str(e)}"
        logger.error(error_msg)
        raise ConnectionFailure(error_msg)
        
    except ConnectionFailure as e:
        error_msg = f"MongoDB connection failed: {str(e)}"
        logger.error(error_msg)
        raise
        
    except Exception as e:
        error_msg = f"Unexpected error connecting to MongoDB: {str(e)}"
        logger.error(error_msg)
        raise ConnectionFailure(error_msg)


def disconnect_mongodb():
    """
    Safely disconnect from MongoDB
    
    This function should be called when shutting down the application.
    """
    try:
        disconnect()
        logger.info("MongoDB disconnected successfully")
    except Exception as e:
        logger.error(f"Error disconnecting from MongoDB: {str(e)}")


def get_database_info(app: Flask):
    """
    Get information about the MongoDB database
    
    Args:
        app: Flask application instance
        
    Returns:
        Dictionary with database information
    """
    try:
        from flask import current_app
        db = current_app.extensions.get('mongoengine', {}).get('db')
        
        if not db:
            return {'error': 'MongoDB not connected'}
        
        stats = db.command('dbstats')
        
        return {
            'database': db.name,
            'collections': stats.get('collections', 0),
            'objects': stats.get('objects', 0),
            'dataSize': stats.get('dataSize', 0),
            'storageSize': stats.get('storageSize', 0),
            'indexes': stats.get('indexes', 0)
        }
        
    except Exception as e:
        logger.error(f"Error getting database info: {str(e)}")
        return {'error': str(e)}
