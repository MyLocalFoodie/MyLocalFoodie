"""
Maestro AI Chat Feature Blueprint (Consolidated)
=================================================

Amazon Bedrock-powered AI chat with Knowledge Base RAG integration.

This consolidated blueprint aggregates all Maestro AI Chat API endpoints:
- Persona management (list, get)
- Conversation CRUD operations
- Message sending with streaming responses (SSE)
- Health check

Architecture:
- Amazon Bedrock Knowledge Bases for RAG context retrieval
- Amazon Bedrock Converse API for Claude LLM inference
- Server-Sent Events (SSE) for real-time streaming
- MongoDB for conversation persistence
- Persona-driven system prompts

API Routes:
-----------
Personas:
- GET  /api/v1/chat/personas              -> List available personas
- GET  /api/v1/chat/personas/<id>         -> Get persona details

Conversations:
- POST   /api/v1/chat/conversations        -> Create new conversation
- GET    /api/v1/chat/conversations        -> List user's conversations
- GET    /api/v1/chat/conversations/<id>   -> Get conversation details
- DELETE /api/v1/chat/conversations/<id>   -> Delete conversation

Messages:
- POST /api/v1/chat/conversations/<id>/messages  -> Send user message
- GET  /api/v1/chat/conversations/<id>/stream    -> Stream AI response (SSE)

Health:
- GET /api/v1/chat/health                 -> Service health check
"""

import logging
from flask import Blueprint

# Import all sub-blueprints
from .routes.persona_routes import persona_bp
from .routes.health import health_bp
from .blueprints.chat_bp import chat_bp
from .blueprints.message_bp import message_bp

logger = logging.getLogger(__name__)

# ==================================================================================
# CONSOLIDATED BLUEPRINT
# ==================================================================================

# Create parent blueprint for the entire feature
maestro_chat_bp = Blueprint(
    'maestro_chat',
    __name__,
    url_prefix='/api/v1/chat'
)

# ==================================================================================
# BLUEPRINT REGISTRATION
# ==================================================================================

def register_subroutes(app):
    """
    Register all Maestro AI Chat sub-blueprints.

    This is called during Flask app initialization to register all chat endpoints.
    Each sub-blueprint handles a specific domain:
    - persona_bp: Persona management
    - chat_bp: Conversation operations
    - message_bp: Message and streaming operations
    - health_bp: Health checks
    """
    logger.info("Registering Maestro AI Chat sub-blueprints")

    # Register all sub-blueprints
    # Note: They all share the same url_prefix (/api/v1/chat)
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
    Expose blueprint for auto-registration.

    The blueprint registry will call this function to get the feature blueprint.
    We return a custom registration function that registers all sub-blueprints.
    """
    return maestro_chat_bp


def register_with_app(app):
    """
    Custom registration function for complex multi-blueprint features.

    This is called by the blueprint registry if the get_blueprint() returns
    a blueprint with a register_with_app method.
    """
    register_subroutes(app)
    logger.info(f"Maestro AI Chat feature registered at {__bpprefix__}")


# Attach custom registration method to blueprint
maestro_chat_bp.register_with_app = register_with_app


# ==================================================================================
# EXPORTS
# ==================================================================================

__all__ = [
    'maestro_chat_bp',
    'get_blueprint',
    'register_with_app',
    'register_subroutes'
]
