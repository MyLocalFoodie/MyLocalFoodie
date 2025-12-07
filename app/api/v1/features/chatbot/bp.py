"""
Maestro AI Chat - Amazon Bedrock Implementation
================================================

Production-ready Flask endpoints for Amazon Bedrock integration with:
- Amazon Bedrock Knowledge Base RAG (Retrieval-Augmented Generation)
- Streaming responses via Server-Sent Events (SSE)
- Multi-turn conversation management with MongoDB
- Persona-driven system prompts
- Comprehensive error handling and logging
- Rate limiting and authentication integration

This module exports the Bedrock-powered chat blueprints from anthropic_api.

Architecture:
- Personas: Specialized AI assistants (HR, Legal, Chef, etc.)
- RAG: Context retrieval from Bedrock Knowledge Base
- Streaming: Real-time SSE for responsive UX
- MongoDB: Persistent conversation history
"""

import logging
from flask import Flask

# Import all Bedrock chat blueprints from anthropic_api
from .anthropic_api.routes.persona_routes import persona_bp
from .anthropic_api.routes.health import health_bp
from .anthropic_api.blueprints.chat_bp import chat_bp
from .anthropic_api.blueprints.message_bp import message_bp

logger = logging.getLogger(__name__)

# ==================================================================================
# BLUEPRINT REGISTRATION FUNCTION
# ==================================================================================

def register_maestro_chat_blueprints(app: Flask):
    """
    Register all Maestro AI Chat blueprints with the Flask app.

    This function is called by the blueprint registry to register all
    Bedrock-powered chat endpoints.

    Registered Blueprints:
    ----------------------
    - persona_bp:  GET /api/v1/chat/personas, /api/v1/chat/personas/<id>
    - chat_bp:     CRUD operations for conversations
    - message_bp:  POST messages and GET SSE streams
    - health_bp:   GET /api/v1/chat/health

    Args:
        app: Flask application instance
    """
    logger.info("Registering Maestro AI Chat blueprints (Amazon Bedrock)")

    # All blueprints share the same url_prefix: /api/v1/chat
    app.register_blueprint(persona_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(message_bp)
    app.register_blueprint(health_bp)

    logger.info("Maestro AI Chat blueprints registered successfully")


# ==================================================================================
# BLUEPRINT METADATA (for auto-registration)
# ==================================================================================

__bpname__ = "maestro_chat"
__bpprefix__ = "/api/v1/chat"
__bptag__ = "chat"
__bpdescription__ = "Maestro AI Chat - Amazon Bedrock RAG-powered conversational AI"
__version__ = "1.0.0"


def get_blueprint():
    """
    Return None to skip auto-registration.

    The blueprint registry will call this function, but we return None to skip
    automatic registration. Instead, register_maestro_chat_blueprints() is called
    directly from app/__init__.py to register all 4 blueprints.

    This prevents duplicate registration and allows proper multi-blueprint handling.
    """
    # Return None so the blueprint registry skips this feature
    # All blueprints will be registered via register_maestro_chat_blueprints()
    return None


# ==================================================================================
# EXPORTS
# ==================================================================================

__all__ = [
    'persona_bp',
    'chat_bp',
    'message_bp',
    'health_bp',
    'get_blueprint',
    'register_maestro_chat_blueprints'
]
