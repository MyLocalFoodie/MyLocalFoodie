# ============================================================================
#                           app/__init__.py
#                   Flask Application Factory Pattern
# ============================================================================
# NOTE: Preserves all existing behavior while aligning with registry modules,
#       fixes API blueprint discovery (features/feature/maestro nesting),
#       ensures tags_search and personas URL prefixes,
#       and guarantees navigation routes are mounted at "/".
#       Adds a safe url_for helper to avoid BuildError on legacy endpoints.
#       NOW ALSO: attaches and autoloads Personas Registry for chatbot personas.
# ============================================================================

import os
import logging
from flask import Flask
from typing import Optional

logger = logging.getLogger(__name__)

# Resolve project root (directory that contains /app, /templates, /static)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
TEMPLATES_DIR = os.path.join(PROJECT_ROOT, "templates")
STATIC_DIR = os.path.join(PROJECT_ROOT, "static")


def _verify_paths() -> None:
    """Log helpful warnings if expected template/static paths are missing."""
    if not os.path.isdir(TEMPLATES_DIR):
        logger.warning(f"Templates directory not found at: {TEMPLATES_DIR}")
    if not os.path.isdir(STATIC_DIR):
        logger.warning(f"Static directory not found at: {STATIC_DIR}")
    else:
        # Optional: sanity check common subdirs (non-fatal if missing)
        for sub in ("js", "css", "img"):
            path = os.path.join(STATIC_DIR, sub)
            if not os.path.isdir(path):
                logger.info(f"Static subdir optional/missing (ok): {path}")


