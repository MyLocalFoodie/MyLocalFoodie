# app/api/v1/chatbot/services/maestro_agent/memory.py
# -*- coding: utf-8 -*-
"""
Short-term memory for Maestro agent.

Backed by MongoDB collection configured through the Maestro config:
    - rag_memory_collection in maestro_config / ConfigRegistry

This module only cares about the collection object and does not
hardcode any DB names.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Dict

from .config_from_registry import rag_memory_collection


def store_chat_message(session_id: str, role: str, content: str) -> None:
    """
    Persist a single chat message into MongoDB.

    Roles are typically: "user", "assistant", or "system".
    """
    if not session_id:
        raise ValueError("session_id is required for chat memory.")
    if role not in {"user", "assistant", "system"}:
        raise ValueError(f"Unsupported role: {role}")

    doc = {
        "session_id": session_id,
        "role": role,
        "content": content,
        "timestamp": datetime.utcnow(),
    }
    rag_memory_collection.insert_one(doc)


def retrieve_session_history(session_id: str) -> List[Dict[str, str]]:
    """
    Retrieve ordered chat history for a session, mapped to OpenAI chat format.
    """
    if not session_id:
        return []

    cursor = rag_memory_collection.find({"session_id": session_id}).sort("timestamp", 1)
    messages: List[Dict[str, str]] = []

    for msg in cursor:
        messages.append(
            {
                "role": msg.get("role", "user"),
                "content": msg.get("content", ""),
            }
        )

    return messages
