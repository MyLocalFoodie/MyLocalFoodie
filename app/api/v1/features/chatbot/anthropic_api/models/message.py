"""
ChatMessage Embedded Document Model

Represents a single message in a conversation (user or assistant).
Embedded within ChatConversation documents.
"""

from mongoengine import EmbeddedDocument, StringField, DictField, DateTimeField
from datetime import datetime


class ChatMessage(EmbeddedDocument):
    """
    A single message in a conversation.

    Attributes:
        role (str): Message sender - 'user' or 'assistant'
        content (str): Message text content
        timestamp (datetime): When the message was created
        metadata (dict): Additional data (RAG sources, token counts, latency, etc.)
    """

    role = StringField(required=True, choices=['user', 'assistant'])
    content = StringField(required=True)
    timestamp = DateTimeField(default=datetime.utcnow, required=True)

    # Metadata for RAG sources, performance metrics, etc.
    metadata = DictField(default=dict)

    def __str__(self):
        """String representation of message."""
        preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"{self.role}: {preview}"

    def to_dict(self):
        """Convert message to dictionary for API responses."""
        return {
            'role': self.role,
            'content': self.content,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'metadata': self.metadata
        }
