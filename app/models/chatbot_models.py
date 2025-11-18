# -*- coding: utf-8 -*-
"""
app/models/chatbot_models.py

Maestro Chat System Models (MongoEngine)

This module implements the data models for the multi-agent chat orchestration system
as defined in maestro-chat-orchestrator.md. It provides structured storage for chat
sessions, conversation messages, and multi-agent execution tracking.

Models
------
- MultiAgentExecution: Embedded document tracking individual multi-agent task executions
- ConversationMessage: Embedded document representing individual messages in a conversation
- ChatSession: Root document managing complete chat sessions with history and metrics

Assumptions
-----------
- All timestamps stored in UTC (datetime.utcnow)
- Token usage and execution times tracked for performance monitoring
- Session IDs are unique and externally generated
- Messages and executions are embedded within sessions for efficient querying
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

import mongoengine as me
from bson import ObjectId


# ======================================================================
# Embedded models
# ======================================================================


class MultiAgentExecution(me.EmbeddedDocument):
    """
    Tracks a single multi-agent task execution within a chat session.

    This embedded document captures the complete lifecycle of a multi-agent
    orchestration, including which agents were used, execution phases,
    performance metrics, and outcome quality scores.

    Attributes
    ----------
    timestamp : datetime
        When this execution was initiated (UTC)
    task_type : str
        The type of task being executed (e.g., 'code_review', 'feature_implementation')
    agents_used : list[str]
        List of agent identifiers that participated in this execution
    execution_phases : list[dict]
        Sequence of execution phases with phase-specific metadata
    token_usage : int
        Total tokens consumed during this execution
    execution_time_ms : int
        Total execution time in milliseconds
    success : bool
        Whether the execution completed successfully
    output_quality_score : float
        Quality score of the output (0.0 to 1.0)
    error_message : str, optional
        Error message if execution failed
    """

    meta = {"strict": False}

    timestamp = me.DateTimeField(required=True, default=datetime.utcnow)
    task_type = me.StringField(required=True, min_length=1, max_length=100)
    agents_used = me.ListField(me.StringField(max_length=100), default=list)
    execution_phases = me.ListField(me.DictField(), default=list)
    token_usage = me.IntField(default=0, min_value=0)
    execution_time_ms = me.IntField(default=0, min_value=0)
    success = me.BooleanField(default=True)
    output_quality_score = me.FloatField(default=0.0, min_value=0.0, max_value=1.0)
    error_message = me.StringField(required=False, null=True)


class ConversationMessage(me.EmbeddedDocument):
    """
    Represents a single message in a chat conversation.

    Messages can be from the user, assistant, or system, and may involve
    single or multiple agents. Each message tracks its role, content, and
    execution metadata for comprehensive conversation analysis.

    Attributes
    ----------
    timestamp : datetime
        When this message was created (UTC)
    role : str
        Message role: 'user', 'assistant', or 'system'
    content : str
        The actual message content/text
    persona : str, optional
        Active persona context when message was created
    agents_used : list[str]
        List of agent identifiers used to generate this message
    execution_type : str, optional
        Type of execution: 'single_agent' or 'multi_agent'
    token_count : int
        Number of tokens in this message
    """

    meta = {"strict": False}

    timestamp = me.DateTimeField(required=True, default=datetime.utcnow)
    role = me.StringField(
        required=True,
        choices=['user', 'assistant', 'system'],
        max_length=20
    )
    content = me.StringField(required=True, min_length=1)
    persona = me.StringField(required=False, null=True, max_length=100)
    agents_used = me.ListField(me.StringField(max_length=100), default=list)
    execution_type = me.StringField(
        required=False,
        null=True,
        choices=['single_agent', 'multi_agent'],
        max_length=20
    )
    token_count = me.IntField(default=0, min_value=0)


# ======================================================================
# Root document
# ======================================================================


class ChatSession(me.Document):
    """
    Root document representing a complete chat session.

    A chat session encompasses all conversation messages, multi-agent executions,
    and metadata for a user's interaction with the maestro chat system. Sessions
    track active personas, token usage, and provide efficient access patterns
    through strategic indexing.

    Attributes
    ----------
    session_id : str
        Unique identifier for this chat session
    user_id : str, optional
        Identifier of the user owning this session
    created_at : datetime
        When this session was created (UTC)
    updated_at : datetime
        When this session was last updated (UTC)
    active_persona : str, optional
        Currently active persona for this session
    messages : list[ConversationMessage]
        Chronological list of all messages in this session
    multi_agent_executions : list[MultiAgentExecution]
        List of all multi-agent executions in this session
    total_tokens_used : int
        Cumulative token usage across entire session
    message_count : int
        Total number of messages in this session
    metadata : dict
        Additional session metadata (tags, preferences, etc.)

    Indexes
    -------
    - session_id: Single field index for fast session lookup
    - user_id: Single field index for user-level queries
    - created_at: Single field index for time-based queries
    - (session_id, created_at): Unique compound index preventing duplicates
    """

    meta = {
        "collection": "chat_sessions",
        "strict": False,
        "indexes": [
            {"fields": ["session_id"], "unique": True, "sparse": False},
            {"fields": ["user_id"], "sparse": True},
            {"fields": ["created_at"], "sparse": False},
            {"fields": ["session_id", "created_at"], "unique": True, "sparse": False},
        ],
    }

    id = me.ObjectIdField(primary_key=True, default=ObjectId)

    # Session identity
    session_id = me.StringField(required=True, unique=True, min_length=1, max_length=200)
    user_id = me.StringField(required=False, null=True, max_length=200)

    # Timestamps
    created_at = me.DateTimeField(required=True, default=datetime.utcnow)
    updated_at = me.DateTimeField(required=True, default=datetime.utcnow)

    # Active context
    active_persona = me.StringField(required=False, null=True, max_length=100)

    # Embedded collections
    messages = me.EmbeddedDocumentListField(ConversationMessage, default=list)
    multi_agent_executions = me.EmbeddedDocumentListField(MultiAgentExecution, default=list)

    # Metrics
    total_tokens_used = me.IntField(default=0, min_value=0)
    message_count = me.IntField(default=0, min_value=0)

    # Additional metadata
    metadata = me.DictField(default=dict)

    # -----------------------
    # Lifecycle methods
    # -----------------------

    def save(self, *args, **kwargs):
        """
        Override save to automatically update the updated_at timestamp.
        """
        if not kwargs.get("clean", True):
            kwargs["clean"] = True
        self.updated_at = datetime.utcnow()
        return super().save(*args, **kwargs)

    def clean(self) -> None:
        """
        Validate document state before saving.
        """
        # Ensure message_count matches actual message list length
        if self.messages is not None:
            expected_count = len(self.messages)
            if self.message_count != expected_count:
                # Auto-correct on save rather than raising error
                self.message_count = expected_count

    # -----------------------
    # Convenience methods
    # -----------------------

    def add_message(
        self,
        role: str,
        content: str,
        persona: Optional[str] = None,
        agents_used: Optional[List[str]] = None,
        execution_type: Optional[str] = None,
        token_count: int = 0
    ) -> ConversationMessage:
        """
        Add a new message to this session.

        Parameters
        ----------
        role : str
            Message role ('user', 'assistant', or 'system')
        content : str
            Message content
        persona : str, optional
            Active persona context
        agents_used : list[str], optional
            Agents used to generate this message
        execution_type : str, optional
            Execution type ('single_agent' or 'multi_agent')
        token_count : int
            Token count for this message

        Returns
        -------
        ConversationMessage
            The newly created message
        """
        message = ConversationMessage(
            timestamp=datetime.utcnow(),
            role=role,
            content=content,
            persona=persona or self.active_persona,
            agents_used=agents_used or [],
            execution_type=execution_type,
            token_count=token_count
        )
        self.messages.append(message)
        self.message_count += 1
        self.total_tokens_used += token_count
        self.updated_at = datetime.utcnow()
        return message

    def add_execution(
        self,
        task_type: str,
        agents_used: List[str],
        execution_phases: Optional[List[Dict[str, Any]]] = None,
        token_usage: int = 0,
        execution_time_ms: int = 0,
        success: bool = True,
        output_quality_score: float = 0.0,
        error_message: Optional[str] = None
    ) -> MultiAgentExecution:
        """
        Add a new multi-agent execution record to this session.

        Parameters
        ----------
        task_type : str
            Type of task executed
        agents_used : list[str]
            List of agents involved
        execution_phases : list[dict], optional
            Execution phase details
        token_usage : int
            Tokens consumed
        execution_time_ms : int
            Execution time in milliseconds
        success : bool
            Whether execution succeeded
        output_quality_score : float
            Quality score (0.0 to 1.0)
        error_message : str, optional
            Error message if failed

        Returns
        -------
        MultiAgentExecution
            The newly created execution record
        """
        execution = MultiAgentExecution(
            timestamp=datetime.utcnow(),
            task_type=task_type,
            agents_used=agents_used or [],
            execution_phases=execution_phases or [],
            token_usage=token_usage,
            execution_time_ms=execution_time_ms,
            success=success,
            output_quality_score=output_quality_score,
            error_message=error_message
        )
        self.multi_agent_executions.append(execution)
        self.total_tokens_used += token_usage
        self.updated_at = datetime.utcnow()
        return execution

    # -----------------------
    # Serialization helpers
    # -----------------------

    def to_dict(self, include_id: bool = True) -> Dict[str, Any]:
        """
        Convert this document to a JSON-friendly dictionary.

        Parameters
        ----------
        include_id : bool
            Whether to include the MongoDB _id field

        Returns
        -------
        dict
            Dictionary representation of this session
        """
        d: Dict[str, Any] = {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "active_persona": self.active_persona,
            "messages": [msg.to_mongo().to_dict() for msg in (self.messages or [])],
            "multi_agent_executions": [
                exe.to_mongo().to_dict() for exe in (self.multi_agent_executions or [])
            ],
            "total_tokens_used": self.total_tokens_used,
            "message_count": self.message_count,
            "metadata": dict(self.metadata or {}),
        }
        if include_id:
            d["_id"] = str(self.id)
        return d

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ChatSession":
        """
        Create a ChatSession instance from a dictionary payload.

        Parameters
        ----------
        payload : dict
            Dictionary containing session data

        Returns
        -------
        ChatSession
            New instance populated with payload data
        """
        payload = dict(payload or {})
        _id = payload.pop("_id", None)
        if _id is not None and not isinstance(_id, ObjectId):
            try:
                _id = ObjectId(_id)
            except Exception:
                _id = None
        return cls(id=_id, **payload)


__all__ = [
    "MultiAgentExecution",
    "ConversationMessage",
    "ChatSession",
]


# ======================================================================
# Blueprint metadata for auto-registration
# ======================================================================

AUTO_REGISTER = {
    "enabled": True,
    "module": __name__,
    "models": ["ChatSession"],
}


def register_models(app=None, registry=None) -> bool:
    """
    Register this module's models with the global ModelRegistry.

    Usage patterns:
        # Framework-driven (preferred)
        auto_register.import_and_register(...)  # calls register_models(app=current_app)

        # Manual
        from app.registries.models.models_registry import get_registry
        reg = get_registry(current_app)
        register_models(app=current_app, registry=reg)

    Parameters
    ----------
    app : Flask application instance, optional
        Flask app to retrieve registry from
    registry : ModelRegistry instance, optional
        Direct registry instance to use

    Returns
    -------
    bool
        True if registration succeeded, False otherwise
    """
    try:
        if registry is None and app is not None:
            from app.registries.models.models_registry import get_registry
            registry = get_registry(app)

        if registry is None:
            # No-op if the registry isn't available yet
            return False

        # Register declared models
        for name in AUTO_REGISTER.get("models", []):
            cls = globals().get(name)
            if isinstance(cls, type):
                registry.register(name, cls)
        return True
    except Exception:
        # Fail closed (don't break startup); caller can inspect logs
        import logging
        logging.getLogger(__name__).exception("Failed to register chatbot models")
        return False
