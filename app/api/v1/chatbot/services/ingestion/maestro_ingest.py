# app/api/v1/chatbot/services/maestro_ingest.py
# -*- coding: utf-8 -*-
"""
Maestro RAG Ingestion Service

Usage:
    (.venv) python -m app.api.v1.chatbot.services.maestro_ingest

What this does:
- Loads OpenAI + MongoDB config from environment (.env via python-dotenv).
- Walks Maestro knowledge sources:
    * app/api/v1/chatbot/references/**        (facts, personas, etc.)
    * app/api/v1/feature/maestro/personas/**  (persona configs, if present)
    * rag_converted/**                        (PDFs already converted to .md/.txt)
- Chunks content into embeddings-ready segments.
- Calls OpenAI embeddings API.
- Stores documents + embeddings into a MongoDB collection suitable for
  MongoDB Vector Search / agentic RAG.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from dotenv import load_dotenv
from openai import OpenAI
from pymongo import MongoClient
from pymongo.operations import SearchIndexModel

# -----------------------------------------------------------------------------
# Logging
# -----------------------------------------------------------------------------

log = logging.getLogger("maestro_ingest")
if not log.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )

# -----------------------------------------------------------------------------
# Environment / configuration
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    load_dotenv()  # load .env at startup


def _find_project_root() -> Path:
    """
    Resolve project root by walking up until we find an 'app' directory.
    Fallback: assume standard layout with app/ six levels up.
    """
    p = Path(__file__).resolve()
    for parent in p.parents:
        if (parent / "app").is_dir():
            return parent
    # Fallback for expected structure: .../app/api/v1/chatbot/services/maestro_ingest.py
    try:
        return p.parents[6]
    except IndexError:
        return p.parents[-1]


PROJECT_ROOT = _find_project_root()

# Knowledge roots
CHATBOT_REFERENCES_ROOT = PROJECT_ROOT / "app" / "api" / "v1" / "chatbot" / "references"
MAESTRO_PERSONAS_ROOT = PROJECT_ROOT / "app" / "api" / "v1" / "feature" / "maestro" / "personas"
RAG_CONVERTED_ROOT = PROJECT_ROOT / "rag_converted"

# MongoDB config (must be set in environment)
MONGODB_URI = os.getenv("MONGODB_URI")

MAESTRO_DB_NAME = (
    os.getenv("MAESTRO_DB_NAME")
    or os.getenv("MONGODB_DBNAME")
    or os.getenv("MONGO_DBNAME")
    or "MyCookBook"
)

MAESTRO_EMBED_COLLECTION = os.getenv(
    "MAESTRO_EMBED_COLLECTION",
    "maestro_embeddings",
)

# OpenAI config
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError(
        "OPENAI_API_KEY is not set. Add it to your .env before running maestro_ingest."
    )

OPENAI_EMBED_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large")

# Embedding dimensions: use env override if provided
try:
    EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "3072"))
except ValueError:
    EMBEDDING_DIMENSIONS = 3072

client = OpenAI(api_key=OPENAI_API_KEY)

# -----------------------------------------------------------------------------
# Helpers: file discovery & chunking
# -----------------------------------------------------------------------------

ALLOWED_SUFFIXES = {".md", ".txt", ".yaml", ".yml", ".json"}


def _iter_files(root: Path) -> Iterable[Path]:
    """
    Recursively yield all allowed files under a root directory.
    """
    if not root.exists():
        return
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in ALLOWED_SUFFIXES:
            yield p


def iter_source_documents() -> Iterable[Tuple[Path, str]]:
    """
    Yield (absolute_path, text_content) for all Maestro knowledge files.
    """
    sources: List[Path] = []

    if CHATBOT_REFERENCES_ROOT.exists():
        sources.append(CHATBOT_REFERENCES_ROOT)

    if MAESTRO_PERSONAS_ROOT.exists():
        sources.append(MAESTRO_PERSONAS_ROOT)

    if RAG_CONVERTED_ROOT.exists():
        sources.append(RAG_CONVERTED_ROOT)

    if not sources:
        log.warning("No knowledge roots found. Nothing to ingest.")
        return

    for root in sources:
        for path in _iter_files(root):
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except Exception as exc:
                log.warning("Skipping unreadable file %s: %s", path, exc)
                continue

            if not text.strip():
                log.debug("Skipping empty file: %s", path)
                continue

            yield path, text


def chunk_text(
    text: str,
    max_chars: int = 1400,
    overlap: int = 200,
) -> List[str]:
    """
    Simple character-based chunker with overlap.
    This is intentionally lightweight and deterministic.

    max_chars: maximum characters per chunk
    overlap:  number of overlapping characters between chunks
    """
    text = text.strip()
    if not text:
        return []

    chunks: List[str] = []
    start = 0
    n = len(text)

    while start < n:
        end = min(start + max_chars, n)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == n:
            break
        start = max(0, end - overlap)

    return chunks


# -----------------------------------------------------------------------------
# Helpers: embeddings + MongoDB
# -----------------------------------------------------------------------------

def get_embedding(text: str) -> List[float]:
    """
    Call OpenAI embeddings API for a single text chunk.
    """
    resp = client.embeddings.create(
        model=OPENAI_EMBED_MODEL,
        input=text,
    )
    return resp.data[0].embedding  # type: ignore[return-value]


def ensure_vector_index(collection) -> None:
    """
    Ensure a MongoDB Vector Search index exists for the maestro embeddings.
    If it already exists, this is a no-op.
    """
    index_name = "maestro_vector_index"

    try:
        existing = list(collection.list_search_indexes())
        for idx in existing:
            if idx.get("name") == index_name:
                log.info(
                    "Vector index '%s' already exists (queryable=%s).",
                    index_name,
                    idx.get("queryable"),
                )
                return
    except Exception as exc:
        log.warning("Unable to list existing search indexes: %s", exc)

    model = SearchIndexModel(
        definition={
            "fields": [
                {
                    "type": "vector",
                    "path": "embedding",
                    "numDimensions": EMBEDDING_DIMENSIONS,
                    "similarity": "cosine",
                }
            ]
        },
        name=index_name,
        type="vectorSearch",
    )

    try:
        collection.create_search_index(model=model)
        log.info("Search index '%s' creation initiated.", index_name)
    except Exception as exc:
        log.error("Failed to create vector index '%s': %s", index_name, exc)
        raise


# -----------------------------------------------------------------------------
# Ingestion pipeline
# -----------------------------------------------------------------------------

def _best_rel_root(abs_path: Path, roots: List[Path]) -> Path:
    """
    Find the most appropriate root for computing a relative path.
    """
    for r in roots:
        try:
            abs_path.relative_to(r)
            return r
        except ValueError:
            continue
    return PROJECT_ROOT


def build_document_record(
    source_path: Path,
    rel_root: Path,
    chunk_text_value: str,
    chunk_idx: int,
) -> Dict:
    """
    Build the MongoDB document for a given chunk.
    """
    try:
        rel_path = source_path.relative_to(rel_root)
    except ValueError:
        rel_path = source_path.name

    title = source_path.stem.replace("_", " ").replace("-", " ").strip()

    return {
        "source_path": str(source_path),
        "relative_path": str(rel_path),
        "title": title,
        "chunk_index": chunk_idx,
        "text": chunk_text_value,
    }


def ingest_maestro_corpus() -> None:
    """
    Main ingestion routine:
    - Iterates knowledge documents
    - Chunks contents
    - Embeds chunks
    - Writes to MongoDB
    """
    log.info("Connecting to MongoDB")
    mongo_client = MongoClient(MONGODB_URI)
    try:
        db = mongo_client[MAESTRO_DB_NAME]
        collection = db[MAESTRO_EMBED_COLLECTION]

        ensure_vector_index(collection)

        # Optional: clear existing docs; comment out if you prefer incremental updates.
        # log.info(
        #     "Clearing existing documents from '%s.%s'...",
        #     MAESTRO_DB_NAME,
        #     MAESTRO_EMBED_COLLECTION,
        # )
        # collection.delete_many({})

        total_files = 0
        total_chunks = 0

        roots = [CHATBOT_REFERENCES_ROOT, MAESTRO_PERSONAS_ROOT, RAG_CONVERTED_ROOT]

        for abs_path, text in iter_source_documents():
            total_files += 1

            rel_root = _best_rel_root(abs_path, roots)
            chunks = chunk_text(text)
            if not chunks:
                log.debug("No chunks for file: %s", abs_path)
                continue

            docs_to_insert: List[Dict] = []
            for idx, chunk in enumerate(chunks):
                try:
                    embedding = get_embedding(chunk)
                except Exception as exc:
                    log.error(
                        "Embedding failed for %s (chunk %d): %s",
                        abs_path,
                        idx,
                        exc,
                    )
                    continue

                doc = build_document_record(
                    source_path=abs_path,
                    rel_root=rel_root,
                    chunk_text_value=chunk,
                    chunk_idx=idx,
                )
                doc["embedding"] = embedding
                docs_to_insert.append(doc)

            if docs_to_insert:
                collection.insert_many(docs_to_insert, ordered=False)
                total_chunks += len(docs_to_insert)
                log.info(
                    "Ingested %d chunks from %s",
                    len(docs_to_insert),
                    abs_path,
                )

        log.info(
            "Ingestion complete. Files processed: %d, chunks stored: %d",
            total_files,
            total_chunks,
        )

    finally:
        mongo_client.close()
        log.info("MongoDB connection closed.")


# -----------------------------------------------------------------------------
# CLI entry point
# -----------------------------------------------------------------------------

def main() -> None:
    """
    CLI entry:
        python -m app.api.v1.chatbot.services.maestro_ingest
    """
    ingest_maestro_corpus()


if __name__ == "__main__":
    main()
