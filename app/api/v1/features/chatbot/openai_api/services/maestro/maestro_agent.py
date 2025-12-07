# app/api/v1/chatbot/services/maestro_agent.py
# -*- coding: utf-8 -*-
"""
Maestro Agent — RAG orchestrator for the Maestro feature.

Responsibilities
- Embed the user query with the configured vector backend (OpenAI or VoyageAI).
- Run MongoDB Vector Search over the appropriate embeddings collection.
- Build a RAG-style prompt and call the OpenAI chat model to generate the reply.
- Keep a narrow, stable surface area via generate_maestro_response() so the
  maestro feature blueprint can treat this as an optional “agentic” upgrade.

Config (environment variables)
- MONGODB_URI                 : MongoDB connection string (already in .env)
- MONGODB_DBNAME / MONGO_DBNAME
                               : DB name (default: "MyCookBook")
- OPENAI_API_KEY              : OpenAI key (already in .env)
- OPENAI_MODEL                : Chat model (default: "gpt-4.1-mini")
- OPENAI_EMBEDDING_MODEL      : Embedding model (default: "text-embedding-3-large")
- VOYAGE_API_KEY              : VoyageAI key (for Voyage backend)
- VOYAGE_MODEL                : Voyage embedding model (default: "voyage-3-large")
- MAESTRO_EMBED_PROVIDER      : "openai", "voyage", or "hybrid" (default: "openai")
"""

from __future__ import annotations

import os
import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.errors import PyMongoError, OperationFailure

from openai import OpenAI

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

MONGODB_URI: str = os.getenv("MONGODB_URI", "")
DB_NAME: str = os.getenv("MONGODB_DBNAME") or os.getenv("MONGO_DBNAME") or "MyCookBook"

OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
OPENAI_EMBED_MODEL: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large")

VOYAGE_API_KEY: str = os.getenv("VOYAGE_API_KEY", "")
VOYAGE_MODEL: str = os.getenv("VOYAGE_MODEL", "voyage-3-large")

# "openai", "voyage", or "hybrid" (prefer Voyage if available)
EMBED_PROVIDER: str = os.getenv("MAESTRO_EMBED_PROVIDER", "openai").lower()

# Collections & index names
OPENAI_COLLECTION_NAME = "maestro_embeddings"
OPENAI_INDEX_NAME = "maestro_vector_index"

VOYAGE_COLLECTION_NAME = "maestro_embeddings_voyage"
VOYAGE_INDEX_NAME = "voyage_vector_index"  # created by voyage_ingest.py
VOYAGE_DIMENSIONS = 1024  # voyage-3-large → 1024 dims (for index creation, if ever needed)

# ---------------------------------------------------------------------------
# Clients
# ---------------------------------------------------------------------------

# OpenAI chat + embeddings client
_openai_client: Optional[OpenAI] = None
if OPENAI_API_KEY:
    _openai_client = OpenAI(api_key=OPENAI_API_KEY)
else:
    logger.warning("maestro_agent: OPENAI_API_KEY not set; agent cannot run.")


# Optional VoyageAI client (guarded import)
try:
    import voyageai  # type: ignore

    _voyage_client: Optional["voyageai.Client"] = None
    if VOYAGE_API_KEY:
        _voyage_client = voyageai.Client(api_key=VOYAGE_API_KEY)
    else:
        if EMBED_PROVIDER in {"voyage", "hybrid"}:
            logger.warning(
                "maestro_agent: VOYAGE_API_KEY missing but MAESTRO_EMBED_PROVIDER=%s",
                EMBED_PROVIDER,
            )
except Exception:  # pragma: no cover - optional dependency
    voyageai = None  # type: ignore
    _voyage_client = None  # type: ignore
    if EMBED_PROVIDER in {"voyage", "hybrid"}:
        logger.warning(
            "maestro_agent: 'voyageai' package not installed; "
            "Voyage backend will be disabled."
        )

# Mongo client (lazy-ish: created at import but reused across calls)
_mongo_client: Optional[MongoClient] = None
_db = None
_openai_coll: Optional[Collection] = None
_voyage_coll: Optional[Collection] = None

if MONGODB_URI:
    try:
        _mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        _db = _mongo_client[DB_NAME]
        _openai_coll = _db[OPENAI_COLLECTION_NAME]
        _voyage_coll = _db[VOYAGE_COLLECTION_NAME]
        logger.info(
            "maestro_agent: Connected to MongoDB (%s, db=%s)", MONGODB_URI, DB_NAME
        )
    except Exception as exc:  # pragma: no cover - startup guard
        logger.error("maestro_agent: Failed to connect to MongoDB: %s", exc)
else:
    logger.warning("maestro_agent: MONGODB_URI not set; RAG will be disabled.")


