# app/api/v1/chatbot/services/maestro_tools.py
# -*- coding: utf-8 -*-
"""
Tools for Maestro agent:

- vector_search_tool: Atlas Vector Search over maestro_embeddings
- memory store / retrieve helpers: maestro_chat_memory
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Dict, Any, Literal, Optional

from app.extensions.maestro_vector import (
    get_vector_collection,
    get_memory_collection,
    VECTOR_INDEX_NAME,
    EMBEDDING_MODEL,
)
from openai import OpenAI

client = OpenAI()

Role = Literal["user", "assistant", "system"]


# ---------------------------------------------------------------------------
# Embedding helper
# ---------------------------------------------------------------------------

def get_query_embedding(text: str) -> List[float]:
    resp = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
    )
    return resp.data[0].embedding  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Vector Search Tool
# ---------------------------------------------------------------------------

def vector_search_tool(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Run Atlas Vector Search on maestro_embeddings and return top chunks.
    """
    coll = get_vector_collection()
    query_embedding = get_query_embedding(query)

    pipeline = [
        {
            "$vectorSearch": {
                "index": VECTOR_INDEX_NAME,
                "path": "embedding",
                "queryVector": query_embedding,
                "numCandidates": 200,
                "limit": limit,
            }
        },
        {
            "$project": {
                "_id": 0,
                "source_path": 1,
                "chunk_index": 1,
                "text": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]

    cursor = coll.aggregate(pipeline)
    return list(cursor)


# ---------------------------------------------------------------------------
# Memory: short+long term per-session
# ---------------------------------------------------------------------------

def store_chat_message(
    session_id: str,
    role: Role,
    content: str,
    persona: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    coll = get_memory_collection()
    doc: Dict[str, Any] = {
        "session_id": session_id,
        "role": role,
        "content": content,
        "persona": persona,
        "timestamp": datetime.utcnow(),
    }
    if metadata:
        doc["meta"] = metadata
    coll.insert_one(doc)


def retrieve_session_history(
    session_id: str,
    persona: Optional[str] = None,
    max_messages: int = 40,
) -> List[Dict[str, str]]:
    coll = get_memory_collection()
    query: Dict[str, Any] = {"session_id": session_id}
    if persona:
        query["persona"] = persona

    cursor = (
        coll.find(query)
        .sort("timestamp", 1)
        .limit(max_messages)
    )

    messages: List[Dict[str, str]] = []
    for msg in cursor:
        messages.append(
            {
                "role": msg["role"],
                "content": msg["content"],
            }
        )
    return messages
