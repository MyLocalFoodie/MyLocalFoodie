"""
MongoDB Database Schemas for Claude Chat Integration

Provides data models for:
- Conversations
- Messages
- Tool calls
- Token usage tracking
"""

from mongoengine import Document, EmbeddedDocument, fields
from datetime import datetime


class Message(EmbeddedDocument):
    """Individual message in a conversation."""
    
    # Core fields
    role = fields.StringField(
        required=True,
        choices=['user', 'assistant'],
        help_text="Message role - only user and assistant (no system)"
    )
    content = fields.StringField(
        required=True,
        help_text="Message content text"
    )
    
    # Metadata
    created_at = fields.DateTimeField(
        default=datetime.utcnow,
        help_text="When the message was created"
    )
    token_count = fields.IntField(
        help_text="Number of tokens in this message"
    )
    
    # Tool use (for function calling)
    tool_calls = fields.ListField(
        fields.DictField(),
        help_text="List of tool calls made in this message"
    )
    tool_results = fields.ListField(
        fields.DictField(),
        help_text="List of tool results returned"
    )
    
    meta = {
        'strict': False  # Allow additional fields for future expansion
    }


class Conversation(Document):
    """Complete conversation thread."""
    
    # Core fields
    user_id = fields.StringField(
        required=True,
        index=True,
        help_text="ID of user who owns this conversation"
    )
    title = fields.StringField(
        default="New Conversation",
        max_length=255,
        help_text="Conversation title"
    )
    messages = fields.ListField(
        fields.EmbeddedDocumentField(Message),
        default=list,
        help_text="List of messages in conversation"
    )
    
    # System configuration
    system_prompt = fields.StringField(
        help_text="System prompt for this conversation (cached)"
    )
    
    # Metadata
    created_at = fields.DateTimeField(
        default=datetime.utcnow,
        help_text="When conversation was created"
    )
    updated_at = fields.DateTimeField(
        default=datetime.utcnow,
        help_text="When conversation was last updated"
    )
    
    # Token tracking
    total_tokens = fields.IntField(
        default=0,
        help_text="Total tokens used in conversation"
    )
    total_cost = fields.FloatField(
        default=0.0,
        help_text="Total cost in USD"
    )
    
    # Settings
    model = fields.StringField(
        default="claude-sonnet-4-20250514",
        help_text="Claude model being used"
    )
    temperature = fields.FloatField(
        default=1.0,
        min_value=0.0,
        max_value=1.0,
        help_text="Temperature setting"
    )
    
    meta = {
        'collection': 'conversations',
        'indexes': [
            'user_id',
            '-updated_at',  # Sort by most recent
            'created_at',
        ],
        'ordering': ['-updated_at']
    }
    
    def save(self, *args, **kwargs):
        """Override save to update timestamp."""
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)
    
    def add_message(self, role: str, content: str, tool_calls: list = None):
        """Helper to add a message to conversation."""
        message = Message(
            role=role,
            content=content,
            tool_calls=tool_calls or []
        )
        self.messages.append(message)
        return message
    
    def get_messages_for_api(self):
        """Format messages for Claude API."""
        return [
            {
                "role": msg.role,
                "content": msg.content
            }
            for msg in self.messages
        ]
    
    def estimate_tokens(self):
        """Estimate total tokens in conversation."""
        # Rough estimate: 1 token ≈ 4 characters
        total_chars = sum(len(msg.content) for msg in self.messages)
        return total_chars // 4


class TokenUsageLog(Document):
    """Log of token usage for analytics and cost tracking."""
    
    # Reference
    user_id = fields.StringField(
        required=True,
        index=True,
        help_text="User who made the request"
    )
    conversation_id = fields.StringField(
        index=True,
        help_text="Conversation this usage belongs to"
    )
    
    # Token counts
    input_tokens = fields.IntField(
        required=True,
        help_text="Number of input tokens"
    )
    output_tokens = fields.IntField(
        required=True,
        help_text="Number of output tokens"
    )
    cache_creation_tokens = fields.IntField(
        default=0,
        help_text="Tokens written to cache"
    )
    cache_read_tokens = fields.IntField(
        default=0,
        help_text="Tokens read from cache"
    )
    
    # Cost
    cost = fields.FloatField(
        help_text="Cost in USD for this request"
    )
    
    # Metadata
    model = fields.StringField(
        required=True,
        help_text="Model used"
    )
    timestamp = fields.DateTimeField(
        default=datetime.utcnow,
        index=True,
        help_text="When request was made"
    )
    
    meta = {
        'collection': 'token_usage_logs',
        'indexes': [
            'user_id',
            'conversation_id',
            '-timestamp',
            ('user_id', '-timestamp')  # Compound index for user analytics
        ]
    }


class UserPreferences(Document):
    """User preferences for chat interface."""
    
    user_id = fields.StringField(
        required=True,
        unique=True,
        help_text="User ID"
    )
    
    # Default settings
    default_model = fields.StringField(
        default="claude-sonnet-4-20250514",
        help_text="Default model to use"
    )
    default_temperature = fields.FloatField(
        default=1.0,
        min_value=0.0,
        max_value=1.0,
        help_text="Default temperature"
    )
    default_system_prompt = fields.StringField(
        help_text="Default system prompt for new conversations"
    )
    
    # UI preferences
    theme = fields.StringField(
        default="light",
        choices=['light', 'dark'],
        help_text="UI theme preference"
    )
    
    meta = {
        'collection': 'user_preferences'
    }


# Example usage and queries

def example_usage():
    """Example usage of the models."""
    
    # Create a new conversation
    conversation = Conversation(
        user_id="user123",
        title="Claude API Integration Questions",
        system_prompt="You are a helpful AI assistant."
    )
    conversation.save()
    
    # Add messages
    conversation.add_message("user", "How do I implement streaming?")
    conversation.save()
    
    # Simulate Claude response
    conversation.add_message(
        "assistant",
        "To implement streaming with Claude, use the messages.stream() method..."
    )
    conversation.save()
    
    # Log token usage
    TokenUsageLog(
        user_id="user123",
        conversation_id=str(conversation.id),
        input_tokens=50,
        output_tokens=150,
        cache_creation_tokens=0,
        cache_read_tokens=0,
        cost=0.0006,  # Calculated cost
        model="claude-sonnet-4-20250514"
    ).save()
    
    # Query conversations
    recent_conversations = Conversation.objects(
        user_id="user123"
    ).order_by('-updated_at').limit(10)
    
    # Query token usage
    from datetime import timedelta
    last_week = datetime.utcnow() - timedelta(days=7)
    usage_stats = TokenUsageLog.objects(
        user_id="user123",
        timestamp__gte=last_week
    )
    
    total_cost = sum(log.cost for log in usage_stats)
    total_tokens = sum(log.input_tokens + log.output_tokens for log in usage_stats)
    
    return {
        "recent_conversations": recent_conversations,
        "total_cost": total_cost,
        "total_tokens": total_tokens
    }


# Indexes to create
"""
To create indexes in MongoDB:

db.conversations.createIndex({ "user_id": 1 })
db.conversations.createIndex({ "updated_at": -1 })
db.conversations.createIndex({ "user_id": 1, "updated_at": -1 })

db.token_usage_logs.createIndex({ "user_id": 1 })
db.token_usage_logs.createIndex({ "timestamp": -1 })
db.token_usage_logs.createIndex({ "user_id": 1, "timestamp": -1 })
db.token_usage_logs.createIndex({ "conversation_id": 1 })
"""
