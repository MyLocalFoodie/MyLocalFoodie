"""
Complete Flask Blueprint for OpenAI Integration
Production-ready implementation with error handling, caching, and MongoDB
"""

import os
import asyncio
import logging
from datetime import datetime
from functools import wraps

from flask import Blueprint, request, jsonify, Response, stream_with_context
from flask_cors import cross_origin
from mongoengine import Document, StringField, ListField, DateTimeField, IntField, FloatField
import redis
from openai import AsyncOpenAI
import jwt

# Import from scripts directory
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from openai_client import OpenAIClientWrapper
from streaming_handler import StreamingHandler
from function_calling import FunctionRegistry

# Setup
logger = logging.getLogger(__name__)
openai_bp = Blueprint('openai', __name__, url_prefix='/api/openai')

# Initialize clients
redis_client = redis.from_url(os.getenv('REDIS_URL', 'redis://localhost:6379'))
openai_client = OpenAIClientWrapper(
    redis_client=redis_client,
    default_model="gpt-4o-mini"
)

# Function registry for tool calling
function_registry = FunctionRegistry()


# ============================================================================
#                           MongoDB Models
# ============================================================================

class Conversation(Document):
    """Conversation model."""
    user_id = StringField(required=True, index=True)
    title = StringField(default="New Conversation")
    messages = ListField(default=list)
    model = StringField(default="gpt-4o-mini")
    total_tokens = IntField(default=0)
    total_cost = FloatField(default=0.0)
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'conversations',
        'indexes': ['user_id', '-created_at']
    }
    
    def to_dict(self):
        return {
            "id": str(self.id),
            "user_id": self.user_id,
            "title": self.title,
            "messages": self.messages,
            "model": self.model,
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


class Message(Document):
    """Message model."""
    conversation_id = StringField(required=True, index=True)
    role = StringField(required=True, choices=['system', 'user', 'assistant', 'function'])
    content = StringField()
    function_call = StringField()
    tokens = IntField(default=0)
    cost = FloatField(default=0.0)
    created_at = DateTimeField(default=datetime.utcnow)
    
    meta = {
        'collection': 'messages',
        'indexes': ['conversation_id', '-created_at']
    }


# ============================================================================
#                           Authentication
# ============================================================================

def require_auth(f):
    """Decorator to require JWT authentication."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({"error": "No token provided"}), 401
        
        try:
            payload = jwt.decode(token, os.getenv('JWT_SECRET'), algorithms=['HS256'])
            request.user_id = payload.get('user_id')
            return f(*args, **kwargs)
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401
    
    return decorated


# ============================================================================
#                           Helper Functions
# ============================================================================

def run_async(coro):
    """Run async function in Flask route."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# ============================================================================
#                           Routes
# ============================================================================

@openai_bp.route('/chat', methods=['POST'])
@cross_origin()
@require_auth
def chat():
    """Basic chat completion endpoint."""
    try:
        data = request.get_json()
        
        # Validate input
        messages = data.get('messages', [])
        if not messages:
            return jsonify({"error": "Messages required"}), 400
        
        model = data.get('model', 'gpt-4o-mini')
        temperature = data.get('temperature', 0.7)
        max_tokens = data.get('max_tokens')
        
        # Get conversation ID or create new
        conversation_id = data.get('conversation_id')
        if conversation_id:
            conversation = Conversation.objects(id=conversation_id).first()
            if not conversation or conversation.user_id != request.user_id:
                return jsonify({"error": "Conversation not found"}), 404
        else:
            conversation = Conversation(
                user_id=request.user_id,
                model=model
            )
            conversation.save()
        
        # Make OpenAI request
        async def get_response():
            return await openai_client.chat_completion(
                messages=messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens
            )
        
        response = run_async(get_response())
        
        # Save messages
        conversation.messages.extend([
            messages[-1],  # User message
            {"role": "assistant", "content": response["content"]}
        ])
        conversation.total_tokens += response["usage"]["total_tokens"]
        conversation.total_cost += openai_client._calculate_cost(
            response["usage"], model
        )
        conversation.updated_at = datetime.utcnow()
        conversation.save()
        
        return jsonify({
            "conversation_id": str(conversation.id),
            "content": response["content"],
            "model": response["model"],
            "usage": response["usage"],
            "finish_reason": response["finish_reason"]
        })
    
    except Exception as e:
        logger.exception("Chat endpoint error")
        return jsonify({"error": str(e)}), 500


@openai_bp.route('/chat/stream', methods=['POST'])
@cross_origin()
@require_auth
def chat_stream():
    """Streaming chat endpoint."""
    try:
        data = request.get_json()
        messages = data.get('messages', [])
        model = data.get('model', 'gpt-4o-mini')
        
        if not messages:
            return jsonify({"error": "Messages required"}), 400
        
        async def generate():
            async for event in StreamingHandler.stream_openai_chat(
                openai_client, messages, model
            ):
                yield event
        
        def sync_generator():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                gen = generate()
                while True:
                    try:
                        yield loop.run_until_complete(gen.__anext__())
                    except StopAsyncIteration:
                        break
            finally:
                loop.close()
        
        return StreamingHandler.create_sse_response(sync_generator())
    
    except Exception as e:
        logger.exception("Streaming endpoint error")
        return jsonify({"error": str(e)}), 500


@openai_bp.route('/chat/functions', methods=['POST'])
@cross_origin()
@require_auth
def chat_with_functions():
    """Chat with function calling."""
    try:
        data = request.get_json()
        messages = data.get('messages', [])
        model = data.get('model', 'gpt-4o-mini')
        
        if not messages:
            return jsonify({"error": "Messages required"}), 400
        
        # Get function definitions
        functions = function_registry.get_definitions()
        function_map = {name: func for name, func in function_registry.functions.items()}
        
        async def get_response():
            return await openai_client.chat_with_functions(
                messages=messages,
                functions=functions,
                function_map=function_map,
                model=model,
                auto_execute=True
            )
        
        response = run_async(get_response())
        
        return jsonify({
            "content": response.get("content"),
            "function_call": response.get("function_call"),
            "usage": response["usage"]
        })
    
    except Exception as e:
        logger.exception("Function calling error")
        return jsonify({"error": str(e)}), 500


@openai_bp.route('/conversations', methods=['GET'])
@cross_origin()
@require_auth
def list_conversations():
    """List user conversations."""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        conversations = Conversation.objects(
            user_id=request.user_id
        ).order_by('-updated_at').paginate(page=page, per_page=per_page)
        
        return jsonify({
            "conversations": [c.to_dict() for c in conversations.items],
            "total": conversations.total,
            "page": page,
            "per_page": per_page
        })
    
    except Exception as e:
        logger.exception("List conversations error")
        return jsonify({"error": str(e)}), 500


@openai_bp.route('/conversations/<conversation_id>', methods=['GET'])
@cross_origin()
@require_auth
def get_conversation(conversation_id):
    """Get conversation by ID."""
    try:
        conversation = Conversation.objects(
            id=conversation_id,
            user_id=request.user_id
        ).first()
        
        if not conversation:
            return jsonify({"error": "Conversation not found"}), 404
        
        return jsonify(conversation.to_dict())
    
    except Exception as e:
        logger.exception("Get conversation error")
        return jsonify({"error": str(e)}), 500


@openai_bp.route('/conversations/<conversation_id>', methods=['DELETE'])
@cross_origin()
@require_auth
def delete_conversation(conversation_id):
    """Delete conversation."""
    try:
        conversation = Conversation.objects(
            id=conversation_id,
            user_id=request.user_id
        ).first()
        
        if not conversation:
            return jsonify({"error": "Conversation not found"}), 404
        
        conversation.delete()
        return jsonify({"message": "Conversation deleted"})
    
    except Exception as e:
        logger.exception("Delete conversation error")
        return jsonify({"error": str(e)}), 500


@openai_bp.route('/stats', methods=['GET'])
@cross_origin()
@require_auth
def get_stats():
    """Get usage statistics."""
    try:
        conversations = Conversation.objects(user_id=request.user_id)
        
        total_tokens = sum(c.total_tokens for c in conversations)
        total_cost = sum(c.total_cost for c in conversations)
        
        return jsonify({
            "total_conversations": conversations.count(),
            "total_tokens": total_tokens,
            "total_cost": round(total_cost, 4),
            "client_stats": openai_client.get_usage_stats()
        })
    
    except Exception as e:
        logger.exception("Stats error")
        return jsonify({"error": str(e)}), 500


# ============================================================================
#                           Error Handlers
# ============================================================================

@openai_bp.errorhandler(400)
def bad_request(error):
    return jsonify({"error": "Bad request"}), 400


@openai_bp.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404


@openai_bp.errorhandler(500)
def internal_error(error):
    logger.exception("Internal server error")
    return jsonify({"error": "Internal server error"}), 500


# ============================================================================
#                           Registration
# ============================================================================

def register_blueprint(app):
    """Register blueprint with Flask app."""
    app.register_blueprint(openai_bp)
    
    # Register error handlers
    from openai import RateLimitError, AuthenticationError, APIConnectionError, APIError
    
    @app.errorhandler(RateLimitError)
    def handle_rate_limit(error):
        return jsonify({"error": "rate_limit_exceeded"}), 429
    
    @app.errorhandler(AuthenticationError)
    def handle_auth_error(error):
        return jsonify({"error": "authentication_failed"}), 401
    
    @app.errorhandler(APIConnectionError)
    def handle_connection_error(error):
        return jsonify({"error": "service_unavailable"}), 503
    
    logger.info("OpenAI blueprint registered")


# Example usage
if __name__ == "__main__":
    from flask import Flask
    from flask_cors import CORS
    from mongoengine import connect
    
    app = Flask(__name__)
    CORS(app)
    
    # Connect to MongoDB
    connect(
        db=os.getenv('MONGO_DB', 'myapp'),
        host=os.getenv('MONGO_URI', 'mongodb://localhost:27017/myapp')
    )
    
    # Register blueprint
    register_blueprint(app)
    
    app.run(debug=True, port=5000)
