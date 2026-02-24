"""
Base Configuration

Base configuration class with common settings for all environments.
Environment-specific configurations should inherit from this class.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class BaseConfig:
    """
    Base configuration with common settings
    
    All configuration classes should inherit from this base class.
    """
    
    # Flask Core Settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    TESTING = False
    
    # MongoDB Configuration
    MONGODB_HOST = os.getenv('MONGODB_HOST', 'localhost')
    MONGODB_PORT = int(os.getenv('MONGODB_PORT', 27017))
    MONGODB_DB = os.getenv('MONGODB_DB')
    MONGODB_USERNAME = os.getenv('MONGODB_USERNAME')
    MONGODB_PASSWORD = os.getenv('MONGODB_PASSWORD')
    MONGODB_AUTH_SOURCE = os.getenv('MONGODB_AUTH_SOURCE', 'admin')
    
    # Redis Configuration (optional)
    REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
    REDIS_DB = int(os.getenv('REDIS_DB', 0))
    
    # Server Configuration
    PORT = int(os.getenv('PORT', 5000))
    HOST = os.getenv('HOST', '0.0.0.0')
    
    # Session Configuration
    SESSION_COOKIE_NAME = 'session'
    SESSION_COOKIE_SECURE = True  # Set to False in development
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 3600  # 1 hour in seconds
    
    # CORS Configuration
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
    
    # File Upload Configuration
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads')
    ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx'}
    
    # Pagination Defaults
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100
    
    # API Rate Limiting
    RATELIMIT_ENABLED = True
    RATELIMIT_STORAGE_URL = f"redis://{os.getenv('REDIS_HOST', 'localhost')}:{os.getenv('REDIS_PORT', 6379)}"
    RATELIMIT_DEFAULT = "100 per hour"
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Google OAuth Configuration (optional)
    GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
    GOOGLE_REDIRECT_URI = os.getenv('GOOGLE_REDIRECT_URI')
    
    # API Keys (add as needed)
    ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
    
    @classmethod
    def init_app(cls, app):
        """
        Initialize application with configuration
        
        Override this method in environment-specific configs
        to add additional initialization logic.
        
        Args:
            app: Flask application instance
        """
        pass
    
    @classmethod
    def validate(cls):
        """
        Validate required configuration values
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check required settings
        if not cls.SECRET_KEY or cls.SECRET_KEY == 'dev-secret-key-change-in-production':
            if not cls.DEBUG:
                errors.append("SECRET_KEY must be set in production")
        
        if not cls.MONGODB_DB:
            errors.append("MONGODB_DB must be set")
        
        # Validate MongoDB connection details
        if not cls.MONGODB_HOST:
            errors.append("MONGODB_HOST must be set")
        
        return len(errors) == 0, errors


class DevelopmentConfig(BaseConfig):
    """Development configuration"""
    
    DEBUG = True
    TESTING = False
    SESSION_COOKIE_SECURE = False
    
    @classmethod
    def init_app(cls, app):
        """Initialize development-specific settings"""
        super().init_app(app)
        app.logger.info("Running in DEVELOPMENT mode")


class ProductionConfig(BaseConfig):
    """Production configuration"""
    
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    
    @classmethod
    def init_app(cls, app):
        """Initialize production-specific settings"""
        super().init_app(app)
        
        # Validate configuration
        is_valid, errors = cls.validate()
        if not is_valid:
            for error in errors:
                app.logger.error(f"Configuration error: {error}")
            raise ValueError("Invalid production configuration")
        
        app.logger.info("Running in PRODUCTION mode")


class TestingConfig(BaseConfig):
    """Testing configuration"""
    
    DEBUG = True
    TESTING = True
    MONGODB_DB = 'test_database'
    
    @classmethod
    def init_app(cls, app):
        """Initialize testing-specific settings"""
        super().init_app(app)
        app.logger.info("Running in TESTING mode")


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
