# app/api/v1/feature/maestro/bp.py
# -*- coding: utf-8 -*-
"""
Maestro feature blueprint (production-grade, dual-provider).

- URL prefix: /api/v1/maestro
- Health probe:  GET  /api/v1/maestro/health
- Providers:     GET  /api/v1/maestro/providers
- Chat endpoint: POST /api/v1/maestro/chat     (JSON)
- Compat route:  POST /api/v1/maestro/respond  (JSON or multipart FormData)

Dual-Provider Support:
- Requests may include an optional ``provider`` field ("openai" or "bedrock")
  to select the backend LLM provider at runtime.
- When omitted, the default provider is used (configurable via
  MAESTRO_DEFAULT_PROVIDER env var or Flask config).
- Full backwards compatibility: existing clients that do not send ``provider``
  continue to work with the OpenAI path exactly as before.

Persona system prompt is loaded from:
    app/api/v1/chatbot/references/personas/<persona-id>/** (preferred)
    or app/api/v1/chatbot/references/personas/<persona-id>.{md,yml,yaml} (fallback)

Optional agentic RAG support (OpenAI provider):
    If the MongoDB vector-based Maestro agent is available, the OpenAI provider
    will use retrieval-augmented generation backed by MongoDB Vector Search.
    If anything fails, it falls back to the legacy generate_response() pipeline.
"""

from __future__ import annotations

import time
import traceback
import uuid
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, List, Union

from flask import Blueprint, jsonify, request, current_app

# Security imports - authentication and input sanitization
from app.utils.auth.decorators import require_auth
from app.utils.validation.mongodb_sanitization import sanitize_request_json, sanitize_form_data

from app.api.v1.chatbot.responses import (
    ChatMessage,
    ChatResponse,
    generate_response,
)

# ---------------------------------------------------------------------------
# Dual-provider system — unified interface over OpenAI and Bedrock providers
# ---------------------------------------------------------------------------
try:
    from app.api.v1.features.chatbot.providers import (
        get_provider,
        get_available_providers,
        get_default_provider_name,
    )
    _PROVIDERS_AVAILABLE = True
except Exception:  # pragma: no cover - import guard
    _PROVIDERS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Optional import: agentic RAG planner (MongoDB Vector Search + memory)
#   Prefer new structured path:
#       app.api.v1.chatbot.services.maestro.maestro_agent
#   but gracefully fall back to the legacy:
#       app.api.v1.chatbot.services.maestro_agent
# ---------------------------------------------------------------------------
try:  # new package layout
    from app.api.v1.chatbot.services.maestro.maestro_agent import (  # type: ignore[attr-defined]
        generate_maestro_response,
    )

    _MAESTRO_AGENT_AVAILABLE = True
except Exception:  # pragma: no cover - import guard
    try:  # legacy flat services module (backwards compat)
        from app.api.v1.chatbot.services.maestro_agent import (  # type: ignore[no-redef]
            generate_maestro_response,
        )

        _MAESTRO_AGENT_AVAILABLE = True
    except Exception:  # pragma: no cover - import guard
        generate_maestro_response = None  # type: ignore[assignment]
        _MAESTRO_AGENT_AVAILABLE = False

bp = Blueprint("maestro", __name__, url_prefix="/api/v1/maestro")


# ---------------------------- Utilities ---------------------------- #


def _bad_request(msg: str, **extra):
    payload = {"ok": False, "error": msg}
    if extra:
        payload.update(extra)
    return jsonify(payload), 400


def _unprocessable(msg: str, **extra):
    payload = {"ok": False, "error": msg}
    if extra:
        payload.update(extra)
    return jsonify(payload), 422


def _server_error(msg: str, *, exc: Optional[BaseException] = None):
    """
    Standardized server error. If app.debug is True, include traceback for quick diagnosis.
    """
    payload = {"ok": False, "error": msg}
    if exc is not None:
        current_app.logger.exception(msg)
        if current_app.debug:
            payload["debug"] = {
                "type": type(exc).__name__,
                "message": str(exc),
                "traceback": traceback.format_exc(limit=8),
            }
    return jsonify(payload), 500


def _coerce_float(val: Any) -> Optional[float]:
    try:
        return float(val)
    except Exception:
        return None


