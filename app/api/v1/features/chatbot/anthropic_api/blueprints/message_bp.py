"""Message Blueprint - Send messages and stream responses"""
import logging
from flask import Blueprint, jsonify, request, Response, g
from app.utils.auth.decorators import require_auth

from ..services.persona_service import PersonaService
from ..services.bedrock_service import BedrockService
from ..services.stream_service import StreamService
from ..services.chat_service import (
    ChatService,
    ConversationNotFoundError,
    UnauthorizedError,
    MessageValidationError
)
from ..system.constants import PERSONAS_DIR

logger = logging.getLogger(__name__)

# Lazy-initialize services (defer until first request to avoid import-time failures)
_chat_service = None
_stream_service = None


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


def _get_stream_service():
    global _stream_service
    if _stream_service is None:
        _stream_service = StreamService()
    return _stream_service

message_bp = Blueprint('message', __name__, url_prefix='/api/v1/chat')


@message_bp.route('/conversations/<conversation_id>/messages', methods=['POST'])
@require_auth
def send_message(conversation_id):
    """
    Send user message to conversation.

    Request Body:
        {
            "content": "What are the vacation policies?"
        }

    Returns:
        201: Message sent successfully
        400: Invalid request or validation error
        403: Unauthorized access
        404: Conversation not found
    """
    try:
        # Get payroll_id from authenticated user
        payroll_id = g.user.get('payroll_id')
        if not payroll_id:
            return jsonify({"error": "User payroll_id not found"}), 401

        # Validate request
        data = request.get_json()
        if not data or 'content' not in data:
            return jsonify({"error": "content is required"}), 400

        content = data['content']

        # Send message (includes validation and sanitization)
        message_data = _get_chat_service().send_message(conversation_id, payroll_id, content)

        return jsonify(message_data), 201

    except MessageValidationError as e:
        logger.warning(f"Message validation failed: {e}")
        return jsonify({"error": str(e)}), 400

    except ConversationNotFoundError as e:
        logger.warning(f"Conversation not found: {e}")
        return jsonify({"error": str(e)}), 404

    except UnauthorizedError as e:
        logger.warning(f"Unauthorized access: {e}")
        return jsonify({"error": str(e)}), 403

    except Exception as e:
        logger.error(f"Error sending message: {e}")
        return jsonify({"error": "Internal server error"}), 500


@message_bp.route('/conversations/<conversation_id>/stream', methods=['GET'])
@require_auth
def stream_response(conversation_id):
    """
    Stream AI response via Server-Sent Events (SSE).

    This endpoint implements the complete RAG flow:
    1. Validates conversation ownership
    2. Retrieves RAG context from Bedrock Knowledge Base
    3. Injects context into persona system prompt
    4. Streams LLM response via Bedrock Converse API
    5. Stores complete response with metadata

    Returns:
        200: SSE stream with AI response chunks
        403: Unauthorized access
        404: Conversation not found
        500: Stream error

    SSE Event Types:
        - message: Response text chunks
        - done: Stream completion with metadata
        - error: Error occurred during streaming
    """
    try:
        # Get payroll_id from authenticated user
        payroll_id = g.user.get('payroll_id')
        if not payroll_id:
            # Return error event in SSE format
            def error_gen():
                yield _get_stream_service().format_sse_message(
                    {"error": "User payroll_id not found"},
                    event_type='error'
                )
            return Response(error_gen(), mimetype='text/event-stream')

        # Generate SSE stream
        def generate():
            try:
                logger.info(f"Starting SSE stream for conversation {conversation_id}")

                # Process and stream response with RAG
                for sse_chunk in _get_chat_service().process_and_stream_response(
                    conversation_id,
                    payroll_id
                ):
                    yield sse_chunk

            except (ConversationNotFoundError, UnauthorizedError) as e:
                logger.warning(f"Stream error: {e}")
                yield _get_stream_service().error_message(e)

            except Exception as e:
                logger.error(f"Unexpected stream error: {e}")
                yield _get_stream_service().error_message(e)

        return Response(generate(), mimetype='text/event-stream')

    except Exception as e:
        logger.error(f"Error initializing stream: {e}")

        def error_gen(error=e):
            yield _get_stream_service().error_message(error)

        return Response(error_gen(), mimetype='text/event-stream')