def create_app(config_name: Optional[str] = None) -> Flask:
    """
    Create and configure the Flask application using the factory pattern.
    Args:
        config_name: Configuration environment name ('development', 'testing', 'production')
                    If None, reads from FLASK_ENV environment variable.
    Returns:
        Configured Flask application instance
    """
    # Ensure paths are as expected before app construction (for logging only)
    _verify_paths()

    # Create Flask app instance (explicitly map root-level templates & static)
    app = Flask(
        __name__,
        template_folder=TEMPLATES_DIR,   # root-level /templates
        static_folder=STATIC_DIR,        # root-level /static (js, css, img)
        static_url_path="/static",
    )

    # Determine config environment
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    # Load configuration
    from app.config.base_config import get_config
    config_class = get_config(config_name)
    app.config.from_object(config_class)

    logger.info(f"Loading application with config: {config_class.__name__}")
    logger.info(f"Templates mapped to: {os.path.abspath(app.template_folder)}")
    logger.info(f"Static mapped to:    {os.path.abspath(app.static_folder)} (url: {app.static_url_path})")
    try:
        # Show Jinja2 loader search path for easier diagnostics
        searchpath = getattr(app.jinja_loader, "searchpath", [])
        logger.info(f"Jinja search path:  {searchpath}")
    except Exception as _e:  # non-fatal
        logger.debug(f"Could not read Jinja search path: {_e}")

    # Initialize extensions dictionary
    if not hasattr(app, 'extensions'):
        app.extensions = {}

    # Initialize MongoDB
    try:
        from app.config.mongo.mongoDB_config import MongoDBManager
        mongo_manager = MongoDBManager()
        mongo_manager.init_app(app)
        logger.info("MongoDB initialized successfully")

        # Initialize MongoEngine connection (required for Document models)
        try:
            import mongoengine

            # Get connection details from app config
            mongo_uri = app.config.get('MONGO_URI') or app.config.get('MONGODB_URI')
            mongo_db = app.config.get('MONGO_DBNAME') or app.config.get('MONGODB_DBNAME')

            # Connect MongoEngine using same credentials as PyMongo
            mongoengine.connect(
                db=mongo_db,
                host=mongo_uri,
                alias='default',
                connect=False,  # Lazy connection matching PyMongo behavior
                maxPoolSize=app.config.get('MONGODB_MAX_POOL_SIZE', 50),
                minPoolSize=app.config.get('MONGODB_MIN_POOL_SIZE', 10),
                serverSelectionTimeoutMS=app.config.get('MONGODB_SERVER_SELECTION_TIMEOUT_MS', 5000)
            )
            logger.info("MongoEngine initialized successfully")

   
      # ---------------- ModelRegistry auto-attachment & model registration ----------------
            try:
                # Preferred, actual location of ModelRegistry helpers
                from app.registries.models.models_registry import attach_registry
            except ImportError as mr_import_err:
                # If this import fails, we log and skip cleanly (no shim module)
                logger.debug("ModelRegistry attach skipped (import failed): %s", mr_import_err)
            else:
                try:
                    # Attach the global ModelRegistry to the Flask app
                    attach_registry(app)

                    # Optionally auto-register models that expose a registrar
                    try:
                        from app.models import auto_register_models
                        auto_register_models(app)
                        logger.info("Models registered into ModelRegistry")
                    except Exception as reg_err:
                        logger.debug("Model auto-registration skipped/failed: %s", reg_err)
                except Exception as mr_err:
                    logger.debug("ModelRegistry attach skipped: %s", mr_err)
                    
        except Exception as me_error:
            logger.error(f"Failed to initialize MongoEngine: {str(me_error)}")
            if config_name == 'production':
                raise

    except ImportError as e:
        logger.warning(f"MongoDB module import failed (this may be due to missing system dependencies): {str(e)}")
        logger.warning("Continuing without MongoDB - some features will be unavailable")
    except Exception as e:
        logger.error(f"Failed to initialize MongoDB: {str(e)}")
        if config_name == 'production':
            raise

    # Initialize Redis & LangCache (optional)
    try:
        from app.config.redis_langcache.redis_langcache_config import init_app as init_redis
        init_redis(app)
        logger.info("Redis/LangCache initialized successfully")
    except Exception as e:
        logger.warning(f"Redis initialization failed (non-critical): {str(e)}")

    # Initialize Content Security Policy
    try:
        from app.utils.security.csp_utils import init_csp
        init_csp(app)
        logger.info("CSP initialized successfully")
    except Exception as e:
        logger.warning(f"CSP initialization failed: {str(e)}")

    # Initialize CSRF Protection (Flask-WTF)
    try:
        from flask_wtf.csrf import CSRFProtect
        csrf = CSRFProtect()
        csrf.init_app(app)
        app.extensions['csrf'] = csrf
        logger.info(f"CSRF Protection initialized (enabled: {app.config.get('WTF_CSRF_ENABLED', False)})")
    except ImportError as e:
        logger.warning(f"Flask-WTF not available - CSRF protection disabled: {str(e)}")
    except Exception as e:
        logger.warning(f"CSRF Protection initialization failed: {str(e)}")

    # Auto-load configuration registry
    try:
        from app.registries.config.config_registry import autoload_configs
        loaded_configs = autoload_configs(app)
        logger.info(f"Config registry loaded: {loaded_configs} modules")
    except Exception as e:
        logger.warning(f"Config registry loading failed: {str(e)}")

    # Auto-load services registry
    try:
        from app.registries.services.services_registry import autoload_services
        loaded_services = autoload_services(app)
        logger.info(f"Services registry loaded: {loaded_services} items")
    except Exception as e:
        logger.warning(f"Services registry loading failed: {str(e)}")

    # ---------------- Personas registry auto-attachment & discovery ----------------
    # New: attach and autoload chatbot personas definitions (YAML/MD under references/refrences/personas)
    try:
        from app.registries.personas import attach_personas_registry, autoload_personas
        personas_registry = attach_personas_registry(app)
        personas_loaded = autoload_personas(app)
        logger.info(f"Personas registry loaded: {personas_loaded} personas (registry={personas_registry})")
    except ImportError as e:
        logger.warning(f"Personas registry module not available (non-critical): {str(e)}")
    except Exception as e:
        logger.warning(f"Personas registry loading failed (non-critical): {str(e)}")

    # ---------------- API v1 blueprint auto-registration (registry-compliant) ----------------
    # Ensure URL prefixes mapping exists and set stable paths for known features
    app.config.setdefault("BLUEPRINT_URL_PREFIXES", {})
    app.config["BLUEPRINT_URL_PREFIXES"].setdefault("auth", "/auth")  # Auth routes at /auth
    app.config["BLUEPRINT_URL_PREFIXES"].setdefault("tags_search", "/api/v1/tags_search")
    # Prefer "/api/v1/personas" for Maestro Personas
    app.config["BLUEPRINT_URL_PREFIXES"].setdefault("personas", "/api/v1/personas")

    try:
        # Correct import path for your registry module
        from app.registries.blueprint.blueprint_registry import register_api_v1

        # **** IMPORTANT: call discovery ONCE with the canonical base package. ****
        # The registry performs bounded recursion, so nested packages (e.g., maestro.personas)
        # will still be discovered without re-invoking for sub-bases.
        registry = register_api_v1(app, base_package="app.api.v1.features")  # FIX: Use plural 'features' (correct directory name)

        # Final tally for logging (preserves your existing summary lines)
        total_registered = len(getattr(registry, "registered_blueprints", {}) or {})
        app.logger.info(f"Registered {total_registered} API blueprints via auto-discovery")

    except Exception as e:
        logger.error(f"API blueprint registration failed: {str(e)}")
        if config_name == 'production':
            raise

    # ---------------- Route blueprints auto-registration (UI routes) ----------------
    routes_registered = 0
    try:
        # Uses app/registries/routes/routes_registry.py (scans app.routes.*_routes)
        from app.registries.routes.routes_registry import autoload_routes
        routes_registered = autoload_routes(app)
        logger.info(f"Registered {routes_registered} route blueprints via auto-discovery")
    except Exception as e:
        logger.error(f"Route blueprint registration failed: {str(e)}")
        if config_name == 'production':
            raise

    # -------- Fallbacks to guarantee critical blueprints are mounted --------
    try:
        # 1) Ensure navigation/UI routes exist at root (fixes 404 /maestro-chat)
        if "navigation" not in app.blueprints:
            from app.routes.navigation.sidebar_routes import sidebar_bp
            app.register_blueprint(sidebar_bp)  # no prefix -> /home, /maestro-chat, ...
            logger.info("Fallback: registered 'navigation' blueprint at root '/'")
    except Exception as e:
        logger.error(f"Failed to register fallback navigation blueprint: {str(e)}")
        if config_name == 'production':
            raise

    try:
        # 2a) Ensure Maestro API blueprint is mounted if auto-registry didn't find it
        if "maestro" not in app.blueprints:
            from app.api.v1.features.maestro.bp import bp as maestro_bp
            app.register_blueprint(maestro_bp, url_prefix="/api/v1/maestro")
            logger.info("Fallback: registered 'maestro' blueprint at '/api/v1/maestro'")
    except Exception as e:
        logger.error(f"Failed to register fallback maestro blueprint: {str(e)}")
        if config_name == 'production':
            raise

    try:
        # 2b) Ensure Maestro Personas API is mounted if auto-registry didn't find it
        if "maestro_personas" not in app.blueprints:
            from app.api.v1.features.maestro.personas import maestro_personas_bp  # FIX: Use plural 'features' (correct directory name)
            # Use configured prefix or default to /api/v1/personas
            url_prefix = app.config["BLUEPRINT_URL_PREFIXES"].get("personas", "/api/v1/personas")
            app.register_blueprint(maestro_personas_bp, url_prefix=url_prefix)
            logger.info(f"Fallback: registered 'maestro_personas' blueprint at '{url_prefix}'")
    except Exception as e:
        logger.error(f"Failed to register fallback maestro_personas blueprint: {str(e)}")
        if config_name == 'production':
            raise

    try:
        # 3) Ensure Recipe Coster API is mounted even if feature auto-discovery partially fails
        if "feature_recipe_coster" not in app.blueprints:
            from app.api.v1.features.recipe_coster import get_blueprint as get_recipe_coster_blueprint
            app.register_blueprint(get_recipe_coster_blueprint())
            logger.info("Fallback: registered 'feature_recipe_coster' blueprint at '/api/v1/recipes/costing'")
    except Exception as e:
        logger.error(f"Failed to register fallback recipe_coster blueprint: {str(e)}")
        if config_name == 'production':
            raise

    try:
        # 3) Register ChatKit integration blueprint
        from app.api.v1.chatbot.chatkit import bp as chatkit_bp
        url_prefix = "/api/v1/chatbot/chatkit"
        app.register_blueprint(chatkit_bp, url_prefix=url_prefix)
        logger.info(f"Registered ChatKit blueprint at '{url_prefix}'")
    except Exception as e:
        logger.error(f"Failed to register ChatKit blueprint: {str(e)}")
        if config_name == 'production':
            raise

    # Register error handlers
    register_error_handlers(app)

    # Register context processors
    register_context_processors(app)

    # Ensure csp_nonce is available globally in Jinja templates
    register_global_csp_nonce(app)

    # Ensure csrf_token is available globally in Jinja templates
    register_global_csrf_token(app)

    # Register security headers middleware
    register_security_headers(app)

    # Register URL helpers (fallback-safe url_for)
    register_url_helpers(app)

    # Command line: flask maestro-library
    from app.services.maestro.maestro_library import library_cli
    app.cli.add_command(library_cli)

    # Setup logging
    setup_logging(app, config_name)

    logger.info(f"Application '{app.name}' initialized successfully")
    return app


