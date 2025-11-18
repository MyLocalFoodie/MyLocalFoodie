# app/api/v1/chatbot/services/__init__.py
# -*- coding: utf-8 -*-
"""
Service layer for the chatbot package.

Logical subpackages:
- maestro:   Maestro agent orchestration and tools
- ingestion: Corpus ingestion (PDF/MD → embeddings)
- hr:        HR-specific search and context resolvers
- retrieval: Generic/vector search helpers (e.g. VoyageAI)
"""

__all__ = [
    "maestro",
    "ingestion",
    "hr",
    "retrieval",
]
