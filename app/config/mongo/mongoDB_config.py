# ============================================================================
#                        app/config/mongo/mongoDB_config.py
#           MongoDB configuration and connection management for MyCookBook.
# ============================================================================

import os
import logging
from typing import Optional, Dict, Any
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import (
    ConnectionFailure,
    ServerSelectionTimeoutError,
    OperationFailure
)
from pymongo.database import Database
from flask import Flask

# Optional async support (motor has compatibility issues with newer pymongo)
try:
    from motor.motor_asyncio import AsyncIOMotorClient
    HAS_MOTOR = True
except ImportError:
    AsyncIOMotorClient = None  # type: ignore
    HAS_MOTOR = False

# ----------------------------------------------------------------------------
# Registry metadata (auto-discovery by app/registries/config/config_registry.py)
# ----------------------------------------------------------------------------
CONFIG_NAMESPACE = "db.mongo"         # Registry key namespace
CONFIG_PRIORITY = 110                 # Merge priority (higher overrides lower)
CONFIG_VERSION = "1.0.0"

# Static config payload the registry can mount into app.config["FEATURE_CONFIGS"]
CONFIGS: Dict[str, Any] = {
    "settings": {
        "required_env": ["MONGODB_URI", "MONGODB_DBNAME"],
        "pool_defaults": {
            "MONGODB_MAX_POOL_SIZE": 50,
            "MONGODB_MIN_POOL_SIZE": 10,
            "MONGODB_SERVER_SELECTION_TIMEOUT_MS": 5000,
        },
        "collections": [
            "users",
            "auth_audit_log",
            "auth_lockouts",
            "global_recipes",
            "user_recipes",
            "venue_recipes",
            "products",
            "tags",
            "allergens",
            "user_notes",
        ],
        "enabled": True
    }
}

def validate_config(merged: Dict[str, Any]) -> None:
    """
    Registry validator (soft). Raises ValueError on missing critical env vars.
    Registry logs the error and can choose to continue in non-strict mode.
    """
    cfg = merged.get(f"{CONFIG_NAMESPACE}.settings") or {}
    if not cfg.get("enabled", True):
        return
    missing = [k for k in cfg.get("required_env", []) if not os.getenv(k)]
    if missing:
        raise ValueError(f"Missing MongoDB environment variables: {', '.join(missing)}")

def register_config(app: Flask, registry) -> None:
    """
    Optional hook invoked by the config registry after import. Registers an index
    document for convenient lookups and introspection.
    """
    registry.register_dict(
        key=f"{CONFIG_NAMESPACE}.index",
        mapping={
            "namespace": CONFIG_NAMESPACE,
            "version": CONFIG_VERSION,
            "module": __name__,
            "collections": CONFIGS["settings"]["collections"],
        },
        priority=CONFIG_PRIORITY,
    )
# ----------------------------------------------------------------------------

# Configure logging
logger = logging.getLogger(__name__)

# Global MongoDB client instances
_mongo_client: Optional[MongoClient] = None
_async_mongo_client: Optional[AsyncIOMotorClient] = None


def get_mongo_client(
    uri: Optional[str] = None,
    db_name: Optional[str] = None,
    timeout_ms: int = 5000,
    max_pool_size: int = 50,
    min_pool_size: int = 10
) -> MongoClient:
    """
    Get or create MongoDB client with connection pooling.
    
    Uses singleton pattern to reuse existing connection if parameters match.
    
    Args:
        uri: MongoDB connection URI (e.g., 'mongodb://localhost:27017/')
        db_name: Database name
        timeout_ms: Server selection timeout in milliseconds
        max_pool_size: Maximum connections in the pool
        min_pool_size: Minimum connections in the pool
    
    Returns:
        MongoClient instance configured with connection pooling
        
    Raises:
        ConnectionFailure: If unable to connect to MongoDB server
        ValueError: If required parameters are missing
    """
    global _mongo_client
    
    # Get default values from environment if not provided
    if uri is None:
        uri = os.environ.get('MONGODB_URI')

    if db_name is None:
        db_name = os.environ.get('MONGODB_DBNAME', 'mycookbook')

    # Validate required parameters
    if not uri:
        raise ValueError("MongoDB URI must be provided or set in MONGODB_URI environment variable")
    
    # Create new client if none exists
    if _mongo_client is None:
        try:
            logger.info(f"Creating MongoDB client for database: {db_name}")
            
            _mongo_client = MongoClient(
                uri,
                serverSelectionTimeoutMS=timeout_ms,
                maxPoolSize=max_pool_size,
                minPoolSize=min_pool_size,
                connectTimeoutMS=timeout_ms,
                socketTimeoutMS=timeout_ms,
                retryWrites=True,
                retryReads=True,
                # Additional production settings
                w='majority',  # Write concern for durability
                journal=True,  # Wait for journal commit
            )
            
            # Test the connection
            _mongo_client.admin.command('ping')
            logger.info(f"✓ Successfully connected to MongoDB database: {db_name}")
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB database {db_name}: {e}")
            _mongo_client = None
            raise ConnectionFailure(f"Could not connect to MongoDB: {e}")
        except Exception as e:
            logger.error(f"Unexpected error connecting to MongoDB: {e}")
            _mongo_client = None
            raise
    
    return _mongo_client


