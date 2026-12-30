# app/api/v1/chatbot/conversation_logger.py
# -*- coding: utf-8 -*-
"""
Conversation logging with MongoEngine backend.

Migration from JSON file storage to MongoDB for improved scalability,
querying capabilities, and multi-agent execution tracking.

Backward Compatibility:
    - Maintains ConversationLogger class interface
    - log_turn() method preserved with flexible signature handling
    - Supports both old (session_id-based) and new (persona/metadata) calling patterns
"""

from app.clock import utc_naive
import logging
from datetime import timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path

try:
    from flask import current_app
except Exception:  # pragma: no cover
    current_app = None  # type: ignore

from app.models.chatbot import ChatSession, ConversationMessage, MultiAgentExecution


class ConversationLogger:
    """
    Handles conversation logging and retrieval using MongoEngine models.

    Replaces JSON file-based logging with MongoDB storage while maintaining
    backward compatibility with existing code.

    New Features:
        - MongoDB persistence for scalability
        - Multi-agent execution tracking
        - Session history retrieval with filtering
        - Active session queries

    Usage:
        # As instance method:
        logger = ConversationLogger()
        logger.log_turn(user_message="Hi", bot_response="Hello", session_id="123")

        # As class method (backward compatibility):
        ConversationLogger.log_turn(channel="chat", user_message="Hi", assistant_message="Hello")
    """

    # Shared logger for class method usage
    _shared_logger = logging.getLogger(__name__)

    def __init__(self, log_dir: str | None = None) -> None:
        """
        Initialize conversation logger.

        Args:
            log_dir: Kept for backward compatibility but not used.
                    MongoDB storage doesn't require filesystem paths.
        """
        # Keep log_dir for backward compatibility but don't use it
        self.log_dir = Path(log_dir) if log_dir else None
        self.logger = logging.getLogger(__name__)

    # ------------------------------------------------------------------ #
    # Core turn logging
    # ------------------------------------------------------------------ #

    @classmethod
    def log_turn(
        cls,
        user_message: str = None,
        bot_response: str = None,
        session_id: str = None,
        # Existing parameters
        channel: str = None,
        persona: str = None,
        assistant_message: str = None,
        meta: Dict[str, Any] = None,
        metadata: Dict[str, Any] = None,
        # New optional parameters (non-breaking)
        token_usage: Dict[str, int] | None = None,
        model: str | None = None,
        temperature: float | None = None,
        user_id: str | None = None,
    ) -> Optional[ChatSession]:
        """
        Log a conversation turn with flexible parameter handling.

        Supports both old and new calling patterns:
            Old: log_turn(user_message, bot_response, session_id)
            New: log_turn(channel=X, persona=Y, user_message=Z, assistant_message=W, meta={...})

        Args:
            user_message: User's input message
            bot_response: Bot's response (alias: assistant_message)
            session_id: Session identifier (or use channel as fallback)
            channel: Session channel/identifier
            persona: Active persona identifier
            assistant_message: Bot's response (alternative parameter name)
            meta: Metadata dictionary (merged with metadata parameter)
            metadata: Additional metadata
            token_usage: Optional token usage dict from the model:
                {
                  "prompt_tokens": int,
                  "completion_tokens": int,
                  "total_tokens": int
                }
            model: Model name used for this turn
            temperature: Sampling temperature used
            user_id: Optional user identifier to attach to the session

        Returns:
            ChatSession object if successful, None on error
        """
        try:
            # Parameter normalization for backward compatibility
            # NOTE: to get distinct chats, the caller should pass a unique
            # session_id per conversation. `channel` is treated as a fallback.
            session_id = session_id or channel or "default"
            bot_response = bot_response or assistant_message or ""
            user_message = user_message or ""

            # Merge metadata
            combined_metadata: Dict[str, Any] = {}
            if meta:
                combined_metadata.update(meta)
            if metadata:
                combined_metadata.update(metadata)

            # Fold in model / temperature / tokens into metadata for storage
            if model is not None:
                combined_metadata.setdefault("model", model)
            if temperature is not None:
                combined_metadata.setdefault("temperature", temperature)
            if token_usage:
                combined_metadata.setdefault("token_usage_last_turn", token_usage)

            return cls.store_conversation(
                session_id=session_id,
                user_message=user_message,
                bot_response=bot_response,
                persona=persona,
                metadata=combined_metadata,
                token_usage=token_usage,
                model=model,
                temperature=temperature,
                user_id=user_id,
            )

        except Exception as e:
            cls._shared_logger.error(f"Error in log_turn: {e}", exc_info=True)
            return None

    @classmethod
    def store_conversation(
        cls,
        session_id: str,
        user_message: str,
        bot_response: str,
        persona: str = None,
        metadata: Dict[str, Any] | None = None,
        token_usage: Dict[str, int] | None = None,
        model: str | None = None,
        temperature: float | None = None,
        user_id: str | None = None,
    ) -> Optional[ChatSession]:
        """
        Store a conversation turn in MongoDB.

        Args:
            session_id: Unique session identifier
            user_message: User's message
            bot_response: Bot's response
            persona: Active persona identifier
            metadata: Additional metadata (agents_used, execution_type, etc.)
            token_usage: Optional token usage dict from the model
            model: Model name used for this turn
            temperature: Sampling temperature used
            user_id: Optional user identifier

        Returns:
            Updated ChatSession object or None on error
        """
        try:
            # Get or create session
            session = ChatSession.objects(session_id=session_id).first()

            if not session:
                session = ChatSession(
                    session_id=session_id,
                    active_persona=persona,
                )

            # Attach user_id when first known
            if user_id and not getattr(session, "user_id", None):
                session.user_id = user_id

            # Update active persona if changed
            if persona and session.active_persona != persona:
                session.active_persona = persona

            # Token usage
            tokens_total = 0
            if token_usage:
                tokens_total = int(token_usage.get("total_tokens", 0) or 0)

            # Create message objects
            user_msg = ConversationMessage(
                role="user",
                content=user_message,
                persona=persona,
            )

            # Extract per-turn agent metadata for assistant if present
            agents_used = (metadata or {}).get("agents_used", []) if metadata else []
            execution_type = (
                (metadata or {}).get("execution_type", "single_agent")
                if metadata
                else "single_agent"
            )

            assistant_msg = ConversationMessage(
                role="assistant",
                content=bot_response,
                persona=persona,
                agents_used=agents_used,
                execution_type=execution_type,
            )

            # Append messages
            session.messages.append(user_msg)
            session.messages.append(assistant_msg)

            # Update counters
            session.message_count = len(session.messages)
            session.updated_at = utc_naive()

            # Total tokens
            try:
                current_total = getattr(session, "total_tokens_used", 0) or 0
                session.total_tokens_used = current_total + tokens_total
            except Exception:
                # If field missing for some reason, fail soft
                pass

            # Update metadata (session-level)
            if metadata:
                if not session.metadata:
                    session.metadata = {}
                session.metadata.update(metadata)

            # Ensure model / temperature are visible under metadata as well
            if model is not None:
                if not session.metadata:
                    session.metadata = {}
                session.metadata["model"] = model
            if temperature is not None:
                if not session.metadata:
                    session.metadata = {}
                session.metadata["temperature"] = temperature

            session.save()

            cls._shared_logger.info(f"Conversation turn logged for session {session_id}")
            return session

        except Exception as e:
            if current_app:
                current_app.logger.error(f"Error storing conversation: {str(e)}", exc_info=True)
            else:
                cls._shared_logger.error(f"Error storing conversation: {str(e)}", exc_info=True)
            return None

    # ------------------------------------------------------------------ #
    # History + active sessions
    # ------------------------------------------------------------------ #

    @classmethod
    def get_session_history(cls, session_id: str, limit: int = 50) -> List[Dict]:
        """
        Retrieve conversation history for a session.

        Args:
            session_id: Session identifier
            limit: Maximum number of messages to return

        Returns:
            List of message dictionaries
        """
        try:
            session = ChatSession.objects(session_id=session_id).first()

            if not session:
                return []

            # Get last N messages
            messages = session.messages[-limit:] if limit else session.messages

            return [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat() if msg.timestamp else None,
                    "persona": msg.persona,
                    "agents_used": msg.agents_used,
                    "execution_type": msg.execution_type,
                }
                for msg in messages
            ]

        except Exception as e:
            if current_app:
                current_app.logger.error(f"Error retrieving session history: {str(e)}", exc_info=True)
            else:
                cls._shared_logger.error(f"Error retrieving session history: {str(e)}", exc_info=True)
            return []

    @classmethod
    def get_active_sessions(cls, user_id: str = None, hours: int = 24) -> List[ChatSession]:
        """
        Get active sessions within specified timeframe.

        Args:
            user_id: Optional user filter
            hours: Number of hours to look back

        Returns:
            List of ChatSession objects
        """
        cutoff_time = utc_naive() - timedelta(hours=hours)

        query = ChatSession.objects(updated_at__gte=cutoff_time)

        if user_id:
            query = query.filter(user_id=user_id)

        return list(query.order_by("-updated_at"))

    # Legacy compatibility method
    def get_conversation_log(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve the full conversation log for a given session ID.

        Legacy method maintained for backward compatibility.
        Returns data in the old JSON file format.

        Args:
            session_id: The unique identifier for the user session.

        Returns:
            The full conversation log as a list of entries.
        """
        try:
            session = ChatSession.objects(session_id=session_id).first()

            if not session:
                return []

            # Convert to old format
            return [
                {
                    "session_id": session_id,
                    "timestamp": msg.timestamp.isoformat() if msg.timestamp else None,
                    "user_message": msg.content if msg.role == "user" else None,
                    "bot_response": msg.content if msg.role == "assistant" else None,
                }
                for msg in session.messages
            ]

        except Exception as e:
            self.logger.error(f"Failed to read log for session {session_id}: {e}", exc_info=True)
            return []


# ====================================================================== #
# Multi-agent execution tracking (unchanged, but uses total_tokens_used) #
# ====================================================================== #

def store_multi_agent_execution(session_id: str, execution_details: Dict[str, Any]) -> Optional[MultiAgentExecution]:
    """
    Store multi-agent execution details for analysis and debugging.

    Extends existing session storage without breaking changes.

    Args:
        session_id: Session identifier
        execution_details: Dictionary containing execution metadata
            - task_type: Type of task executed
            - agents: List of agent names used
            - phases: Execution phase breakdown
            - tokens: Token usage
            - duration: Execution time in ms
            - success: Whether execution succeeded
            - quality_score: Output quality score (0-1)
            - error: Error message if failed

    Returns:
        Created MultiAgentExecution object or None on error
    """
    logger = logging.getLogger(__name__)

    try:
        session = ChatSession.objects(session_id=session_id).first()

        if not session:
            # Create new session if doesn't exist
            session = ChatSession(session_id=session_id)

        # Create multi-agent execution record
        execution = MultiAgentExecution(
            task_type=execution_details.get("task_type"),
            agents_used=execution_details.get("agents", []),
            execution_phases=execution_details.get("phases", []),
            token_usage=execution_details.get("tokens", 0),
            execution_time_ms=execution_details.get("duration", 0),
            success=execution_details.get("success", True),
            output_quality_score=execution_details.get("quality_score", 0.0),
            error_message=execution_details.get("error"),
        )

        # Append to session
        session.multi_agent_executions.append(execution)

        # Update token counter
        try:
            current_total = getattr(session, "total_tokens_used", 0) or 0
            session.total_tokens_used = current_total + int(execution_details.get("tokens", 0) or 0)
        except Exception:
            pass

        session.updated_at = utc_naive()
        session.save()

        logger.info(f"Multi-agent execution stored for session {session_id}")
        return execution

    except Exception as e:
        if current_app:
            current_app.logger.error(f"Error storing multi-agent execution: {str(e)}", exc_info=True)
        else:
            logger.error(f"Error storing multi-agent execution: {str(e)}", exc_info=True)
        return None


def load_session_context(session_id: str) -> Dict[str, Any]:
    """
    Load session context including recent messages and metadata.

    Useful for resuming conversations and maintaining context across
    multi-agent orchestrations.

    Args:
        session_id: Session identifier

    Returns:
        Dictionary with session context:
            - session_id: Session identifier
            - is_new: Whether this is a new session
            - user_id: User identifier (if set)
            - active_persona: Current persona
            - message_count: Total message count
            - total_tokens_used: Cumulative token usage
            - created_at: Session creation timestamp
            - updated_at: Last update timestamp
            - recent_messages: Last 10 messages
            - metadata: Session metadata
    """
    logger = logging.getLogger(__name__)

    try:
        session = ChatSession.objects(session_id=session_id).first()

        if not session:
            return {
                "session_id": session_id,
                "is_new": True,
                "message_count": 0,
                "recent_messages": [],
            }

        # Get last 10 messages for context
        recent_messages = session.messages[-10:] if session.messages else []

        return {
            "session_id": session_id,
            "is_new": False,
            "user_id": getattr(session, "user_id", None),
            "active_persona": session.active_persona,
            "message_count": session.message_count,
            "total_tokens_used": getattr(session, "total_tokens_used", 0),
            "created_at": session.created_at.isoformat() if session.created_at else None,
            "updated_at": session.updated_at.isoformat() if session.updated_at else None,
            "recent_messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat() if msg.timestamp else None,
                }
                for msg in recent_messages
            ],
            "metadata": session.metadata or {},
        }

    except Exception as e:
        if current_app:
            current_app.logger.error(f"Error loading session context: {str(e)}", exc_info=True)
        else:
            logger.error(f"Error loading session context: {str(e)}", exc_info=True)

        return {
            "session_id": session_id,
            "is_new": True,
            "error": str(e),
        }
