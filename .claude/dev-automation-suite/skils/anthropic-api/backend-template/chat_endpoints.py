"""
Claude Chat API Endpoints for Flask

Production-ready Flask endpoints for Claude API integration with:
- Streaming responses
- Conversation management
- Tool/function calling
- Prompt caching
- Error handling
"""

from flask import Blueprint, request, Response, jsonify, stream_with_context
import anthropic
import json
import os
from datetime import datetime
from typing import Dict, List, Any

# Import your models
from app.models import Conversation, Message  # Adjust import path

# Create blueprint
chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')

# Initialize Anthropic client
client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))


@chat_bp.route('/conversations', methods=['GET'])
def list_conversations():
    """List user's conversations."""
    user_id = request.args.get('user_id')  # Get from auth
    limit = int(request.args.get('limit', 50))
    offset = int(request.args.get('offset', 0))
    
    try:
        conversations = Conversation.objects(
            user_id=user_id
        ).order_by('-updated_at').skip(offset).limit(limit)
        
        return jsonify({
            "conversations": [
                {
                    "id": str(conv.id),
                    "title": conv.title,
                    "preview": conv.messages[-1].content[:100] if conv.messages else "",
                    "updated_at": conv.updated_at.isoformat(),
                    "message_count": len(conv.messages)
                }
                for conv in conversations
            ]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@chat_bp.route('/conversations', methods=['POST'])
def create_conversation():
    """Create a new conversation."""
    data = request.json
    user_id = data.get('user_id')  # Get from auth
    title = data.get('title', 'New Conversation')
    system_prompt = data.get('system_prompt')
    
    try:
        conversation = Conversation(
            user_id=user_id,
            title=title,
            system_prompt=system_prompt
        )
        conversation.save()
        
        return jsonify({
            "id": str(conversation.id),
            "title": conversation.title,
            "created_at": conversation.created_at.isoformat()
        }), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@chat_bp.route('/conversations/<conversation_id>', methods=['GET'])
def get_conversation(conversation_id):
    """Get conversation details and messages."""
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        
        return jsonify({
            "id": str(conversation.id),
            "title": conversation.title,
            "system_prompt": conversation.system_prompt,
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat()
                }
                for msg in conversation.messages
            ],
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat()
        })
    except Conversation.DoesNotExist:
        return jsonify({"error": "Conversation not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@chat_bp.route('/conversations/<conversation_id>/stream', methods=['POST'])
def stream_message(conversation_id):
    """Stream a new message in conversation."""
    
    def generate():
        try:
            # Get conversation
            conversation = Conversation.objects.get(id=conversation_id)
            
            # Get new user message
            user_message = request.json.get('message')
            
            # Build messages for Claude
            messages = [
                {
                    "role": msg.role,
                    "content": msg.content
                }
                for msg in conversation.messages
            ]
            messages.append({"role": "user", "content": user_message})
            
            # Save user message
            conversation.messages.append(Message(
                role="user",
                content=user_message
            ))
            conversation.save()
            
            # Build system prompt with caching
            system = None
            if conversation.system_prompt:
                system = [
                    {
                        "type": "text",
                        "text": conversation.system_prompt,
                        "cache_control": {"type": "ephemeral"}
                    }
                ]
            
            # Stream response
            assistant_content = ""
            with client.messages.stream(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                system=system,
                messages=messages
            ) as stream:
                for event in stream:
                    if event.type == "content_block_delta":
                        text = event.delta.text
                        assistant_content += text
                        
                        # Send chunk
                        yield f"data: {json.dumps({'type': 'text', 'content': text})}\n\n"
                    
                    elif event.type == "message_stop":
                        # Save assistant response
                        conversation.messages.append(Message(
                            role="assistant",
                            content=assistant_content
                        ))
                        conversation.save()
                        
                        # Send completion
                        yield f"data: {json.dumps({'type': 'done'})}\n\n"
                        
        except Conversation.DoesNotExist:
            yield f"data: {json.dumps({'type': 'error', 'message': 'Conversation not found'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )


@chat_bp.route('/conversations/<conversation_id>/message', methods=['POST'])
def send_message(conversation_id):
    """Send message without streaming (blocking)."""
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        user_message = request.json.get('message')
        
        # Build messages
        messages = [
            {"role": msg.role, "content": msg.content}
            for msg in conversation.messages
        ]
        messages.append({"role": "user", "content": user_message})
        
        # Save user message
        conversation.messages.append(Message(
            role="user",
            content=user_message
        ))
        
        # Build system with caching
        system = None
        if conversation.system_prompt:
            system = [
                {
                    "type": "text",
                    "text": conversation.system_prompt,
                    "cache_control": {"type": "ephemeral"}
                }
            ]
        
        # Call Claude
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system,
            messages=messages
        )
        
        # Save assistant response
        assistant_content = response.content[0].text
        conversation.messages.append(Message(
            role="assistant",
            content=assistant_content
        ))
        conversation.save()
        
        return jsonify({
            "message": assistant_content,
            "usage": {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
                "cache_creation_tokens": getattr(response.usage, 'cache_creation_input_tokens', 0),
                "cache_read_tokens": getattr(response.usage, 'cache_read_input_tokens', 0)
            }
        })
        
    except Conversation.DoesNotExist:
        return jsonify({"error": "Conversation not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@chat_bp.route('/conversations/<conversation_id>/tools/stream', methods=['POST'])
def stream_with_tools(conversation_id):
    """Stream message with tool use support."""
    
    def generate():
        try:
            conversation = Conversation.objects.get(id=conversation_id)
            user_message = request.json.get('message')
            tools = request.json.get('tools', [])
            
            # Build messages
            messages = [
                {"role": msg.role, "content": msg.content}
                for msg in conversation.messages
            ]
            messages.append({"role": "user", "content": user_message})
            
            # Save user message
            conversation.messages.append(Message(
                role="user",
                content=user_message
            ))
            conversation.save()
            
            # Stream with tools
            assistant_content = []
            with client.messages.stream(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                tools=tools,
                messages=messages
            ) as stream:
                for event in stream:
                    if event.type == "content_block_start":
                        if event.content_block.type == "tool_use":
                            # Tool use started
                            yield f"data: {json.dumps({
                                'type': 'tool_start',
                                'tool_name': event.content_block.name,
                                'tool_id': event.content_block.id
                            })}\n\n"
                    
                    elif event.type == "content_block_delta":
                        if hasattr(event.delta, 'text'):
                            # Text content
                            text = event.delta.text
                            yield f"data: {json.dumps({'type': 'text', 'content': text})}\n\n"
                        elif hasattr(event.delta, 'partial_json'):
                            # Tool input
                            yield f"data: {json.dumps({
                                'type': 'tool_input',
                                'content': event.delta.partial_json
                            })}\n\n"
                    
                    elif event.type == "message_stop":
                        # Save complete message
                        conversation.messages.append(Message(
                            role="assistant",
                            content=stream.get_final_text(),
                            tool_calls=[
                                {
                                    "id": block.id,
                                    "name": block.name,
                                    "input": block.input
                                }
                                for block in stream.get_final_message().content
                                if block.type == "tool_use"
                            ]
                        ))
                        conversation.save()
                        
                        yield f"data: {json.dumps({'type': 'done'})}\n\n"
                        
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream'
    )


@chat_bp.route('/conversations/<conversation_id>', methods=['DELETE'])
def delete_conversation(conversation_id):
    """Delete a conversation."""
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        conversation.delete()
        return '', 204
    except Conversation.DoesNotExist:
        return jsonify({"error": "Conversation not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# Error handlers
@chat_bp.errorhandler(anthropic.APIError)
def handle_anthropic_error(e):
    """Handle Anthropic API errors."""
    return jsonify({
        "error": "API error",
        "message": str(e)
    }), 500


@chat_bp.errorhandler(anthropic.AuthenticationError)
def handle_auth_error(e):
    """Handle authentication errors."""
    return jsonify({
        "error": "Authentication failed",
        "message": "Invalid API key"
    }), 401


@chat_bp.errorhandler(anthropic.RateLimitError)
def handle_rate_limit(e):
    """Handle rate limit errors."""
    return jsonify({
        "error": "Rate limit exceeded",
        "message": "Too many requests. Please try again later."
    }), 429