def register_error_handlers(app: Flask) -> None:
    """Register application-wide error handlers with safe template fallbacks and CSP support."""
    from jinja2 import TemplateNotFound
    from flask import render_template, request

    # Import the actual csp_nonce function from csp_utils
    try:
        from app.utils.security.csp_utils import csp_nonce  # noqa: F401
        has_csp_utils = True
    except ImportError:
        has_csp_utils = False
        # Fallback csp_nonce function if csp_utils not available
        def csp_nonce():
            from flask import g
            import secrets
            if not hasattr(g, '_csp_nonce'):
                g._csp_nonce = secrets.token_urlsafe(16)
            return g._csp_nonce

    def _render_or_fallback(template_name: str, status: int, payload: dict):
        """
        Attempt to render template, falling back to safe HTML/JSON if template missing.
        Ensures csp_nonce is available in template context.
        """
        try:
            # Ensure g._csp_nonce exists (CSP's before_request should do this, but ensure it as fallback)
            from flask import g
            import secrets
            if not hasattr(g, '_csp_nonce'):
                g._csp_nonce = secrets.token_urlsafe(16)

            # Just render with payload - context processor will inject csp_nonce
            return render_template(template_name, **payload), status

        except TemplateNotFound:
            # Safe JSON fallback (and HTML for non-API) if template missing
            from flask import Response
            if request.path.startswith('/api/'):
                return {'error': payload.get('message', 'Error')}, status
            return (
                f"<h1>{status}</h1><p>{payload.get('message','Error')}</p>",
                status,
                {'Content-Type': 'text/html; charset=utf-8'},
            )

    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        payload = {'message': 'Resource not found'}
        if request.path.startswith('/api/'):
            return {'error': payload['message']}, 404
        return _render_or_fallback('errors/404.html', 404, payload)

    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        app.logger.error(f"Internal error: {error}")
        payload = {'message': 'Internal server error'}
        if request.path.startswith('/api/'):
            return {'error': payload['message']}, 500
        return _render_or_fallback('errors/500.html', 500, payload)

    @app.errorhandler(403)
    def forbidden(error):
        """Handle 403 errors."""
        payload = {'message': 'Forbidden'}
        if request.path.startswith('/api/'):
            return {'error': payload['message']}, 403
        return _render_or_fallback('errors/403.html', 403, payload)


