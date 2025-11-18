# app/api/v1/feature/maestro/bp.py
# -*- coding: utf-8 -*-
"""
Maestro feature blueprint (production-grade with security enhancements).

- URL prefix: /api/v1/maestro
- Health probe:  GET  /api/v1/maestro/health
- Chat endpoint: POST /api/v1/maestro/chat     (JSON)
- Compat route:  POST /api/v1/maestro/respond  (JSON or multipart FormData)

Security Features (Session 006):
- NoSQL injection prevention via @sanitize_request_json and @sanitize_form_data
- Input validation on all user-provided fields  
- Structured logging (no print() statements)
- Standardized error responses

Enhancements:
- Persona system prompt is now loaded from:
    app/api/v1/chatbot/references/personas/<persona-id>/** (preferred)
    or app/api/v1/chatbot/references/personas/<persona-id>.{md,yml,yaml} (fallback)

- Optional agentic RAG support:
    If the MongoDB vector-based Maestro agent is available
    (app.api.v1.chatbot.services.maestro.maestro_agent.generate_maestro_response
     or the legacy app.api.v1.chatbot.services.maestro_agent.generate_maestro_response),
    /chat and /respond will use it to perform retrieval-augmented generation
    backed by MongoDB Vector Search and chat memory.
    If anything fails, the blueprint falls back to the legacy generate_response()
    pipeline to preserve compatibility.
"""

from __future__ import annotations

import logging
import time
import traceback
import uuid
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, List, Union

from flask import Blueprint, jsonify, request, current_app

from app.api.v1.chatbot.responses import (
    ChatMessage,
    ChatResponse,
    generate_response,
)

# Security: NoSQL injection prevention (Session 006)
from app.utils.validation.mongodb_sanitization import (
    sanitize_request_json,
    sanitize_form_data,
)

logger = logging.getLogger(__name__)
