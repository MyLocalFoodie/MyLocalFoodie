# app/api/v1/chatbot/services/voyage_search.py
# -*- coding: utf-8 -*-
"""
VoyageAI-backed vector search for Maestro.

- Uses embeddings in the `maestro_embeddings_voyage` collection
- Index name, dimensions, and model are configurable via environment variables
- Returns a formatted context block suitable to append to Maestro's system prompt
"""

from __future__ import annotations

import logging
import os
from typing import List, Dict, Any

from pymongo import MongoClient
from pymongo.collection import Collection

import voyageai


logger = logging.getLogger("voyage_search")

MONGODB_URI = os.getenv("MONGODB_URI")
MONGODB_DBNAME = os.getenv("MONGODB_DBNAME", os.getenv("MONGO_DBNAME", "MyCookBook"))

VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY")
VOYAGE_MODEL = os.getenv("VOYAGE_MODEL", "voyage-3-large")
VOYAGE_COLLECTION = os.getenv("VOYAGE_COLLECTION", "maestro_embeddings_voyage")
VOYAGE_VECTOR_INDEX_NAME = os.getenv("VOYAGE_VECTOR_INDEX_NAME", "voyage_vector_index")


def _get_mongo_collection() -> Collection:
    if not MONGODB_URI:
        raise RuntimeError("MONGODB_URI is not set")

    client = MongoClient(MONGODB_URI)
    db = client[MONGODB_DBNAME]
    return db[VOYAGE_COLLECTION]


def _get_voyage_client() -> voyageai.Client:
    if not VOYAGE_API_KEY:
        raise RuntimeError("VOYAGE_API_KEY is not set")
    return voyageai.Client(api_key=VOYAGE_API_KEY)


def embed_query(text: str) -> List[float]:
    """
    Embed a single query string via VoyageAI.

    Returns the embedding as a list[float].
    """
    client = _get_voyage_client()
    resp = client.embed(
        data=[text],
        model=VOYAGE_MODEL,
        input_type="query",
    )
    # SDK returns a list of vectors under .embeddings
    return resp.embeddings[0]


def vector_search(query: str, top_k: int = 8) -> List[Dict[str, Any]]:
    """
    Run a vector search over the maestro_embeddings_voyage collection.

    Returns a list of documents with their vectorSearchScore.
    """
    col = _get_mongo_collection()
    q_vec = embed_query(query)

    pipeline = [
        {
            "$vectorSearch": {
                "index": VOYAGE_VECTOR_INDEX_NAME,
                "queryVector": q_vec,
                "path": "embedding",
                "exact": True,
                "limit": top_k,
            }
        },
        {
            "$project": {
                "_id": 0,
                "text": 1,
                "source": 1,
                "path": 1,
                "section": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]

    results: List[Dict[str, Any]] = []
    for doc in col.aggregate(pipeline):
        results.append(doc)
    return results


def build_context_block(query: str, top_k: int = 8, max_chars: int = 4000) -> str:
    """
    Build a text block suitable to append to Maestro's system prompt.

    - Fetches top_k passages via vector search.
    - Concatenates them with simple headings and scores.
    - Truncates to max_chars to avoid blowing out tokens.
    """
    try:
        docs = vector_search(query, top_k=top_k)
    except Exception as exc:
        logger.warning("Voyage vector search failed for query=%r: %s", query, exc)
        return ""

    if not docs:
        return ""

    lines: List[str] = []
    lines.append("BEGIN RETRIEVED KNOWLEDGE (VoyageAI)")
    for idx, d in enumerate(docs, start=1):
        src = d.get("source") or d.get("path") or "unknown_source"
        score = d.get("score")
        score_str = f"{score:.4f}" if isinstance(score, (int, float)) else "n/a"
        text = str(d.get("text") or "").strip()
        if not text:
            continue
        lines.append(f"\n[Chunk {idx} | score={score_str} | source={src}]")
        lines.append(text)

    lines.append("\nEND RETRIEVED KNOWLEDGE")

    block = "\n".join(lines)
    if len(block) > max_chars:
        block = block[:max_chars] + "\n...[truncated VoyageAI context]"

    return block