def register_context_processors(app: Flask) -> None:
    """Register template context processors."""

    @app.context_processor
    def inject_config():
        """Inject common config variables into templates."""
        return {
            'app_name': 'MyLocalFoodie',
            'debug': app.debug,
        }


def register_global_csp_nonce(app: Flask) -> None:
    """Register csp_nonce as a global Jinja function (accessible in all templates and macros)."""
    # Import the actual csp_nonce function from csp_utils
    try:
        from app.utils.security.csp_utils import csp_nonce as _csp_nonce
    except ImportError:
        # Fallback if csp_utils not available
        def _csp_nonce():
            from flask import g
            import secrets
            if not hasattr(g, '_csp_nonce'):
                g._csp_nonce = secrets.token_urlsafe(16)
            return g._csp_nonce

    # Register as global Jinja function (available in all templates, including macros)
    app.jinja_env.globals['csp_nonce'] = _csp_nonce
    logger.info("CSP nonce registered as global Jinja function")


def register_global_csrf_token(app: Flask) -> None:
    """Register csrf_token as a global Jinja function (non-breaking addition)."""
    # Check if Flask-WTF is available and CSRF is enabled
    csrf_enabled = app.config.get('WTF_CSRF_ENABLED', False)

    if csrf_enabled:
        # Use Flask-WTF's csrf_token if available
        try:
            from flask_wtf.csrf import generate_csrf
            app.jinja_env.globals['csrf_token'] = generate_csrf
            logger.info("CSRF token registered (Flask-WTF enabled)")
            return
        except ImportError:
            pass

    # Provide stub csrf_token function when CSRF is disabled
    # This prevents template errors while CSRF is disabled in development
    def _stub_csrf_token():
        """Stub CSRF token when CSRF protection is disabled."""
        import secrets
        # Return a dummy token for template compatibility
        return secrets.token_urlsafe(32)

    app.jinja_env.globals['csrf_token'] = _stub_csrf_token
    logger.info("CSRF token registered as stub (CSRF protection disabled)")


