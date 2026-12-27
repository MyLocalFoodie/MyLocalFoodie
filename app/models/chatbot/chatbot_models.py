# -*- coding: utf-8 -*-
"""
app/models/chatbot/chatbot_models.py

MongoEngine models for chatbot conversation storage and multi-agent execution tracking.

These models replace JSON file-based logging with proper database persistence,
enabling advanced analytics, session management, and multi-agent orchestration tracking.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

import mongoengine as me


# ======================================================================
# Embedded Documents
# ======================================================================

class ConversationMessage(me.EmbeddedDocument):
    """
    Represents a single message in a conversation (user or assistant).
    """
    meta = {"strict": False}

    role = me.StringField(required=True, choices=["user", "assistant", "system"])
    content = me.StringField(required=True)
    timestamp = me.DateTimeField(default=datetime.utcnow)
    persona = me.StringField()  # Active persona when message was sent
    sources = me.ListField(me.DictField(), default=list)  # Web pages the answer cites: url, title

    # Multi-agent execution metadata (populated for assistant messages)
    agents_used = me.ListField(me.StringField(), default=list)
    execution_type = me.StringField(
        choices=["single_agent", "multi_agent", "orchestrated"],
        default="single_agent"
    )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format for API responses."""
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "persona": self.persona,
            "agents_used": self.agents_used,
            "execution_type": self.execution_type
        }


class MultiAgentExecution(me.EmbeddedDocument):
    """
    Detailed tracking of multi-agent orchestration execution.
    Used for performance analysis, debugging, and optimization.
    """
    meta = {"strict": False}

    timestamp = me.DateTimeField(default=datetime.utcnow)
    task_type = me.StringField()  # e.g., "code_review", "feature_development"
    agents_used = me.ListField(me.StringField(), default=list)
    execution_phases = me.ListField(me.DictField(), default=list)  # Phase-by-phase breakdown
    token_usage = me.IntField(default=0)
    execution_time_ms = me.IntField(default=0)
    success = me.BooleanField(default=True)
    output_quality_score = me.FloatField(default=0.0)
    error_message = me.StringField()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format."""
        return {
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "task_type": self.task_type,
            "agents_used": self.agents_used,
            "execution_phases": self.execution_phases,
            "token_usage": self.token_usage,
            "execution_time_ms": self.execution_time_ms,
            "success": self.success,
            "output_quality_score": self.output_quality_score,
            "error_message": self.error_message
        }


# ======================================================================
# Main Document
# ======================================================================

class ChatSession(me.Document):
    """
    Represents a complete chat session with all messages and metadata.

    Indexes:
        - session_id: unique identifier for fast lookups
        - updated_at: for querying recent/active sessions
        - user_id: for per-user session retrieval
    """
    meta = {
        "collection": "chat_sessions",
        "strict": False,
        "indexes": [
            {"fields": ["session_id"], "unique": True},
            {"fields": ["-updated_at"]},
            {"fields": ["user_id"]},
            {"fields": ["active_persona"]},
        ]
    }

    # Core identification
    session_id = me.StringField(required=True, unique=True)
    user_id = me.StringField()  # Optional: link to authenticated user

    # Session metadata
    active_persona = me.StringField()  # Current persona in use
    created_at = me.DateTimeField(default=datetime.utcnow)
    updated_at = me.DateTimeField(default=datetime.utcnow)

    # Conversation data
    messages = me.EmbeddedDocumentListField(ConversationMessage, default=list)
    message_count = me.IntField(default=0)

    # Multi-agent tracking
    multi_agent_executions = me.EmbeddedDocumentListField(MultiAgentExecution, default=list)

    # Usage metrics
    total_tokens_used = me.IntField(default=0)

    # Flexible metadata storage
    metadata = me.DictField(default=dict)

    def clean(self):
        """Validation before save."""
        if not self.session_id:
            raise me.ValidationError("session_id is required")

        # Auto-update message_count
        self.message_count = len(self.messages)

        # Update timestamp
        self.updated_at = datetime.utcnow()

    def to_dict(self, include_messages: bool = True, message_limit: int = None) -> Dict[str, Any]:
        """
        Convert to dictionary format for API responses.

        Args:
            include_messages: Whether to include full message history
            message_limit: Limit number of messages returned (most recent)
        """
        result = {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "active_persona": self.active_persona,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "message_count": self.message_count,
            "total_tokens_used": self.total_tokens_used,
            "metadata": self.metadata or {}
        }

        if include_messages:
            messages = self.messages
            if message_limit and len(messages) > message_limit:
                messages = messages[-message_limit:]
            result["messages"] = [msg.to_dict() for msg in messages]

        return result

    def get_recent_messages(self, limit: int = 10) -> List[ConversationMessage]:
        """Get the most recent N messages."""
        return self.messages[-limit:] if self.messages else []

    def add_message(self, role: str, content: str, **kwargs) -> ConversationMessage:
        """
        Add a message to the session.

        Args:
            role: 'user', 'assistant', or 'system'
            content: Message content
            **kwargs: Additional fields (persona, agents_used, etc.)

        Returns:
            The created ConversationMessage
        """
        msg = ConversationMessage(role=role, content=content, **kwargs)
        self.messages.append(msg)
        self.message_count = len(self.messages)
        self.updated_at = datetime.utcnow()
        return msg

    def __repr__(self):
        return f"<ChatSession {self.session_id} ({self.message_count} messages)>"