def _parse_incoming() -> Tuple[
    Optional[str],
    str,
    Optional[str],
    Optional[float],
    List[Any],
    Optional[Any],
    Optional[str],
    Optional[str],
]:
    """
    Parse request payload from either JSON or multipart/form-data.

    Returns:
        (message, persona, model, temperature, history, file_obj, session_id, provider)
    """
    msg: Optional[str] = None
    persona: str = "default"  # default means "no special system prompt"
    model: Optional[str] = None
    temperature: Optional[float] = None
    history: List[Any] = []
    file_obj: Optional[Any] = None
    session_id: Optional[str] = None
    provider: Optional[str] = None

    ctype = (request.content_type or "").lower()

    if "multipart/form-data" in ctype:
        # Browser FormData
        msg = (request.form.get("message") or "").strip()
        p = (request.form.get("persona") or "").strip()
        if p:
            persona = p
        model = request.form.get("model")
        temperature = _coerce_float(request.form.get("temperature"))
        # History rarely sent via FormData; ignore unless you later add JSON-in-form
        file_obj = request.files.get("file")
        sid = (request.form.get("session_id") or "").strip()
        if sid:
            session_id = sid
        prov = (request.form.get("provider") or "").strip()
        if prov:
            provider = prov

    else:
        # JSON body
        payload: Dict[str, Any] = request.get_json(silent=True) or {}
        msg = (payload.get("message") or "").strip()
        p = (payload.get("persona") or "").strip()
        if p:
            persona = p
        model = payload.get("model")
        temperature = _coerce_float(payload.get("temperature"))
        h = payload.get("history")
        if isinstance(h, list):
            history = h
        sid = (payload.get("session_id") or "").strip()
        if sid:
            session_id = sid
        prov = (payload.get("provider") or "").strip()
        if prov:
            provider = prov

    return msg, persona, model, temperature, history, file_obj, session_id, provider


def _to_messages(
    msg_text: str,
    history: List[Any],
) -> List[Union[ChatMessage, Dict[str, Any], str]]:
    """
    Convert optional incoming `history` plus current user message into the
    `messages` iterable expected by generate_response(...).
    """
    messages: List[Union[ChatMessage, Dict[str, Any], str]] = []
    for item in history:
        if isinstance(item, dict) and ("role" in item and "content" in item):
            messages.append({"role": item["role"], "content": str(item["content"])})
        elif isinstance(item, ChatMessage):
            messages.append(item)
    messages.append(msg_text)
    return messages


# -------- Persona prompt resolution -------- #


def _personas_root() -> Path:
    return (
        Path(current_app.root_path)
        / "api"
        / "v1"
        / "chatbot"
        / "references"
        / "personas"
    )


def _normalize_id(name: str) -> str:
    """Normalize persona ID: lowercase, replace spaces and underscores with hyphens"""
    return name.strip().lower().replace(" ", "-").replace("_", "-") if name else ""


def _resolve_persona_file(persona_id: str) -> Optional[Path]:
    """
    Search for the persona file (md/yml/yaml) using the same rules as the personas blueprint.
    """
    base = _personas_root()
    if not persona_id:
        return None
    pid = _normalize_id(persona_id)

    # 1) directory search
    dir_path = base / pid
    if dir_path.is_dir():
        candidates: List[Path] = []
        for p in dir_path.rglob("*"):
            if not p.is_file():
                continue
            if p.suffix.lower() not in {".md", ".yml", ".yaml"}:
                continue
            candidates.append(p)
        # Prefer files with "-persona" in the name, then alphabetical
        candidates.sort(
            key=lambda p: ("-persona" not in p.stem.lower(), p.name.lower())
        )
        if candidates:
            return candidates[0]

    # 2) flat file fallback
    for ext in (".md", ".yml", ".yaml"):
        p = base / f"{pid}{ext}"
        if p.exists() and p.is_file():
            return p

    # 3) deep search across ALL subdirectories for matching ID
    # This handles cases like hr-pro/hr-manager.md where directory name != file ID
    for subdir in base.iterdir():
        if not subdir.is_dir():
            continue
        for p in subdir.rglob("*"):
            if not p.is_file():
                continue
            if p.suffix.lower() not in {".md", ".yml", ".yaml"}:
                continue
            # Check if this file's name or frontmatter ID matches
            if pid in p.stem.lower():
                current_app.logger.debug(f"maestro: found {pid} via deep search at {p}")
                return p

    return None


def _load_system_prompt_for_persona(persona_id: str) -> Optional[str]:
    """
    Return the text to be used as system prompt for the given persona.
    - Markdown: entire file content is used as system prompt.
    - YAML: use 'system_prompt' (or 'prompt') key.
    - 'default' or missing file -> None.
    """
    pid = _normalize_id(persona_id or "")
    if not pid or pid == "default":
        return None

    fp = _resolve_persona_file(pid)
    if not fp:
        current_app.logger.debug("maestro: no persona file found for id=%s", pid)
        return None

    try:
        if fp.suffix.lower() == ".md":
            return fp.read_text(encoding="utf-8", errors="ignore").strip() or None
        elif fp.suffix.lower() in {".yml", ".yaml"}:
            try:
                import yaml  # type: ignore
            except Exception:
                current_app.logger.warning(
                    "maestro: PyYAML not installed; cannot load %s", fp
                )
                return None
            data = yaml.safe_load(
                fp.read_text(encoding="utf-8", errors="ignore")
            ) or {}
            if not isinstance(data, dict):
                return None
            return (
                (data.get("system_prompt") or data.get("prompt") or "")
                .strip()
                or None
            )
        else:
            return None
    except Exception as exc:
        current_app.logger.debug(
            "maestro: failed reading persona prompt %s: %s", fp, exc
        )
        return None