def register_security_headers(app: Flask) -> None:
    """
    Register security headers middleware (non-breaking addition).
    Adds common security headers to all responses without modifying existing functionality.
    """
    @app.after_request
    def add_security_headers(response):
        """Add security headers to all responses."""
        # X-Content-Type-Options: Prevent MIME type sniffing
        response.headers['X-Content-Type-Options'] = 'nosniff'

        # X-Frame-Options: Prevent clickjacking
        response.headers['X-Frame-Options'] = 'DENY'

        # X-XSS-Protection: Enable XSS filtering (legacy browsers)
        response.headers['X-XSS-Protection'] = '1; mode=block'

        # Referrer-Policy: Control referrer information
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # Permissions-Policy: Control browser features
        response.headers['Permissions-Policy'] = (
            'geolocation=(), microphone=(), camera=(), payment=(), unload=()'
        )

        # HSTS: Force HTTPS (only in production)
        if app.config.get('ENV') == 'production' and not app.debug:
            # 1 year HSTS with includeSubDomains
            response.headers['Strict-Transport-Security'] = (
                'max-age=31536000; includeSubDomains'
            )

        return response

    logger.info("Security headers middleware registered")


def register_url_helpers(app: Flask) -> None:
    """
    Register Jinja URL helpers.
    - url_for_safe(primary_endpoint, fallback_endpoint, **values):
      Builds URL for primary endpoint, falls back to the provided endpoint if missing.
    """
    from flask import url_for

    def url_for_safe(primary_endpoint: str, fallback_endpoint: str, **values):
        try:
            return url_for(primary_endpoint, **values)
        except Exception:
            return url_for(fallback_endpoint, **values)

    app.jinja_env.globals["url_for_safe"] = url_for_safe
    logger.info("Registered Jinja helper: url_for_safe")


def setup_logging(app: Flask, config_name: str) -> None:
    """Configure application logging."""
    log_level = app.config.get('LOG_LEVEL', 'INFO')
    log_format = app.config.get('LOG_FORMAT', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format=log_format
    )

    # Set Flask app logger
    app.logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    if config_name == 'development':
        # More verbose logging in development
        logging.getLogger('werkzeug').setLevel(logging.INFO)
    else:
        # Quiet down werkzeug in production
        logging.getLogger('werkzeug').setLevel(logging.WARNING)