def get_database(
    client: Optional[MongoClient] = None,
    db_name: Optional[str] = None
) -> Database:
    """
    Get database instance from MongoDB client.
    
    Args:
        client: MongoClient instance (creates new one if None)
        db_name: Name of the database
    
    Returns:
        Database instance
        
    Raises:
        ValueError: If db_name not provided and not in environment
    """
    if client is None:
        client = get_mongo_client()
    
    if db_name is None:
        db_name = os.environ.get('MONGODB_DBNAME', 'mycookbook')
    
    if not db_name:
        raise ValueError("Database name must be provided or set in MONGODB_DBNAME environment variable")
    
    logger.debug(f"Getting database: {db_name}")
    return client[db_name]


def check_connection(client: Optional[MongoClient] = None) -> bool:
    """
    Check if MongoDB connection is alive.
    
    Args:
        client: MongoClient instance to check (uses global if None)
    
    Returns:
        True if connection is alive, False otherwise
    """
    if client is None:
        client = _mongo_client
    
    if client is None:
        return False
    
    try:
        client.admin.command('ping')
        return True
    except Exception as e:
        logger.warning(f"MongoDB connection check failed: {e}")
        return False


def close_connection(client: Optional[MongoClient] = None) -> None:
    """
    Close MongoDB connection and cleanup resources.
    
    CRITICAL FIX: This properly closes connections to prevent resource leaks.
    
    Args:
        client: MongoClient instance to close (closes global if None)
    """
    global _mongo_client
    
    if client is None:
        client = _mongo_client
    
    if client is not None:
        try:
            client.close()
            logger.info("MongoDB connection closed successfully")
            
            # Clear global reference if closing global client
            if client is _mongo_client:
                _mongo_client = None
                
        except Exception as e:
            logger.error(f"Error closing MongoDB connection: {e}")


def initialize_collections(db: Database) -> None:
    """
    Initialize database collections with proper configuration.
    
    Creates collections if they don't exist and sets up any required
    collection-level configuration.
    
    Args:
        db: Database instance
        
    Note:
        This function is idempotent - safe to call multiple times.
    """
    try:
        # Get existing collection names
        existing = set(db.list_collection_names())
        
        # Define required collections
        required_collections = [
            'users',
            'auth_audit_log',
            'auth_lockouts',
            'global_recipes',
            'user_recipes',
            'venue_recipes',
            'products',
            'tags',
            'allergens',
            'user_notes'
        ]
        
        # Create missing collections
        for collection_name in required_collections:
            if collection_name not in existing:
                db.create_collection(collection_name)
                logger.info(f"Created collection: {collection_name}")
        
        logger.info("✓ All required collections initialized")
        
    except Exception as e:
        logger.error(f"Error initializing collections: {e}")
        raise


def cleanup_legacy_indexes(db: Database) -> None:
    """
    Clean up legacy or conflicting indexes that have been replaced.

    This function removes old indexes that conflict with new schema designs,
    particularly the allergen_name index which conflicts with the MongoEngine
    model's partial index on ingredient_key.

    Args:
        db: Database instance

    Note:
        Safe to call multiple times - will silently skip if index doesn't exist.
    """
    try:
        allergens_collection = db['allergens']

        # Try to drop the legacy allergen_name unique index
        # This index causes E11000 errors with null values
        try:
            allergens_collection.drop_index('allergen_name_1')
            logger.info("Dropped legacy allergen_name index")
        except OperationFailure as e:
            # Index might not exist - that's fine
            if 'index not found' in str(e).lower():
                logger.debug("Legacy allergen_name index already removed")
            else:
                logger.warning(f"Could not drop allergen_name index: {e}")

    except Exception as e:
        logger.warning(f"Error during legacy index cleanup: {e}")