def _generate_and_log(
    msg: str,
    persona: str,
    model: Optional[str],
    temperature: Optional[float],
    history: List[Any],
    session_id: Optional[str] = None,
    provider_name: Optional[str] = None,
) -> Tuple[str, int, str]:
    """
    Generate assistant reply and log the conversation turn.

    Dual-provider flow:
    1. If the provider system is available and a provider is specified (or a
       non-default provider is configured), delegate entirely to the provider.
    2. Otherwise, use the legacy path:
       - First tries the agentic RAG pipeline via generate_maestro_response.
       - Falls back to generate_response() (OpenAI Chat Completions).

    Returns (reply_text, latency_ms, provider_used).
    """
    started = time.perf_counter()

    # Load persona system prompt once
    system_prompt = _load_system_prompt_for_persona(persona)
    current_app.logger.debug(
        "[PERSONA DEBUG] Loaded system prompt for persona='%s': %d chars",
        persona,
        len(system_prompt) if system_prompt else 0,
    )

    reply_text: Optional[str] = None
    used_agentic: bool = False
    provider_used: str = "openai"  # default label for legacy path

    # --------------- Provider-based path (new dual-provider) --------------- #
    if _PROVIDERS_AVAILABLE and provider_name:
        try:
            prov = get_provider(provider_name)
            current_app.logger.info(
                "maestro.chat: using provider '%s' for request", prov.name
            )

            result = prov.generate(
                message=msg,
                persona=persona,
                system_prompt=system_prompt,
                model=model,
                temperature=temperature,
                history=history if history else None,
                session_id=session_id,
            )

            reply_text = result.text
            used_agentic = result.agentic_rag
            provider_used = result.provider

        except Exception as exc:
            current_app.logger.warning(
                "maestro.chat: provider '%s' failed; falling back to legacy: %s",
                provider_name,
                exc,
            )
            # Fall through to legacy path below

    # --------- Legacy path (backwards compatible, no provider param) ------- #
    if reply_text is None:
        # Preferred: agentic RAG path
        if _MAESTRO_AGENT_AVAILABLE and generate_maestro_response is not None:
            try:
                sid = session_id or uuid.uuid4().hex
                current_app.logger.debug(
                    "[PERSONA DEBUG] Calling generate_maestro_response with "
                    "persona_name='%s', system_prompt length=%d",
                    persona,
                    len(system_prompt) if system_prompt else 0,
                )
                reply_text = generate_maestro_response(
                    session_id=sid,
                    user_input=msg,
                    persona_name=persona or None,
                    persona_system_prompt=system_prompt,
                )
                used_agentic = True
                provider_used = "openai"
            except Exception as exc:
                used_agentic = False
                current_app.logger.warning(
                    "maestro.chat: agentic RAG pipeline failed; "
                    "falling back to legacy: %s",
                    exc,
                )

        # Fallback: direct OpenAI Chat Completions
        if reply_text is None:
            messages = _to_messages(msg, history)

            resp: ChatResponse = generate_response(
                messages=messages,
                system_prompt=system_prompt,
                model=model,
                temperature=temperature,
            )

            if (resp.finish_reason or "").lower() == "error" and not resp.text:
                raise RuntimeError(
                    f"LLM call failed: {resp.raw.get('error') or 'unknown'}"
                )

            reply_text = (
                resp.text if isinstance(resp.text, str) else str(resp.text or "")
            )
            provider_used = "openai"

    # --------------- Best-effort logging; never break flow ----------------- #
    try:
        from app.api.v1.chatbot.conversation_logger import ConversationLogger

        ConversationLogger.log_turn(
            channel="maestro",
            persona=persona,
            user_message=msg,
            assistant_message=reply_text,
            meta={
                "model": model,
                "temperature": temperature,
                "persona_prompt": bool(system_prompt),
                "agentic_rag": used_agentic,
                "provider": provider_used,
            },
        )
    except Exception as exc:
        current_app.logger.debug(
            "maestro.chat: ConversationLogger skipped: %s", exc
        )

    latency_ms = int((time.perf_counter() - started) * 1000)
    return reply_text, latency_ms, provider_used