@dataclass
class RetrievedChunk:
    text: str
    score: float
    source_path: Optional[str] = None
    chunk_index: Optional[int] = None
    provider: Optional[str] = None


# ---------------------------------------------------------------------------
# Embedding helpers
# ---------------------------------------------------------------------------


def _embed_query_openai(text: str) -> Optional[List[float]]:
    if not _openai_client:
        return None
    try:
        resp = _openai_client.embeddings.create(
            model=OPENAI_EMBED_MODEL,
            input=text,
        )
        return list(resp.data[0].embedding)
    except Exception as exc:
        logger.error("maestro_agent: OpenAI embedding failed: %s", exc)
        return None


def _embed_query_voyage(text: str) -> Optional[List[float]]:
    if not _voyage_client:
        return None
    try:
        result = _voyage_client.embed(
            data=[text],
            model=VOYAGE_MODEL,
            input_type="query",  # optimise for retrieval
        )
        if not result.embeddings:
            return None
        return list(result.embeddings[0])
    except Exception as exc:
        logger.error("maestro_agent: Voyage embedding failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Retrieval helpers
# ---------------------------------------------------------------------------


def _run_vector_search(
    collection: Collection,
    index_name: str,
    vector: Sequence[float],
    limit: int = 8,
) -> List[RetrievedChunk]:
    """
    Perform a MongoDB Vector Search over the given collection.

    Assumes:
    - Field name: "embedding"
    - Text field: "text"
    - Optional metadata: "source_path", "chunk_index", "provider"
    """
    pipeline: List[Dict[str, Any]] = [
        {
            "$vectorSearch": {
                "index": index_name,
                "path": "embedding",
                "queryVector": vector,
                "exact": True,
                "limit": limit,
            }
        },
        {
            "$project": {
                "_id": 0,
                "text": 1,
                "source_path": 1,
                "chunk_index": 1,
                "provider": 1,
                "score": {"$meta": "vectorSearchScore"},
            }
        },
    ]

    try:
        docs = list(collection.aggregate(pipeline))
    except OperationFailure as exc:
        logger.error(
            "maestro_agent: MongoDB vector search failed on '%s' (index=%s): %s",
            collection.name,
            index_name,
            exc,
        )
        return []
    except PyMongoError as exc:
        logger.error("maestro_agent: MongoDB error during vector search: %s", exc)
        return []

    chunks: List[RetrievedChunk] = []
    for d in docs:
        text = d.get("text") or ""
        if not text:
            continue
        chunks.append(
            RetrievedChunk(
                text=str(text),
                score=float(d.get("score") or 0.0),
                source_path=d.get("source_path"),
                chunk_index=d.get("chunk_index"),
                provider=d.get("provider"),
            )
        )
    return chunks


def _retrieve_chunks(query: str, k: int = 8) -> List[RetrievedChunk]:
    """
    High-level retrieval that respects MAESTRO_EMBED_PROVIDER:
    - "voyage" : Voyage only (if available)
    - "openai" : OpenAI only
    - "hybrid" : Try Voyage, fall back to OpenAI if Voyage unavailable or empty.
    """
    # Helper to choose a backend explicitly
    def _do_voyage() -> List[RetrievedChunk]:
        if _voyage_coll is None:
            return []
        vector = _embed_query_voyage(query)
        if vector is None:
            return []
        return _run_vector_search(
            collection=_voyage_coll, index_name=VOYAGE_INDEX_NAME, vector=vector, limit=k
        )

    def _do_openai() -> List[RetrievedChunk]:
        if _openai_coll is None:
            return []
        vector = _embed_query_openai(query)
        if vector is None:
            return []
        return _run_vector_search(
            collection=_openai_coll, index_name=OPENAI_INDEX_NAME, vector=vector, limit=k
        )

    provider = EMBED_PROVIDER

    # Voyage-only
    if provider == "voyage":
        chunks = _do_voyage()
        if not chunks:
            logger.warning(
                "maestro_agent: Voyage backend selected but produced no chunks; "
                "RAG will proceed without context."
            )
        return chunks

    # Hybrid: prefer Voyage, then OpenAI
    if provider == "hybrid":
        chunks = _do_voyage()
        if chunks:
            return chunks
        logger.info(
            "maestro_agent: hybrid mode – Voyage produced no results, "
            "falling back to OpenAI embeddings."
        )
        return _do_openai()

    # Default: OpenAI-only
    return _do_openai()


# ---------------------------------------------------------------------------
# RAG + Chat orchestration
# ---------------------------------------------------------------------------


def _build_rag_system_prompt(
    persona_name: Optional[str],
    context_chunks: List[RetrievedChunk],
    persona_content: Optional[str] = None,
) -> str:
    """
    Build a system prompt that:
    - Uses full persona content (if provided) for persona-specific expertise
    - Explains the Maestro role (fallback if no persona content)
    - Injects retrieved context from the corpus (Modernist, kitchen manuals, etc.)

    Args:
        persona_name: Name of the persona (e.g., "executive-chef")
        context_chunks: Retrieved context from vector search
        persona_content: Full persona system prompt content (prioritized when provided)

    Returns:
        Complete system prompt for OpenAI API
    """
    # Join the chunks into a single context block
    context_blocks: List[str] = []
    for c in context_chunks:
        meta_parts = []
        if c.source_path:
            meta_parts.append(f"source: {c.source_path}")
        if c.chunk_index is not None:
            meta_parts.append(f"chunk: {c.chunk_index}")
        meta = " | ".join(meta_parts) if meta_parts else ""
        header = f"[CTX] {meta}".strip()
        context_blocks.append(f"{header}\n{c.text}")

    context_text = "\n\n".join(context_blocks) if context_blocks else ""

    # ✅ PRIORITY: Use full persona content if provided
    if persona_content:
        if context_text:
            # Append retrieved context to persona system prompt
            return f"{persona_content}\n\nRELEVANT CONTEXT FROM CORPUS:\n{context_text}"
        # Return persona content alone if no context retrieved
        return persona_content

    # Fallback to generic template (only if persona_content not provided)
    persona_label = (persona_name or "maestro").strip() or "maestro"

    base = f"""
    You are Maestro, an expert culinary and hospitality assistant persona "{persona_label}".
    Your primary job is to answer questions using the reference corpus provided
    from Modernist-style books, kitchen manuals, meat processing handbooks, and
    other uploaded PDFs that have been converted to markdown and embedded.

    STRICT RULES:
    - First, carefully read and interpret the CONTEXT section.
    - When the context contains the answer, use it directly. Cite concepts back
      in natural language (you do NOT need to expose file paths or chunk ids).
    - If the context is silent or incomplete, you may generalize from your own
      knowledge, but say explicitly when you go beyond the corpus.
    - Never contradict the corpus when it explicitly defines a fact or method.
    - Prefer precise, technical, and operationally useful answers (temperatures,
      times, ratios, stepwise procedures) over vague summaries.

    CONTEXT START
    {context_text}
    CONTEXT END
    """
    # Clean excess indentation
    return "\n".join(line.rstrip() for line in base.splitlines()).strip()


def generate_maestro_response(
    session_id: str,
    user_input: str,
    persona_name: Optional[str] = None,
    persona_system_prompt: Optional[str] = None,
) -> str:
    """
    Main entry point used by the maestro feature blueprint.

    - Retrieves top-k relevant chunks via the configured embedding backend.
    - Builds a RAG prompt and calls the OpenAI chat model.
    - Returns assistant text only; logging & metrics are handled by caller.

    Parameters
    ----------
    session_id : str
        Logical conversation id (used by the caller for logging; not persisted here).
    user_input : str
        The current user message/question.
    persona_name : Optional[str]
        Optional persona id/name (e.g. "modernist-cuisine-pro"); used for flavouring
        the system prompt but NOT for dynamic file loading here (that's already done
        in the feature blueprint + persona loader).
    persona_system_prompt : Optional[str]
        Full persona system prompt content loaded by the blueprint. When provided,
        this takes precedence over the generic template to ensure persona-specific
        expertise is applied to OpenAI API calls.
    """
    if not _openai_client:
        raise RuntimeError("maestro_agent: OpenAI client not configured; cannot run agent.")

    # 1) Retrieve context
    chunks = _retrieve_chunks(user_input, k=8)

    # 2) Build system prompt with or without context
    # Pass persona_system_prompt to ensure full persona content is used
    logger.info(f"[PERSONA DEBUG] Building RAG prompt - persona_name='{persona_name}', persona_system_prompt length={len(persona_system_prompt) if persona_system_prompt else 0}, chunks={len(chunks)}")
    system_prompt = _build_rag_system_prompt(persona_name, chunks, persona_system_prompt)
    logger.info(f"[PERSONA DEBUG] Built system_prompt length={len(system_prompt)}, starts with: {system_prompt[:100] if system_prompt else 'NONE'}...")

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": user_input,
        },
    ]

    # 3) Call OpenAI chat model
    try:
        completion = _openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.2,
        )
    except Exception as exc:
        logger.error("maestro_agent: OpenAI chat completion failed: %s", exc)
        raise

    choice = completion.choices[0]
    reply = (choice.message.content or "").strip()

    if not reply:
        raise RuntimeError("maestro_agent: empty reply from OpenAI chat completion")

    return reply