def create_indexes(db: Database) -> None:
    """
    Create database indexes for optimal query performance.

    Creates indexes for:
    - User authentication and audit
    - Recipe searches (text search indexes)
    - Product searches
    - Tag lookups

    Args:
        db: Database instance

    Note:
        This function is idempotent - safe to call multiple times.
        MongoDB will skip index creation if it already exists.
    """
    try:
        # First, clean up any legacy indexes that conflict with new schema
        cleanup_legacy_indexes(db)

        logger.info("Creating database indexes...")

        # Expire old sign-in attempts (imported here to avoid a circular import)
        from app.utils.auth.login_lockout import ensure_indexes
        ensure_indexes(db)
        
        # User authentication indexes
        db["business_users"].create_index("recovery_digest", sparse=True)
        users_collection = db['users']
        users_collection.create_index([('payroll_id', ASCENDING)], unique=True)
        users_collection.create_index([('email', ASCENDING)], unique=True)
        users_collection.create_index([('username', ASCENDING)], unique=True)
        logger.info("Created indexes for users collection")
        
        # Authentication audit collections
        auth_audit_collection = db['auth_audit_log']
        auth_audit_collection.create_index([('payroll_id', ASCENDING)])
        auth_audit_collection.create_index([('timestamp', DESCENDING)])
        
        auth_lockouts_collection = db['auth_lockouts']
        auth_lockouts_collection.create_index([('payroll_id', ASCENDING)], unique=True)
        logger.info("Created indexes for authentication audit collections")
        
        # Recipe Collections - TEXT SEARCH INDEXES
        # These are critical for the _filters() function security fix
        db['global_recipes'].create_index([
            ('title', 'text'),
            ('tags', 'text'),
            ('category', 'text')
        ], name='recipe_text_search', default_language='english')
        db['global_recipes'].create_index([('created_at', DESCENDING)])
        db['global_recipes'].create_index([('tags', ASCENDING)])
        
        db['user_recipes'].create_index([
            ('title', 'text'),
            ('tags', 'text'),
            ('category', 'text')
        ], name='recipe_text_search', default_language='english')
        db['user_recipes'].create_index([('user_id', ASCENDING)])
        db['user_recipes'].create_index([('created_at', DESCENDING)])
        
        db['venue_recipes'].create_index([
            ('title', 'text'),
            ('tags', 'text'),
            ('category', 'text')
        ], name='recipe_text_search', default_language='english')
        db['venue_recipes'].create_index([('venue_id', ASCENDING)])
        db['venue_recipes'].create_index([('created_at', DESCENDING)])
        
        # Tag owns uniqueness by (name, type). Leave existing name-only indexes intact.
        db['products'].create_index([('product_name', ASCENDING)])
        db['products'].create_index([('category', ASCENDING)])
        # Allergen indexes are managed by the Allergen MongoEngine model
        # (see app/models/allergens/allergens_models.py for partial index on ingredient_key)
        db['user_notes'].create_index([('user_id', ASCENDING)])
        db['user_notes'].create_index([('created_at', DESCENDING)])
        
        logger.info("✓ Created all indexes including text search indexes")
        
    except OperationFailure as e:
        logger.error(f"Failed to create indexes (operation failure): {e}")
        raise
    except Exception as e:
        logger.error(f"Failed to create indexes: {e}")
        raise