# ---------------------------- Routes ---------------------------- #


@bp.get("/health")
def health():
    """Health probe with dual-provider status."""
    provider_info = {}
    default_provider = "openai"
    if _PROVIDERS_AVAILABLE:
        try:
            provider_info = get_available_providers()
            default_provider = get_default_provider_name()
        except Exception:
            pass

    return (
        jsonify(
            {
                "ok": True,
                "feature": "maestro",
                "version": "2.0.0",  # bumped for dual-provider support
                "dual_provider": _PROVIDERS_AVAILABLE,
                "default_provider": default_provider,
                "agentic_rag_enabled": _MAESTRO_AGENT_AVAILABLE,
                "maestro_agent_available": _MAESTRO_AGENT_AVAILABLE,
                "providers": provider_info,
            }
        ),
        200,
    )


@bp.get("/providers")
def providers():
    """List available chat providers and their health status."""
    if not _PROVIDERS_AVAILABLE:
        return (
            jsonify(
                {
                    "ok": True,
                    "providers": {
                        "openai": {"provider": "openai", "available": True},
                    },
                    "default": "openai",
                }
            ),
            200,
        )

    return (
        jsonify(
            {
                "ok": True,
                "providers": get_available_providers(),
                "default": get_default_provider_name(),
            }
        ),
        200,
    )


@bp.post("/chat")
@require_auth  # ✅ Require authentication
@sanitize_request_json()  # ✅ Prevent NoSQL injection
def chat():
    """
    JSON chat endpoint with dual-provider support.

    Accepts optional fields:
    - ``provider``: ``"openai"`` | ``"bedrock"`` (default from config)
    - ``session_id``: persistent memory key for agentic RAG pipeline
    """
    payload: Dict[str, Any] = request.get_json(silent=True) or {}
    msg = (payload.get("message") or "").strip()
    if not msg:
        return _bad_request("Field 'message' is required")

    persona: str = (payload.get("persona") or "default").strip() or "default"
    model: Optional[str] = payload.get("model")
    temperature: Optional[float] = _coerce_float(payload.get("temperature"))
    history = payload.get("history") or []
    if history and not isinstance(history, list):
        return _unprocessable("Field 'history' must be an array if provided")

    session_id: Optional[str] = (payload.get("session_id") or "").strip() or None
    provider_name: Optional[str] = (payload.get("provider") or "").strip() or None

    try:
        reply, latency_ms, provider_used = _generate_and_log(
            msg=msg,
            persona=persona,
            model=model,
            temperature=temperature,
            history=history,
            session_id=session_id,
            provider_name=provider_name,
        )
    except Exception as exc:
        return _server_error("Failed to generate response", exc=exc)

    return (
        jsonify(
            {
                "ok": True,
                "output": reply,
                "reply": reply,
                "response": reply,
                "persona": persona,
                "provider": provider_used,
                "usage": {"latency_ms": latency_ms},
            }
        ),
        200,
    )


@bp.post("/respond")
@require_auth  # ✅ Require authentication
@sanitize_form_data()  # ✅ Prevent NoSQL injection on form data
def respond():
    """
    Compatibility endpoint: accepts multipart/form-data (FormData) or JSON.
    Mirrors /chat behavior but tolerates file uploads from the browser.

    Dual-provider support via optional ``provider`` field.
    """
    msg, persona, model, temperature, history, file_obj, session_id, provider_name = (
        _parse_incoming()
    )

    if not msg:
        return _bad_request("Field 'message' is required")

    if history and not isinstance(history, list):
        return _unprocessable("Field 'history' must be an array if provided")

    # Optional: handle file_obj (OCR, parsing, etc.). For now, safely ignore but log basic info.
    try:
        if file_obj:
            current_app.logger.debug(
                "maestro.respond: received file name=%s content_type=%s size=%s",
                getattr(file_obj, "filename", None),
                getattr(file_obj, "content_type", None),
                getattr(file_obj, "content_length", None),
            )
    except Exception:
        pass

    try:
        reply, latency_ms, provider_used = _generate_and_log(
            msg=msg,
            persona=persona,
            model=model,
            temperature=temperature,
            history=history,
            session_id=session_id,
            provider_name=provider_name,
        )
    except Exception as exc:
        return _server_error("Failed to generate response", exc=exc)

    return (
        jsonify(
            {
                "ok": True,
                "reply": reply,
                "response": reply,
                "message": reply,
                "output": reply,
                "persona": persona,
                "provider": provider_used,
                "usage": {"latency_ms": latency_ms},
            }
        ),
        200,
    )
