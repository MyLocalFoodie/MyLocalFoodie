"""
ChatConversation Document Model

Represents a conversation between a user and an AI persona with full message history.
Uses Amazon Bedrock RAG for context-enhanced responses.
"""

from mongoengine import Document, StringField, ListField, EmbeddedDocumentField, DateTimeField
from datetime import datetime
from .message import ChatMessage


class ChatConversation(Document):
    """
    A conversation with persistent history.

    Attributes:
        payroll_id (str): User identifier from business_users collection
        persona_id (str): Selected persona (e.g., 'hr-pro', 'cuisine-pro')
        messages (list): Embedded ChatMessage documents
        created_at (datetime): Conversation creation timestamp
        updated_at (datetime): Last message timestamp
        deleted_at (datetime): Soft delete timestamp (null if active)

    Indices:
        - payroll_id: Fast user lookups
        - updated_at (desc): Recent conversations first
        - (payroll_id, updated_at): Compound index for list_conversations()
    """

    meta = {
        'collection': 'chat_conversations',
        'indexes': [
            'payroll_id',
            '-updated_at',  # Descending for recent-first sorting
            ('payroll_id', '-updated_at'),  # Compound index for efficiency
        ]
    }

    # Identifiers
    payroll_id = StringField(required=True, max_length=50)
    persona_id = StringField(required=True, max_length=100)

    # Messages (embedded documents)
    messages = ListField(EmbeddedDocumentField(ChatMessage), default=list)

    # Timestamps
    created_at = DateTimeField(default=datetime.utcnow, required=True)
    updated_at = DateTimeField(default=datetime.utcnow, required=True)
    deleted_at = DateTimeField(null=True)  # Soft delete support

    def add_message(self, role: str, content: str, metadata: dict = None):
        """
        Append a message to the conversation and update timestamp.

        Args:
            role: 'user' or 'assistant'
            content: Message text
            metadata: Optional dict with RAG sources, latency, etc.

        Returns:
            ChatMessage: The created message
        """
        # TODO: Implement in 04-backend-ai
        message = ChatMessage(
            role=role,
            content=content,
            timestamp=datetime.utcnow(),
            metadata=metadata or {}
        )
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
        self.save()
        return message

    def to_summary(self) -> dict:
        """
        Return conversation summary without full message history.

        Used for list_conversations() to avoid loading all messages.

        Returns:
            dict: Conversation summary with last message preview
        """
        # TODO: Implement in 04-backend-ai
        last_message = self.messages[-1] if self.messages else None
        return {
            'id': str(self.id),
            'persona_id': self.persona_id,
            'last_message': {
                'role': last_message.role,
                'content': last_message.content[:100] + "..." if len(last_message.content) > 100 else last_message.content,
                'timestamp': last_message.timestamp.isoformat()
            } if last_message else None,
            'message_count': len(self.messages),
            'updated_at': self.updated_at.isoformat()
        }

    def to_dict(self) -> dict:
        """
        Convert conversation to dictionary with full message history.

        Returns:
            dict: Complete conversation data for API responses
        """
        # TODO: Implement in 04-backend-ai
        return {
            'id': str(self.id),
            'payroll_id': self.payroll_id,
            'persona_id': self.persona_id,
            'messages': [msg.to_dict() for msg in self.messages],
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

    def __str__(self):
        """String representation of conversation."""
        return f"Conversation({self.persona_id}, {len(self.messages)} messages)"
