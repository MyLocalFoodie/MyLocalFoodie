# app/api/v1/chatbot/__init__.py
# -*- coding: utf-8 -*-
"""
Chatbot module with multi-agent orchestration support
"""

from .persona_loader import PersonaLoader, PersonaDefinition
from .task_classifier import TaskClassifier, TaskClassification
from .multi_agent_orchestrator import (
    MultiAgentOrchestrator,
    AgentExecution,
    OrchestrationResult
)
from .responses import (
    ChatMessage,
    ChatResponse,
    ToolCall,
    generate_response,
    build_system_message,
    build_user_message,
    build_assistant_message,
    messages_to_openai,
    normalize_openai_response
)
from .conversation_logger import (
    ConversationLogger,
    store_multi_agent_execution,
    load_session_context
)

__all__ = [
    # Persona management
    "PersonaLoader",
    "PersonaDefinition",
    # Task classification
    "TaskClassifier",
    "TaskClassification",
    # Multi-agent orchestration
    "MultiAgentOrchestrator",
    "AgentExecution",
    "OrchestrationResult",
    # Response generation
    "ChatMessage",
    "ChatResponse",
    "ToolCall",
    "generate_response",
    "build_system_message",
    "build_user_message",
    "build_assistant_message",
    "messages_to_openai",
    "normalize_openai_response",
    # Conversation logging
    "ConversationLogger",
    "store_multi_agent_execution",
    "load_session_context",
]

__version__ = "2.0.0"