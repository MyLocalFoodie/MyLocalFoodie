# app/api/v1/chatbot/services/maestro_agent/tools.py
# -*- coding: utf-8 -*-
"""
Tools used by the Maestro agent:
- maestro_vector_search: MongoDB Vector Search over Maestro knowledge base
- maestro_calculator:   safe calculator for numeric queries

Configuration and clients are sourced from:
    app.api.v1.chatbot.services.maestro_agent.config_from_registry
which itself is backed by app.config.chatbot.maestro_config.
"""

from __future__ import annotations

from typing import Any, Dict, List

from pymongo.collection import Collection

from .config_from_registry import (
    voyage_client,
    rag_vector_collection,
    RAG_VECTOR_INDEX_NAME,
    RAG_VECTOR_PATH,
    RAG_VECTOR_EXACT,
    RAG_VECTOR_LIMIT_DEFAULT,
    RAG_EMBEDDING_MODEL,
)


# ---------------------------------------------------------------------------
# Embedding helper
# ---------------------------------------------------------------------------

def get_embedding(data: str, input_type: str = "document") -> List[float]:
    """
    Generate a single embedding vector for the given text.

    Uses Voyage embedding model defined in Maestro config. The underlying
    index definition should match the dimensionality of this model
    (e.g., 1024 for `voyage-3-large`).
    """
    if not data:
        raise ValueError("Cannot generate embedding for empty text.")

    embeddings = voyage_client.embed(
        [data],
        model=RAG_EMBEDDING_MODEL,
        input_type=input_type,
    ).embeddings

    if not embeddings or not embeddings[0]:
        raise RuntimeError("Voyage embedding API returned no embeddings.")

    return embeddings[0]


# ---------------------------------------------------------------------------
# Vector search tool
# ---------------------------------------------------------------------------

def maestro_vector_search(
    user_input: str,
    collection: Collection = rag_vector_collection,
    *,
    index_name: str | None = None,
    path: str | None = None,
    limit: int | None = None,
    exact: bool | None = None,
) -> List[Dict[str, Any]]:
    """
    Vector search over Maestro's knowledge base (MongoDB vectorSearch).

    Config defaults:
        index_name: RAG_VECTOR_INDEX_NAME  (e.g. "vector_index")
        path:       RAG_VECTOR_PATH        (e.g. "embedding")
        exact:      RAG_VECTOR_EXACT       (True/False)
        limit:      RAG_VECTOR_LIMIT_DEFAULT

    Returns:
        A list of documents with at least a 'text' field containing the
        retrieved context.
    """
    if not user_input or not user_input.strip():
        return []

    index_name = index_name or RAG_VECTOR_INDEX_NAME
    path = path or RAG_VECTOR_PATH
    exact = RAG_VECTOR_EXACT if exact is None else exact

    if limit is None:
        limit = RAG_VECTOR_LIMIT_DEFAULT
    limit = max(1, min(25, int(limit)))

    query_embedding = get_embedding(user_input)

    pipeline = [
        {
            "$vectorSearch": {
                "index": index_name,
                "queryVector": query_embedding,
                "path": path,
                "exact": exact,
                "limit": limit,
            }
        },
        {
            "$project": {
                "_id": 0,
                "text": 1,
            }
        },
    ]

    results = collection.aggregate(pipeline)
    return list(results)


# ---------------------------------------------------------------------------
# Calculator tool
# ---------------------------------------------------------------------------

def maestro_calculator(expression: str) -> str:
    """
    Simple calculator for arithmetic expressions.

    NOTE:
    - Intentionally limited to numeric + basic operators.
    - Avoids arbitrary eval via a restricted namespace.
    """
    if not expression or not expression.strip():
        return "Error: empty expression."

    allowed_chars = "0123456789.+-*/()% "
    if any(ch not in allowed_chars for ch in expression):
        return "Error: unsupported characters in expression."

    try:
        # Restricted eval: no built-ins, no globals
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as exc:  # pragma: no cover - defensive
        return f"Error: {exc}"
