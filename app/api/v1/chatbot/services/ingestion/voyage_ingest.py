# app/api/v1/chatbot/services/voyage_ingest.py
# -*- coding: utf-8 -*-
"""
VoyageAI-based embedding ingest for Maestro / RAG (sub-app).

- Uses VoyageAI embeddings (e.g. voyage-3-large) and writes to MongoDB.
- Coexists with the existing OpenAI-based maestro_ingest pipeline.
- No changes to existing collections or code paths.

Default behaviour:
- Reads Markdown files from:
    app/api/v1/chatbot/references/external_pdfs
  (these are the .md outputs from your rag_ingest PDF converter)
- Chunks text into overlapping segments.
- Calls VoyageAI embeddings API.
- Stores into a dedicated collection (default: "maestro_embeddings_voyage").
- Ensures a MongoDB Atlas Vector Search index on "embedding" field.

Environment variables used:
- MONGODB_URI
- MONGODB_DBNAME
- VOYAGE_API_KEY
- VOYAGE_EMBEDDING_MODEL          (default: voyage-3-large)
- VOYAGE_VECTOR_DIM               (default: 1024)
- VOYAGE_EMBEDDINGS_COLLECTION    (default: maestro_embeddings_voyage)
- VOYAGE_USE_BSON                 (optional: true/false, default false)
- VOYAGE_INGEST_LOG_LEVEL / LOG_LEVEL

Run from repo root:

    (.venv) python -m app.api.v1.chatbot.services.voyage_ingest

Or directly:

    (.venv) python app/api/v1/chatbot/services/voyage_ingest.py
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.operations import SearchIndexModel

from bson.binary import Binary, BinaryVectorDtype  # for optional BSON compression

import voyageai  # type: ignore


# ---------------------------------------------------------------------------
# Project root detection
# ---------------------------------------------------------------------------

def _find_project_root() -> Path:
    """
    Resolve project root by walking upwards until we find a directory that
    contains an 'app' folder.

    Expected layout:
        <project_root>/
            app/
                api/
                ...

    Returns:
        Path to project root (the directory that contains 'app').
    """
    p = Path(__file__).resolve()
    for parent in p.parents:
        if (parent / "app").is_dir():
            return parent
    # Fallback: go up a few levels but this should not normally be hit.
    try:
        return p.parents[4]
    except IndexError:
        return p.parents[-1]


PROJECT_ROOT = _find_project_root()


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Ensure .env is loaded if present
if __name__ == "__main__":
    load_dotenv()

LOG_LEVEL = os.getenv("VOYAGE_INGEST_LOG_LEVEL", os.getenv("LOG_LEVEL", "INFO")).upper()

MONGODB_URI: str | None = os.getenv("MONGODB_URI")
MONGODB_DBNAME: str = os.getenv("MONGODB_DBNAME", "MyCookBook")

VOYAGE_API_KEY: str | None = os.getenv("VOYAGE_API_KEY")
VOYAGE_EMBEDDING_MODEL: str = os.getenv("VOYAGE_EMBEDDING_MODEL", "voyage-3-large")
VOYAGE_VECTOR_DIM: int = int(os.getenv("VOYAGE_VECTOR_DIM", "1024"))

DEFAULT_EMBEDDINGS_COLLECTION: str = os.getenv(
    "VOYAGE_EMBEDDINGS_COLLECTION",
    "maestro_embeddings_voyage",
)

# Optional BSON compression (binData vectors)
VOYAGE_USE_BSON: bool = os.getenv("VOYAGE_USE_BSON", "false").lower() in (
    "1",
    "true",
    "yes",
    "on",
)

# Default corpus: same external_pdfs you already copy to for Maestro
DEFAULT_SOURCE_DIR = (
    PROJECT_ROOT
    / "app"
    / "api"
    / "v1"
    / "chatbot"
    / "references"
    / "external_pdfs"
)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class TextChunk:
    source_path: str
    chunk_index: int
    text: str


# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

logger = logging.getLogger("voyage_ingest")
handler = logging.StreamHandler(sys.stdout)
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
handler.setFormatter(formatter)
if not logger.handlers:
    logger.addHandler(handler)
logger.setLevel(LOG_LEVEL)


# ---------------------------------------------------------------------------
# MongoDB helpers
# ---------------------------------------------------------------------------

def get_mongo_collection(collection_name: str) -> Tuple[MongoClient, Collection]:
    """
    Connect to Mongo and return (client, collection).
    Caller is responsible for closing the client.
    """
    logger.info("Connecting to MongoDB (db=%s)", MONGODB_DBNAME)
    client = MongoClient(MONGODB_URI)
    db = client[MONGODB_DBNAME]
    return client, db[collection_name]


def ensure_vector_index(
    collection: Collection,
    index_name: str = "voyage_vector_index",
    num_dimensions: int | None = None,
) -> None:
    """
    Ensure an Atlas Vector Search index exists on the 'embedding' field.

    Uses the Atlas Search / Vector Search SearchIndexModel helper.
    Safe to call multiple times.

    Note:
      - Atlas requires the collection to exist. On the very first run,
        this may fail with NamespaceNotFound. That's OK: once documents
        are inserted, re-running will succeed.
    """
    num_dims = num_dimensions or VOYAGE_VECTOR_DIM

    search_index_model = SearchIndexModel(
        definition={
            "fields": [
                {
                    "type": "vector",
                    "path": "embedding",
                    "similarity": "dotProduct",  # matches official Voyage + MongoDB docs
                    "numDimensions": num_dims,
                }
            ]
        },
        name=index_name,
        type="vectorSearch",
    )

    coll_name = collection.name

    try:
        logger.info(
            "Ensuring vector index '%s' on collection '%s' (dimensions=%d)...",
            index_name,
            coll_name,
            num_dims,
        )
        collection.create_search_index(model=search_index_model)
        logger.info("Vector index '%s' ensured/created on '%s'.", index_name, coll_name)
    except Exception as exc:
        logger.error(
            "Failed to create/ensure vector index '%s' on '%s': %s",
            index_name,
            coll_name,
            exc,
        )


# ---------------------------------------------------------------------------
# VoyageAI client + embeddings
# ---------------------------------------------------------------------------

def get_voyage_client() -> voyageai.Client:
    """
    Return a configured VoyageAI client using VOYAGE_API_KEY.
    Mirrors the official pattern:

        vo = voyageai.Client()
        vo.embed(data, model=model, input_type=input_type)
    """
    if not VOYAGE_API_KEY:
        raise RuntimeError("VOYAGE_API_KEY is not set in environment (.env).")

    # VoyageAI reads VOYAGE_API_KEY from env; passing api_key is optional but explicit
    client = voyageai.Client(api_key=VOYAGE_API_KEY)
    return client


def to_bson_vector(vector: Sequence[float]) -> Binary:
    """
    Convert a Python list[float] embedding into a BSON binData vector.
    Mirrors the docs:

        Binary.from_vector(vector, BinaryVectorDtype.FLOAT32)
    """
    return Binary.from_vector(vector, BinaryVectorDtype.FLOAT32)


def embed_texts(
    client: voyageai.Client,
    texts: Sequence[str],
    input_type: str = "document",
) -> List[Sequence[float] | Binary]:
    """
    Call VoyageAI embeddings for a batch of texts.

    Returns list of embedding vectors in the same order as texts.

    - If VOYAGE_USE_BSON is False: returns list[list[float]]
    - If VOYAGE_USE_BSON is True: returns list[Binary] (binData vectors)
    """
    if not texts:
        return []

    # Official pattern:
    #   embeddings = vo.embed(data, model=model, input_type=input_type).embeddings
    result = client.embed(
        list(texts),
        model=VOYAGE_EMBEDDING_MODEL,
        input_type=input_type,
    )
    raw_embeddings: List[List[float]] = result.embeddings

    if VOYAGE_USE_BSON:
        return [to_bson_vector(vec) for vec in raw_embeddings]

    return raw_embeddings


# ---------------------------------------------------------------------------
# Corpus discovery + chunking
# ---------------------------------------------------------------------------

def discover_markdown_files(source_dir: Path) -> List[Path]:
    """
    Recursively find .md files under the given directory.
    """
    if not source_dir.exists():
        logger.warning("Source directory does not exist: %s", source_dir)
        return []

    files: List[Path] = []
    for p in source_dir.rglob("*.md"):
        if p.is_file():
            files.append(p)

    files.sort()
    logger.info("Discovered %d markdown file(s) under %s", len(files), source_dir)
    return files


def chunk_text(
    text: str,
    max_chars: int = 2000,
    overlap: int = 200,
) -> List[str]:
    """
    Simple character-based chunking with overlap.

    This is deliberately simple and self-contained so it does not depend
    on any existing maestro_ingest utilities (no risk of circular imports).
    """
    text = text.strip()
    if not text:
        return []

    chunks: List[str] = []
    start = 0
    length = len(text)

    while start < length:
        end = min(start + max_chars, length)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == length:
            break
        start = end - overlap

    return chunks


def load_corpus_chunks(source_dir: Path) -> List[TextChunk]:
    """
    Load all markdown files from source_dir and produce TextChunk objects.
    """
    chunks: List[TextChunk] = []
    files = discover_markdown_files(source_dir)
    if not files:
        return chunks

    for f in files:
        try:
            raw = f.read_text(encoding="utf-8", errors="ignore")
        except Exception as exc:
            logger.warning("Failed to read %s: %s", f, exc)
            continue

        file_chunks = chunk_text(raw)
        if not file_chunks:
            logger.warning("No non-empty chunks in %s", f)
            continue

        # Path relative to project root for nicer traceability
        try:
            rel_path = str(f.relative_to(PROJECT_ROOT))
        except ValueError:
            rel_path = str(f)

        for idx, ch in enumerate(file_chunks):
            chunks.append(
                TextChunk(
                    source_path=rel_path,
                    chunk_index=idx,
                    text=ch,
                )
            )

    logger.info("Prepared %d text chunk(s) from %d file(s).", len(chunks), len(files))
    return chunks


# ---------------------------------------------------------------------------
# Ingest pipeline
# ---------------------------------------------------------------------------

def ingest_corpus(
    source_dir: Path,
    collection_name: str,
    batch_size: int = 32,
    ensure_index_first: bool = True,
    dry_run: bool = False,
) -> None:
    """
    Main ingest function:
    - Loads corpus from source_dir
    - Embeds in batches using VoyageAI
    - Writes to MongoDB in collection_name
    """
    logger.info("Voyage ingest starting.")
    logger.info("Source directory: %s", source_dir)
    logger.info("Target collection: %s", collection_name)
    logger.info("Embedding model: %s", VOYAGE_EMBEDDING_MODEL)
    logger.info("Use BSON vectors: %s", VOYAGE_USE_BSON)
    logger.info("Dry-run: %s", dry_run)

    corpus = load_corpus_chunks(source_dir)
    if not corpus:
        logger.warning("No corpus chunks to ingest. Exiting.")
        return

    client, collection = get_mongo_collection(collection_name)

    try:
        voyage_client = get_voyage_client()

        total = len(corpus)
        created_at = datetime.now(timezone.utc)

        # We may want the index after data exists; but we also allow an early attempt
        if ensure_index_first and not dry_run:
            ensure_vector_index(collection)

        for start in range(0, total, batch_size):
            end = min(start + batch_size, total)
            batch_chunks = corpus[start:end]
            texts = [c.text for c in batch_chunks]

            logger.info("Embedding batch %d-%d / %d...", start + 1, end, total)
            embeddings = embed_texts(voyage_client, texts)

            if dry_run:
                logger.info(
                    "Dry-run: would insert %d docs (batch %d-%d). First embedding length=%s",
                    len(batch_chunks),
                    start + 1,
                    end,
                    getattr(embeddings[0], "__len__", lambda: "N/A")()
                    if embeddings
                    else "N/A",
                )
                continue

            docs = []
            for chunk_obj, embedding in zip(batch_chunks, embeddings):
                docs.append(
                    {
                        "source_type": "markdown",
                        "source_path": chunk_obj.source_path,
                        "chunk_index": chunk_obj.chunk_index,
                        "text": chunk_obj.text,
                        "embedding": embedding,
                        "model": VOYAGE_EMBEDDING_MODEL,
                        "provider": "voyageai",
                        "created_at": created_at,
                    }
                )

            if docs:
                result = collection.insert_many(docs)
                logger.info(
                    "Inserted %d document(s) into '%s' (inserted_ids count=%d).",
                    len(docs),
                    collection_name,
                    len(result.inserted_ids),
                )

        # Second attempt at index once collection definitely exists
        if not dry_run and not ensure_index_first:
            ensure_vector_index(collection)

        logger.info("Voyage ingest complete.")

    finally:
        logger.info("Closing MongoDB connection.")
        client.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="VoyageAI embedding ingest for Maestro / RAG.",
    )
    parser.add_argument(
        "--source-dir",
        type=str,
        default=str(DEFAULT_SOURCE_DIR),
        help=f"Directory containing .md corpus files (default: {DEFAULT_SOURCE_DIR})",
    )
    parser.add_argument(
        "--collection",
        type=str,
        default=DEFAULT_EMBEDDINGS_COLLECTION,
        help=f"Target MongoDB collection (default: {DEFAULT_EMBEDDINGS_COLLECTION})",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=32,
        help="Embedding batch size (default: 32).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Log what would happen without writing to the database.",
    )
    parser.add_argument(
        "--no-index",
        action="store_true",
        help="Skip ensuring the vector index before ingest.",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Iterable[str] | None = None) -> None:
    args = parse_args(argv)

    source_dir = Path(args.source_dir).resolve()
    collection_name = args.collection
    batch_size = max(1, int(args.batch_size))
    dry_run = bool(args.dry_run)
    ensure_index_first = not bool(args.no_index)

    ingest_corpus(
        source_dir=source_dir,
        collection_name=collection_name,
        batch_size=batch_size,
        ensure_index_first=ensure_index_first,
        dry_run=dry_run,
    )


if __name__ == "__main__":
    main()
