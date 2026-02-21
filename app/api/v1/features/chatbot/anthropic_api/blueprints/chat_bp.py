"""Chat Blueprint - Conversation CRUD operations"""
import logging
from flask import Blueprint, jsonify, request, g
from app.utils.auth.decorators import require_auth

from ..services.persona_service import PersonaService, PersonaNotFoundError
from ..services.bedrock_service import BedrockService
from ..services.stream_service import StreamService
from ..services.chat_service import (
    ChatService,
    ConversationNotFoundError,
    UnauthorizedError,
    MessageValidationError
)
from ..utils.validators import validate_persona_id
from ..system.constants import PERSONAS_DIR

logger = logging.getLogger(__name__)

# Lazy-initialize services (defer until first request to avoid import-time failures)
_chat_service = None


def _get_chat_service():
    global _chat_service
    if _chat_service is None:
        persona_svc = PersonaService(persona_directory=PERSONAS_DIR)
        bedrock_svc = BedrockService()
        stream_svc = StreamService()
        _chat_service = ChatService(
            persona_service=persona_svc,
            bedrock_service=bedrock_svc,
            stream_service=stream_svc,
        )
    return _chat_service

chat_bp = Blueprint('chat', __name__, url_prefix='/api/v1/chat')


@chat_bp.route('/conversations', methods=['POST'])
@require_auth
def create_conversation():
    """
    Create new conversation with selected persona.

    Request Body:
        {
            "persona_id": "hr-pro"
        }

    Returns:
        201: Created conversation
        400: Invalid request
        404: Persona not found
    """
    try:
        # Get payroll_id from authenticated user
        payroll_id = g.user.get('payroll_id')
        if not payroll_id:
            return jsonify({"error": "User payroll_id not found"}), 401

        # Validate request
        data = request.get_json()
        if not data or 'persona_id' not in data:
            return jsonify({"error": "persona_id is required"}), 400

        persona_id = data['persona_id']

        # Validate persona_id format
        is_valid, error_msg = validate_persona_id(persona_id)
        if not is_valid:
            return jsonify({"error": error_msg}), 400

        # Create conversation
        conversation = _get_chat_service().create_conversation(payroll_id, persona_id)

        return jsonify({
            "id": str(conversation.id),
            "persona_id": conversation.persona_id,
            "created_at": conversation.created_at.isoformat(),
            "message_count": 0
        }), 201

    except PersonaNotFoundError as e:
        logger.warning(f"Persona not found: {e}")
        return jsonify({"error": str(e)}), 404

    except Exception as e:
        logger.error(f"Error creating conversation: {e}")
        return jsonify({"error": "Internal server error"}), 500


@chat_bp.route('/conversations', methods=['GET'])
@require_auth
def list_conversations():
    """
    List user's conversations.

    Query Parameters:
        limit: Maximum number of conversations (default 50)

    Returns:
        200: List of conversations
    """
    try:
        # Get payroll_id from authenticated user
        payroll_id = g.user.get('payroll_id')
        if not payroll_id:
            return jsonify({"error": "User payroll_id not found"}), 401

        # Get limit from query params
        limit = request.args.get('limit', 50, type=int)

        # List conversations
        conversations = _get_chat_service().list_conversations(payroll_id, limit=limit)

        return jsonify({"conversations": conversations}), 200

    except Exception as e:
        logger.error(f"Error listing conversations: {e}")
        return jsonify({"error": "Internal server error"}), 500


@chat_bp.route('/conversations/<conversation_id>', methods=['GET'])
@require_auth
def get_conversation(conversation_id):
    """
    Get conversation details with full message history.

    Returns:
        200: Conversation details
        403: Unauthorized access
        404: Conversation not found
    """
    try:
        # Get payroll_id from authenticated user
        payroll_id = g.user.get('payroll_id')
        if not payroll_id:
            return jsonify({"error": "User payroll_id not found"}), 401

        # Get conversation
        conversation = _get_chat_service().get_conversation(conversation_id, payroll_id)

        # Format messages
        messages = []
        for msg in conversation.messages:
            messages.append({
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat(),
                "metadata": msg.metadata
            })

        return jsonify({
            "id": str(conversation.id),
            "persona_id": conversation.persona_id,
            "messages": messages,
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat()
        }), 200

    except ConversationNotFoundError as e:
        logger.warning(f"Conversation not found: {e}")
        return jsonify({"error": str(e)}), 404

    except UnauthorizedError as e:
        logger.warning(f"Unauthorized access: {e}")
        return jsonify({"error": str(e)}), 403

    except Exception as e:
        logger.error(f"Error getting conversation: {e}")
        return jsonify({"error": "Internal server error"}), 500


@chat_bp.route('/conversations/<conversation_id>', methods=['DELETE'])
@require_auth
def delete_conversation(conversation_id):
    """
    Delete conversation (soft delete).

    Returns:
        200: Conversation deleted
        403: Unauthorized access
        404: Conversation not found
    """
    try:
        # Get payroll_id from authenticated user
        payroll_id = g.user.get('payroll_id')
        if not payroll_id:
            return jsonify({"error": "User payroll_id not found"}), 401

        # Delete conversation
        _get_chat_service().delete_conversation(conversation_id, payroll_id)

        return jsonify({"message": "Conversation deleted successfully"}), 200

    except ConversationNotFoundError as e:
        logger.warning(f"Conversation not found: {e}")
        return jsonify({"error": str(e)}), 404

    except UnauthorizedError as e:
        logger.warning(f"Unauthorized access: {e}")
        return jsonify({"error": str(e)}), 403

    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        return jsonify({"error": "Internal server error"}), 500
