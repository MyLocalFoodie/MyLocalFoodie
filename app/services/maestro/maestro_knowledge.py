"""
Searching the documents that Maestro's agents know from (see library/library.yaml).

The agent writes its own searches, as many as it needs. Each one runs two ways at
once: by meaning (Voyage embeddings) and by exact words, which finds clause numbers
and terms. A second Voyage model then picks the passages that best answer it.
maestro_library.py loads the documents.
"""
from __future__ import annotations

import logging
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Tuple

import requests

from app.utils.auth.auth_utils import _get_db

logger = logging.getLogger(__name__)

COLLECTION = "maestro_library"
VECTOR_INDEX, TEXT_INDEX = "maestro_library_vectors", "maestro_library_words"
EMBED_MODEL, DIMENSIONS = "voyage-context-4", 1024
RERANK_MODEL, RERANK_PRICE = "rerank-3", 0.05  # US dollars per million tokens
CANDIDATES, RESULTS = 20, 6
MIN_RELEVANCE = 0.3  # from 0 to 1. Leaves out passages that aren't about the question


class KnowledgeError(Exception):
    """The library can't be searched right now."""


def voyage(endpoint: str, timeout: int = 10, **body: Any) -> Dict[str, Any]:
    response = requests.post(
        f"https://api.voyageai.com/v1/{endpoint}", json=body, timeout=timeout,
        headers={"Authorization": f"Bearer {os.environ['VOYAGE_API_KEY']}"})
    response.raise_for_status()
    return response.json()


def documents(agent_id: str) -> List[Dict[str, Any]]:
    """The loaded documents this agent can search. Empty if there are none, or no search key."""
    if not os.getenv("VOYAGE_API_KEY"):
        return []
    try:
        return list(_get_db()[COLLECTION].aggregate([
            {"$match": {"agents": agent_id, "position": 0}},
            {"$project": {"_id": 0, "title": 1, "version": 1}},
            {"$sort": {"title": 1}},
        ]))
    except Exception:
        logger.exception("Maestro: couldn't list the library")
        return []


def search(agent_id: str, query: str) -> Tuple[List[Dict[str, Any]], float]:
    """The passages that best answer the query, best first, and what the search cost."""
    fields = {"_id": 1, "document": 1, "title": 1, "heading": 1, "text": 1, "url": 1, "version": 1}
    passages = _get_db()[COLLECTION]

    def by_meaning() -> List[Dict[str, Any]]:
        reply = voyage("contextualizedembeddings", inputs=[[query]], input_type="query",
                       model=EMBED_MODEL, output_dimension=DIMENSIONS)
        return list(passages.aggregate([
            {"$vectorSearch": {
                "index": VECTOR_INDEX, "path": "embedding", "queryVector": reply["data"][0]["data"][0]["embedding"],
                "filter": {"agents": agent_id}, "numCandidates": CANDIDATES * 15, "limit": CANDIDATES}},
            {"$project": fields}]))

    def by_words() -> List[Dict[str, Any]]:
        return list(passages.aggregate([
            {"$search": {"index": TEXT_INDEX, "compound": {
                "filter": [{"equals": {"path": "agents", "value": agent_id}}],
                "must": [{"text": {"query": query, "path": ["title", "heading", "text"]}}]}}},
            {"$limit": CANDIDATES}, {"$project": fields}]))

    found, scores, failures = {}, {}, 0
    with ThreadPoolExecutor(2) as pool:
        for future in [pool.submit(by_meaning), pool.submit(by_words)]:
            try:
                results = future.result()
            except Exception:
                logger.exception("Maestro: part of a library search failed")
                failures += 1
                continue
            for rank, passage in enumerate(results):
                found[passage["_id"]] = passage
                scores[passage["_id"]] = scores.get(passage["_id"], 0) + 1 / (60 + rank)
    if failures == 2:
        raise KnowledgeError("The library can't be searched right now")

    best = [found[key] for key in sorted(scores, key=scores.get, reverse=True)][:CANDIDATES]
    if not best:
        return [], 0.0
    try:
        reply = voyage("rerank", model=RERANK_MODEL, query=query, top_k=RESULTS,
                       documents=[f"{p['title']}\n{p['heading']}\n{p['text']}" for p in best])
    except Exception:
        logger.exception("Maestro: couldn't rank library results")
        return best[:RESULTS], 0.0
    cost = (reply.get("usage") or {}).get("total_tokens", 0) * RERANK_PRICE / 1_000_000
    return [best[r["index"]] for r in reply["data"] if r["relevance_score"] >= MIN_RELEVANCE], cost
