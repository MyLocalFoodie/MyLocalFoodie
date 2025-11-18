# app/extensions/maestro_vector.py
# -*- coding: utf-8 -*-
"""
Maestro Vector + Memory Layer

Adds:
- Pymongo client alongside existing MongoEngine connection
- Collections for:
    * maestro_embeddings  (RAG knowledge)
    * maestro_chat_memory (short/long term memory)
- Helper to create Atlas Vector Search index for Maestro
"""

from __future__ import annotations

logger = logging.getLogger(__name__)

import logging

import os
import time
from typing import List, Dict, Any, Optional

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.operations import SearchIndexModel

# ---------------------------------------------------------------------------
# Environment / Connection
# ---------------------------------------------------------------------------

MONGODB_URI = os.getenv("MONGODB_URI")  # same as your MongoEngine URI / Atlas URI
MAESTRO_DB_NAME = os.getenv("MAESTRO_VECTOR_DB", "maestro_vector_db")

# Embedding model dims:
# - text-embedding-3-small: 1536
# - text-embedding-3-large: 3072
EMBEDDING_MODEL = os.getenv("MAESTRO_EMBEDDING_MODEL", "text-embedding-3-small")
EMBEDDING_DIMENSIONS = int(os.getenv("MAESTRO_EMBEDDING_DIMENSIONS", "1536"))

VECTOR_INDEX_NAME = os.getenv("MAESTRO_VECTOR_INDEX_NAME", "maestro_vector_index")
VECTOR_PATH = "embedding"  # field in docs holding the embedding

_mongo_client: Optional[MongoClient] = None
_vector_collection: Optional[Collection] = None
_memory_collection: Optional[Collection] = None


def get_mongo_client() -> MongoClient:
    global _mongo_client
    if _mongo_client is None:
        if not MONGODB_URI:
            raise RuntimeError("MONGODB_URI not set for maestro vector search.")
        _mongo_client = MongoClient(MONGODB_URI)
    return _mongo_client


def get_vector_collection() -> Collection:
    global _vector_collection
    if _vector_collection is None:
        client = get_mongo_client()
        db = client[MAESTRO_DB_NAME]
        _vector_collection = db["maestro_embeddings"]
    return _vector_collection


def get_memory_collection() -> Collection:
    global _memory_collection
    if _memory_collection is None:
        client = get_mongo_client()
        db = client[MAESTRO_DB_NAME]
        _memory_collection = db["maestro_chat_memory"]
    return _memory_collection


# ---------------------------------------------------------------------------
# Vector Search Index (Atlas Vector Search)
# ---------------------------------------------------------------------------

def ensure_maestro_vector_index(poll: bool = True, poll_interval: int = 5) -> None:
    """
    Create (or verify) Atlas Vector Search index for Maestro.

    Safe to call on startup or from a CLI task.
    """
    coll = get_vector_collection()
    index_name = VECTOR_INDEX_NAME

    model = SearchIndexModel(
        definition={
            "fields": [
                {
                    "type": "vector",
                    "path": VECTOR_PATH,
                    "numDimensions": EMBEDDING_DIMENSIONS,
                    "similarity": "cosine",
                }
            ]
        },
        name=index_name,
        type="vectorSearch",
    )

    try:
        coll.create_search_index(model=model)
    except Exception as exc:  # index may already exist
        # You can log this if you want; keeping silent is fine in production
        # print(f"Vector index create_search_index error: {exc}")
        pass

    if not poll:
        return

    # Poll until index is queryable
    while True:
        indices = list(coll.list_search_indexes(index_name))
        if indices and indices[0].get("queryable") is True:
            break
        time.sleep(poll_interval)