class MongoDBManager:
    """
    MongoDB connection manager for Flask application context.
    
    PRODUCTION-READY: Provides context-aware MongoDB connection management with
    automatic cleanup, connection pooling, and comprehensive error handling.
    
    Features:
    - Automatic connection initialization from Flask config
    - Connection health monitoring
    - Proper resource cleanup on teardown
    - Context manager support
    - Production-ready error handling
    
    Example usage:
        app = Flask(__name__)
        mongo_manager = MongoDBManager(app)
        
        # Access database
        db = mongo_manager.db
        users = db['users'].find()
        
    Context manager usage:
        with MongoDBManager(app) as mongo:
            users = mongo.db['users'].find()
    """

    def __init__(self, app: Optional[Flask] = None) -> None:
        """
        Initialize MongoDB manager.

        Args:
            app: Flask application instance (optional)
        """
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None
        self._app: Optional[Flask] = None

        if app is not None:
            self.init_app(app)

    def init_app(self, app: Flask) -> None:
        """
        Initialize MongoDB with Flask app context.
        
        Sets up:
        - MongoDB connection from app config
        - Database instance
        - Collections and indexes
        - Teardown handler for cleanup

        Args:
            app: Flask application instance
        """
        self._app = app
        
        # Get configuration from app
        uri = app.config.get('MONGO_URI') or app.config.get('MONGODB_URI')
        db_name = app.config.get('MONGO_DBNAME') or app.config.get('MONGODB_DBNAME')
        
        # Get connection pool settings
        max_pool_size = app.config.get('MONGODB_MAX_POOL_SIZE', 50)
        min_pool_size = app.config.get('MONGODB_MIN_POOL_SIZE', 10)
        timeout_ms = app.config.get('MONGODB_SERVER_SELECTION_TIMEOUT_MS', 5000)

        # Create client
        self.client = get_mongo_client(
            uri=uri,
            db_name=db_name,
            max_pool_size=max_pool_size,
            min_pool_size=min_pool_size,
            timeout_ms=timeout_ms
        )
        self.db = get_database(client=self.client, db_name=db_name)

        # Initialize collections and indexes
        try:
            initialize_collections(self.db)
            create_indexes(self.db)
        except Exception as e:
            logger.error(f"Failed to initialize MongoDB: {e}")
            # Don't raise in production - allow app to start
            if app.config.get('BLUEPRINT_STRICT_MODE'):
                raise

        # Store in app context for easy access
        app.mongo = self
        app.extensions = getattr(app, 'extensions', {})
        app.extensions['mongodb'] = self

        # Register teardown handler
        app.teardown_appcontext(self._teardown)

        logger.info("✓ MongoDB manager initialized with Flask app")

    def _teardown(self, exception: Optional[Exception] = None) -> None:
        """
        Teardown handler for Flask app context.

        PERFORMANCE FIX: Connection pool persists across requests for optimal performance.
        Connections are only closed on application shutdown (via self.close()).

        This ensures:
        - Connection pool is reused across requests (CRITICAL for performance)
        - No connection overhead per request
        - Proper resource management on app shutdown
        - Exception logging for debugging

        Args:
            exception: Exception that occurred during request (if any)
        """
        # Log exceptions for debugging (but don't close connections)
        if exception is not None:
            logger.warning(f"Request ended with exception: {exception}")

        # PERFORMANCE FIX: DO NOT close global connection pool here!
        # The connection pool is designed to persist across multiple requests.
        # Closing it on every request defeats the purpose of pooling and causes
        # significant performance degradation (50-100ms overhead per request).
        #
        # Connections will be properly closed when:
        # 1. Application shutdown via self.close()
        # 2. Explicit close_connection() call
        # 3. Process termination (MongoDB driver handles cleanup)
        #
        # The original implementation incorrectly closed connections here,
        # causing connection storms and 10x performance degradation under load.
    
    def close(self) -> None:
        """
        Explicitly close MongoDB connection.
        
        Call this when shutting down the application.
        """
        if self.client is not None:
            close_connection(self.client)
            self.client = None
            self.db = None
            logger.info("MongoDB manager connection closed")
    
    def health_check(self) -> dict:
        """
        Perform health check on MongoDB connection.
        
        Returns:
            Dictionary with health status and details
        """
        if self.client is None:
            return {
                'status': 'unhealthy',
                'connected': False,
                'error': 'No client initialized'
            }
        
        try:
            # Ping the database
            self.client.admin.command('ping')
            
            # Get server info
            server_info = self.client.server_info()
            
            return {
                'status': 'healthy',
                'connected': True,
                'version': server_info.get('version', 'unknown'),
                'database': self.db.name if self.db else 'unknown'
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'connected': False,
                'error': str(e)
            }
    
    def __enter__(self) -> 'MongoDBManager':
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        # Don't close connection in context manager exit
        # Connection should persist across multiple contexts
        pass


# Convenience function for health check endpoint
def mongodb_health_check(app: Flask) -> dict:
    """
    Convenience function for health check endpoints.
    
    Args:
        app: Flask application instance
    
    Returns:
        Health check status dictionary
    """
    if hasattr(app, 'mongo') and app.mongo:
        return app.mongo.health_check()
    
    return {
        'status': 'unhealthy',
        'connected': False,
        'error': 'MongoDB manager not initialized'
    }


__all__ = [
    "CONFIG_NAMESPACE",
    "CONFIG_PRIORITY",
    "CONFIG_VERSION",
    "CONFIGS",
    "validate_config",
    "register_config",
    "get_mongo_client",
    "get_database",
    "check_connection",
    "close_connection",
    "initialize_collections",
    "cleanup_legacy_indexes",
    "create_indexes",
    "MongoDBManager",
    "mongodb_health_check",
]
