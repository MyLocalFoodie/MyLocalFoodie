# app/api/v1/chatbot/services/maestro_agent/config_from_registry.py
# -*- coding: utf-8 -*-
"""
Config shim for Maestro RAG services.

Reads all Maestro-related configuration from the central
`app.config.chatbot.maestro_config` module, which is already wired into the
ConfigRegistry / config_registry.py system.

All other maestro_agent service modules should import their settings from here
instead of hardcoding values or reading env vars directly.
"""

from __future__ import annotations

from typing import Any, Dict

from pymongo import MongoClient
from openai import OpenAI
import voyageai

from app.config.chatbot.maestro_config import load_maestro_config

# ---------------------------------------------------------------------------
# Load Maestro config from registry-aware module
# ---------------------------------------------------------------------------

MAESTRO_CFG: Dict[str, Any] = load_maestro_config(app=None)

# Core chat model (non-RAG)
MAESTRO_MODEL: str = MAESTRO_CFG.get("model", "gpt-4.1-mini")
MAESTRO_TEMPERATURE: float = float(MAESTRO_CFG.get("temperature", 0.2))
MAESTRO_TOP_P: float = float(MAESTRO_CFG.get("top_p", 1.0))
MAESTRO_MAX_TOKENS: int = int(MAESTRO_CFG.get("max_tokens", 1024))
MAESTRO_TIMEOUT_SECONDS: int = int(MAESTRO_CFG.get("timeout_seconds", 60))

# Persona paths (if resolved by config)
MAESTRO_PERSONAS_DIR: str | None = MAESTRO_CFG.get("personas_dir")
MAESTRO_SYSTEM_DIR: str | None = MAESTRO_CFG.get("system_dir")

# ---------------------------------------------------------------------------
# RAG / Vector Search settings
# ---------------------------------------------------------------------------

RAG_ENABLED: bool = bool(MAESTRO_CFG.get("rag_enabled", True))
# Use main MONGODB_DBNAME for consistency across all Maestro modules
RAG_DB_NAME: str = os.getenv("MONGODB_DBNAME") or MAESTRO_CFG.get("rag_db_name", "MyCookBook")
RAG_VECTOR_COLLECTION_NAME: str = MAESTRO_CFG.get(
    "rag_vector_collection",
    "maestro_embeddings",
)
RAG_MEMORY_COLLECTION_NAME: str = MAESTRO_CFG.get(
    "rag_memory_collection",
    "maestro_chat_history",
)
RAG_VECTOR_INDEX_NAME: str = MAESTRO_CFG.get(
    "rag_vector_index_name",
    "vector_index",
)
RAG_VECTOR_PATH: str = MAESTRO_CFG.get("rag_vector_path", "embedding")
RAG_VECTOR_EXACT: bool = bool(MAESTRO_CFG.get("rag_vector_exact", True))
RAG_VECTOR_LIMIT_DEFAULT: int = int(MAESTRO_CFG.get("rag_vector_limit_default", 5))

RAG_EMBEDDING_MODEL: str = MAESTRO_CFG.get("rag_embedding_model", "voyage-3-large")
RAG_LLM_MODEL: str = MAESTRO_CFG.get("rag_llm_model") or MAESTRO_MODEL

# ---------------------------------------------------------------------------
# Low-level clients (MongoDB + Voyage + OpenAI)
# ---------------------------------------------------------------------------
# NOTE:
# - We assume you already have MONGODB_URI, VOYAGE_API_KEY, OPENAI_API_KEY
#   defined in your environment / .env and loaded into app.config earlier.
# - If your project already has a shared MongoClient or OpenAI client,
#   you can import those instead and remove this duplication.

import os

MONGODB_URI = os.getenv("MONGODB_URI", "")
if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI is required for Maestro RAG.")

VOYAGE_API_KEY = os.getenv("VOYAGE_API_KEY", "")
MAESTRO_EMBED_PROVIDER = os.getenv("MAESTRO_EMBED_PROVIDER", "openai").lower()
VOYAGE_PROVIDER_ENABLED = MAESTRO_EMBED_PROVIDER in ("voyage", "hybrid")

# Only require VOYAGE_API_KEY if VoyageAI provider is enabled
if VOYAGE_PROVIDER_ENABLED and not VOYAGE_API_KEY:
    raise RuntimeError(
        f"VOYAGE_API_KEY is required when MAESTRO_EMBED_PROVIDER is set to 'voyage' or 'hybrid'. "
        f"Current provider: {MAESTRO_EMBED_PROVIDER}. "
        f"Either set VOYAGE_API_KEY or change MAESTRO_EMBED_PROVIDER to 'openai'."
    )

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY is required for Maestro RAG.")

mongo_client = MongoClient(MONGODB_URI)
rag_db = mongo_client[RAG_DB_NAME]
rag_vector_collection = rag_db[RAG_VECTOR_COLLECTION_NAME]
rag_memory_collection = rag_db[RAG_MEMORY_COLLECTION_NAME]

# Conditionally initialize VoyageAI client based on provider configuration
voyage_client = None
if VOYAGE_PROVIDER_ENABLED:
    try:
        voyage_client = voyageai.Client(api_key=VOYAGE_API_KEY)
        import logging
        logging.getLogger(__name__).info(f"VoyageAI client initialized (provider: {MAESTRO_EMBED_PROVIDER})")
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to initialize VoyageAI client: {e}")
        raise RuntimeError(f"VoyageAI provider selected but client initialization failed: {e}")
else:
    import logging
    logging.getLogger(__name__).info(f"VoyageAI client not initialized (provider: {MAESTRO_EMBED_PROVIDER})")

openai_client = OpenAI(api_key=OPENAI_API_KEY)

__all__ = [
    "MAESTRO_CFG",
    "MAESTRO_MODEL",
    "MAESTRO_TEMPERATURE",
    "MAESTRO_TOP_P",
    "MAESTRO_MAX_TOKENS",
    "MAESTRO_TIMEOUT_SECONDS",
    "MAESTRO_PERSONAS_DIR",
    "MAESTRO_SYSTEM_DIR",
    "RAG_ENABLED",
    "RAG_DB_NAME",
    "RAG_VECTOR_COLLECTION_NAME",
    "RAG_MEMORY_COLLECTION_NAME",
    "RAG_VECTOR_INDEX_NAME",
    "RAG_VECTOR_PATH",
    "RAG_VECTOR_EXACT",
    "RAG_VECTOR_LIMIT_DEFAULT",
    "RAG_EMBEDDING_MODEL",
    "RAG_LLM_MODEL",
    "mongo_client",
    "rag_db",
    "rag_vector_collection",
    "rag_memory_collection",
    "voyage_client",
    "openai_client",
]
