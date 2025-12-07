# app/api/v1/chatbot/core/bp.py
# -*- coding: utf-8 -*-
"""
Enhanced Chatbot API blueprint with hybrid multi-agent orchestration.

Combines the best features from both systems:
- Industry context detection (fine dining, executive roles)
- Quality review integration
- Priority-based token allocation
- Structured persona loading
- Parallel execution

Routes:
- GET  /api/v1/chatbot/core/health        -> basic health probe
- POST /api/v1/chatbot/core/chat          -> generate response with multi-agent support
- GET  /api/v1/chatbot/core/personas      -> list available personas
- POST /api/v1/chatbot/core/analyze       -> analyze prompt (debug)

Features:
- Multi-agent orchestration for complex tasks
- Industry-specific context injection
- Quality control review
- Token budget management
- Preserves all original functionality
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, Optional
from logging import getLogger

from flask import Blueprint, current_app, jsonify, request, session

# Rate limiting
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Existing imports
from app.api.v1.chatbot.conversation_logger import ConversationLogger

# Import hybrid orchestrator
from app.api.v1.chatbot.multi_agent_orchestrator import (
    MultiAgentOrchestrator,
    PersonaLoader,
    IndustryContextAnalyzer,
    TaskIntentAnalyzer,
    PersonaAgentMapper,
    create_orchestrator
)

log = getLogger(__name__)

bp = Blueprint(
    "chatbot_core",
    __name__,
    url_prefix="/api/v1/chatbot/core",
)

# Global orchestrator instance (lazy initialization)
_orchestrator: Optional[MultiAgentOrchestrator] = None

# Global limiter instance (initialized by application factory)
limiter: Optional[Limiter] = None

def set_limiter(limiter_instance: Limiter):
    """Set the limiter instance (called from application factory)."""
    global limiter
    limiter = limiter_instance


def _get_orchestrator() -> MultiAgentOrchestrator:
    """Get or create the multi-agent orchestrator instance"""
    global _orchestrator
    
    if _orchestrator is None:
        # Get personas and system directories from config
        try:
            from app.config.chatbot.maestro_config import MAESTRO_CONFIG
            personas_dir_str = MAESTRO_CONFIG.get('personas_dir')
            system_dir_str = MAESTRO_CONFIG.get('system_dir')
            
            personas_dir = Path(personas_dir_str) if personas_dir_str else None
            system_dir = Path(system_dir_str) if system_dir_str else None
        except Exception as e:
            log.warning(f"Could not load maestro config: {e}")
            # Fallback to canonical persona directory
            app_dir = Path(__file__).resolve().parents[4]
            personas_dir = app_dir / "api" / "v1" / "features" / "chatbot" / "personas"
            chatbot_root = app_dir / "api" / "v1" / "chatbot"
            system_dir = chatbot_root / "references" / "system"
        
        # Create orchestrator using factory function
        _orchestrator = create_orchestrator(
            personas_dir=personas_dir,
            system_dir=system_dir,
            max_workers=4,
            token_budget=150000,
            enable_parallel=True
        )
        
        log.info("Hybrid multi-agent orchestrator initialized with quality control")
    
    return _orchestrator


# --------------------------
# helpers
# --------------------------
def _ensure_history() -> list[dict[str, Any]]:
    """Session-backed short conversation history for /chat."""
    if "chatbot_core_history" not in session:
        session["chatbot_core_history"] = []
    return session["chatbot_core_history"]


def _json_error(message: str, status: int = 400, **extra):
    payload = {"ok": False, "error": message}
    if extra:
        payload.update(extra)
    return jsonify(payload), status


# --------------------------
# routes
# --------------------------
@bp.get("/health")
def health():
    """Liveness/readiness probe."""
    return jsonify(
        {
            "ok": True,
            "service": "chatbot-core",
            "version": "2.1.0",
            "features": {
                "multi_agent": True,
                "parallel_execution": True,
                "industry_context": True,
                "quality_review": True,
                "priority_allocation": True
            }
        }
    )


@bp.post("/chat")
def chat_handler():
    """Generate a response for a single user message with multi-agent support.

    Expected JSON payload:
    {
      "message": "text",             # required
      "persona": "default" | str,    # optional
      "model":   "<model-id>",       # optional
      "temperature": float,          # optional
      "enable_multi_agent": bool     # optional (default: True)
    }
    """
    data: Dict[str, Any] = {}
    try:
        data = request.get_json(silent=True) or {}
    except Exception:
        return _json_error("Invalid JSON body", 400)

    user_text: str = (data.get("message") or "").strip()
    if not user_text:
        return _json_error("Field 'message' is required", 400)

    persona: str = (data.get("persona") or "default").strip() or "default"
    model: Optional[str] = (data.get("model") or None)
    temperature: Optional[float] = data.get("temperature")
    enable_multi_agent: bool = data.get("enable_multi_agent", True)

    # Basic rate limiting hook
    limiter = current_app.extensions.get("limiter") if hasattr(current_app, "extensions") else None
    if limiter:
        pass

    started = time.perf_counter()

    # Compose history
    history = _ensure_history()
    history.append({"role": "user", "content": user_text, "ts": time.time()})

    # Generate response using hybrid orchestrator
    try:
        if enable_multi_agent:
            orchestrator = _get_orchestrator()
            result = orchestrator.orchestrate(
                user_message=user_text,
                persona=persona,
                history=[m for m in history if m.get("role") in ("user", "assistant")],
                model=model,
                temperature=temperature
            )
            
            assistant_text = result.primary_response
            
            # Log orchestration details
            log.info(
                f"Orchestration complete: {result.task_type}, "
                f"{len(result.agent_executions)} agents, {result.total_tokens} tokens, "
                f"{result.total_time:.2f}s"
            )
            
            # Include orchestration metadata in response
            orchestration_meta = {
                "multi_agent": True,
                "task_type": result.task_type,
                "agents_used": [e.agent_id for e in result.agent_executions],
                "successful_agents": result.metadata.get('successful_agents', []),
                "total_tokens": result.total_tokens,
                "orchestration_time": result.total_time,
                "synthesis_method": result.synthesis_method,
                "industry_contexts": result.metadata.get('context_types', {}),
                "detected_intents": result.metadata.get('intents', {})
            }
        else:
            # Fallback to single-agent execution
            from app.api.v1.chatbot.responses import generate_response, ChatMessage
            orchestrator = _get_orchestrator()
            persona_def = orchestrator.persona_loader.load_persona(persona)
            system_prompt = persona_def.content if persona_def else ""
            
            # Add industry context even for single agent
            industry_context = IndustryContextAnalyzer.detect_context(user_text)
            if industry_context:
                system_prompt = industry_context + "\n" + system_prompt
            
            messages = []
            for msg in history:
                if msg.get("role") in ("user", "assistant"):
                    messages.append(ChatMessage(
                        role=msg.get("role"),
                        content=msg.get("content", "")
                    ))
            messages.append(ChatMessage(role="user", content=user_text))
            
            response = generate_response(
                messages=messages,
                system_prompt=system_prompt,
                model=model,
                temperature=temperature
            )
            assistant_text = response.text
            orchestration_meta = {
                "multi_agent": False,
                "industry_context_applied": bool(industry_context)
            }

    except Exception as e:
        current_app.logger.exception("chatbot-core: generate_response failed")
        return _json_error("Failed to generate response", 500, detail=str(e))

    # Append assistant turn to history
    history.append({"role": "assistant", "content": assistant_text, "ts": time.time()})

    # Persist conversation log
    try:
        ConversationLogger.log_turn(
            channel="chatbot-core",
            persona=persona,
            user_message=user_text,
            assistant_message=assistant_text,
            meta={
                "model": model, 
                "temperature": temperature,
                **orchestration_meta
            },
        )
    except Exception as log_exc:
        current_app.logger.debug("ConversationLogger skipped: %s", log_exc)

    latency_ms = int((time.perf_counter() - started) * 1000)
    
    response_payload = {
        "ok": True,
        "output": assistant_text,
        "persona": persona,
        "usage": {
            "latency_ms": latency_ms, 
            "cached": False,
            **orchestration_meta
        },
        "history_len": len(history),
    }
    
    return jsonify(response_payload), 200


@bp.get("/personas")
def list_personas():
    """List available personas"""
    try:
        orchestrator = _get_orchestrator()
        personas = []
        
        if orchestrator.persona_loader.personas_dir:
            for persona_dir in orchestrator.persona_loader.personas_dir.iterdir():
                if persona_dir.is_dir():
                    persona_id = persona_dir.name
                    persona_def = orchestrator.persona_loader.load_persona(persona_id)
                    if persona_def:
                        personas.append({
                            "id": persona_id,
                            "name": persona_def.name,
                            "title": persona_def.title,
                            "description": persona_def.description,
                            "model": persona_def.model
                        })
        
        return jsonify({
            "ok": True,
            "personas": personas
        }), 200
        
    except Exception as e:
        log.error(f"Error listing personas: {e}")
        return _json_error("Failed to list personas", 500)


@bp.post("/analyze")
def analyze_prompt():
    """
    Analyze a prompt to show what industry contexts, intents, and agents would be used.
    Useful for debugging and understanding orchestration behavior.
    """
    data: Dict[str, Any] = {}
    try:
        data = request.get_json(silent=True) or {}
    except Exception:
        return _json_error("Invalid JSON body", 400)

    message: str = (data.get("message") or "").strip()
    if not message:
        return _json_error("Field 'message' is required", 400)

    persona: str = (data.get("persona") or "default").strip()

    try:
        # Analyze industry context
        context_types = IndustryContextAnalyzer.get_context_types(message)
        industry_context = IndustryContextAnalyzer.detect_context(message)
        
        # Analyze task intents
        intents = TaskIntentAnalyzer.analyze(message)
        
        # Get recommended agents
        agent_names = PersonaAgentMapper.get_agents(persona, intents)
        
        # Get priority information
        from app.api.v1.chatbot.multi_agent_orchestrator import AgentPriorityManager
        token_allocations = AgentPriorityManager.allocate_tokens(agent_names, context_types, 8192)
        
        agent_details = []
        for agent_name in agent_names:
            priority, weight = AgentPriorityManager.get_priority(agent_name, context_types)
            agent_details.append({
                "name": agent_name,
                "priority": priority,
                "weight": weight,
                "tokens_allocated": token_allocations.get(agent_name, 0)
            })
        
        return jsonify({
            "ok": True,
            "analysis": {
                "message": message,
                "persona": persona,
                "industry_contexts": {
                    k: v for k, v in context_types.items() if v
                },
                "industry_context_text": industry_context[:500] + "..." if len(industry_context) > 500 else industry_context,
                "detected_intents": {
                    k: v for k, v in intents.items() if v
                },
                "recommended_agents": agent_names,
                "agent_details": agent_details,
                "multi_agent_recommended": len(agent_names) > 1,
                "quality_review_included": "quality-reviewer" in agent_names
            }
        }), 200
        
    except Exception as e:
        log.error(f"Error analyzing prompt: {e}")
        return _json_error("Failed to analyze prompt", 500)


@bp.post("/reload-personas")
def reload_personas():
    """Reload persona cache (admin/debug endpoint)"""
    try:
        orchestrator = _get_orchestrator()
        orchestrator.persona_loader.clear_cache()

        return jsonify({
            "ok": True,
            "message": "Persona cache cleared and will reload on next request"
        }), 200

    except Exception as e:
        log.error(f"Error reloading personas: {e}")
        return _json_error("Failed to reload personas", 500)


# --------------------------
# HR Assistant RAG Endpoints
# --------------------------
@bp.post("/hr/jd")
def hr_generate_jd():
    """
    Generate a job description using HR Assistant with RAG integration.

    This endpoint provides value-first responses using the employment roles
    database to deliver complete, accurate job descriptions immediately.

    Expected JSON payload:
    {
      "role_hint": "Senior Sous Chef" | "BOH-FD-SRM-201",  # Role title or ID
      "notes": "Additional requirements or context",         # Optional
      "role_id": "BOH-FD-SRM-201"                           # Alternative to role_hint
    }

    Returns:
    {
      "ok": true,
      "markdown": "# Job Description\\n...",
      "usage": {"model": "...", ...},
      "validation": {
        "passed": true,
        "errors": []
      }
    }
    """
    started = time.perf_counter()

    data: Dict[str, Any] = {}
    try:
        data = request.get_json(silent=True) or {}
    except Exception:
        return _json_error("Invalid JSON body", 400)

    # Extract parameters (support multiple field names for compatibility)
    role_hint = (
        data.get("role_hint") or
        data.get("role_id") or
        data.get("title") or
        ""
    ).strip()

    notes = data.get("notes", "").strip()

    if not role_hint and not notes:
        return _json_error(
            "Either 'role_hint' or 'notes' is required",
            400,
            hint="Provide a role title (e.g., 'Senior Sous Chef') or role ID (e.g., 'BOH-FD-SRM-201')"
        )

    try:
        # Import and call the HR assistant
        from app.api.v1.features.maestro.personas.hr_assistant import generate_hr_jd

        log.info(f"Generating JD for role_hint='{role_hint}', notes='{notes[:50] if notes else ''}'")

        result = generate_hr_jd(role_hint=role_hint, user_notes=notes)

        # Check for errors
        if result.get("error"):
            log.error(f"HR JD generation error: {result['error']}")
            return jsonify({
                "ok": False,
                "error": "Failed to generate job description",
                "detail": result["error"],
                "usage": result.get("usage", {})
            }), 500

        latency_ms = int((time.perf_counter() - started) * 1000)

        response = {
            "ok": True,
            "markdown": result.get("text", ""),
            "usage": {
                **result.get("usage", {}),
                "latency_ms": latency_ms
            },
            "validation": {
                "passed": result.get("validation_passed", True),
                "errors": result.get("validation_errors", [])
            }
        }

        # Log validation warnings if present
        if not result.get("validation_passed"):
            log.warning(
                f"JD validation warnings: {result.get('validation_errors')}"
            )

        return jsonify(response), 200

    except ImportError as e:
        log.error(f"Could not import HR assistant module: {e}")
        return _json_error(
            "HR assistant module not available",
            500,
            detail="Module import failed - check installation"
        )
    except Exception as e:
        log.exception("HR JD generation failed unexpectedly")
        return _json_error(
            "Unexpected error during job description generation",
            500,
            detail=str(e)
        )


@bp.get("/hr/roles/search")
def hr_roles_search():
    """
    Search employment roles database (debug/utility endpoint).

    Query parameters:
    - q: Search query (role title or keywords)
    - limit: Maximum results (default: 10, max: 50)

    Returns:
    {
      "ok": true,
      "results": [
        {
          "role_id": "BOH-FD-SRM-201",
          "job_title": "Senior Sous Chef - Fine Dining",
          "job_class": "Senior Management"
        },
        ...
      ],
      "count": 3
    }
    """
    query = request.args.get("q", "").strip()
    if not query:
        return _json_error("Query parameter 'q' is required", 400)

    try:
        limit = min(int(request.args.get("limit", "10")), 50)
    except ValueError:
        limit = 10

    try:
        from app.api.v1.chatbot.services.employment_role_search import (
            EmploymentRoleSearchService
        )

        service = EmploymentRoleSearchService()
        results = service.search_roles(query, limit=limit)

        return jsonify({
            "ok": True,
            "results": [
                {
                    "role_id": r.role_id,
                    "job_title": r.job_title,
                    "job_class": r.job_class
                }
                for r in results
            ],
            "count": len(results)
        }), 200

    except Exception as e:
        log.error(f"Role search failed: {e}")
        return _json_error("Role search failed", 500, detail=str(e))


@bp.get("/hr/roles/get")
def hr_role_get():
    """
    Get a specific employment role by ID (debug/utility endpoint).

    Query parameters:
    - role_id: Role identifier (e.g., "BOH-FD-SRM-201")

    Returns:
    {
      "ok": true,
      "role": {
        "role_id": "BOH-FD-SRM-201",
        "job_title": "Senior Sous Chef - Fine Dining",
        "job_class": "Senior Management",
        "job_description": "...",
        "responsibilities": ["...", "..."],
        "qualifications": ["...", "..."]
      }
    }
    """
    role_id = request.args.get("role_id", "").strip()
    if not role_id:
        return _json_error("Query parameter 'role_id' is required", 400)

    try:
        from app.api.v1.chatbot.services.employment_role_search import (
            EmploymentRoleSearchService
        )

        service = EmploymentRoleSearchService()
        result = service.get_role_by_id(role_id)

        if not result:
            return _json_error(f"Role not found: {role_id}", 404)

        return jsonify({
            "ok": True,
            "role": {
                "role_id": result.role_id,
                "job_title": result.job_title,
                "job_class": result.job_class,
                "job_description": result.job_description,
                "responsibilities": result.responsibilities,
                "qualifications": result.qualifications
            }
        }), 200

    except Exception as e:
        log.error(f"Role get failed: {e}")
        return _json_error("Failed to retrieve role", 500, detail=str(e))