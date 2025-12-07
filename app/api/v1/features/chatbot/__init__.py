"""
Chatbot Feature Package

Maestro AI Chat - Amazon Bedrock RAG implementation.
Exports blueprints for auto-discovery by BlueprintRegistry.
"""

# Import the blueprint registration function (not the blueprints themselves)
from app.api.v1.features.chatbot.bp import get_blueprint, register_maestro_chat_blueprints

# For auto-discovery compatibility
blueprint = None  # get_blueprint() returns None to skip auto-registration
chatbot_bp = None

__all__ = ['get_blueprint', 'register_maestro_chat_blueprints']
