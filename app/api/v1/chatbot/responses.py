# app/api/v1/chatbot/responses.py
# -*- coding: utf-8 -*-
"""
Utility helpers for normalizing LLM/chat responses and building message
payloads. This module is intentionally dependency-light so it can be imported
early (e.g., by preflight verifiers) without pulling the full stack.

Updates:
- Adds `generate_response(...)` so imports from chatbot.core.chatbot succeed.
- Keeps dependency footprint minimal; uses OpenAI v2 client if present and
  degrades gracefully when unavailable or misconfigured.
- Enhanced with multi-agent orchestration support for persona-based workflows.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, Iterable, List, Literal, Optional, Tuple, Union
from logging import getLogger

log = getLogger(__name__)

Role = Literal["system", "user", "assistant", "tool", "function"]

# --------------------------------------------------------------------------- #
# Message & Response shaping
# --------------------------------------------------------------------------- #

@dataclass
class ChatMessage:
    role: Role
    content: str
    name: Optional[str] = None  # for function/tool messages
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_openai(self) -> Dict[str, Any]:
        """Convert to an OpenAI-compatible message dict."""
        data: Dict[str, Any] = {"role": self.role, "content": self.content}
        if self.name:
            data["name"] = self.name
        if self.metadata:
            data["metadata"] = self.metadata
        return data


@dataclass
class ToolCall:
    id: str
    type: str
    function_name: Optional[str] = None
    arguments_json: Optional[str] = None


@dataclass
class ChatResponse:
    """Normalized assistant response."""
    text: str
    role: Role = "assistant"
    finish_reason: Optional[str] = None
    model: Optional[str] = None
    usage_tokens_prompt: Optional[int] = None
    usage_tokens_completion: Optional[int] = None
    usage_tokens_total: Optional[int] = None
    tool_calls: List[ToolCall] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if not isinstance(data.get("raw"), dict):
            data["raw"] = {}
        return data


# --------------------------------------------------------------------------- #
# Builders & normalizers
# --------------------------------------------------------------------------- #

def build_system_message(content: str) -> ChatMessage:
    return ChatMessage(role="system", content=content or "")


def build_user_message(content: str) -> ChatMessage:
    return ChatMessage(role="user", content=content or "")


def build_assistant_message(content: str) -> ChatMessage:
    return ChatMessage(role="assistant", content=content or "")


def messages_to_openai(
    history: Iterable[Union[ChatMessage, Dict[str, Any]]],
    system_prompt: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Convert internal message objects to the list format accepted by OpenAI-style
    chat completion APIs. Optionally prepend a system prompt.
    """
    result: List[Dict[str, Any]] = []
    if system_prompt:
        result.append(build_system_message(system_prompt).to_openai())

    for msg in history:
        if isinstance(msg, ChatMessage):
            result.append(msg.to_openai())
        elif isinstance(msg, dict):
            role = msg.get("role")
            content = msg.get("content")
            if not role or content is None:
                continue
            copy = {"role": role, "content": str(content)}
            if "name" in msg and msg["name"]:
                copy["name"] = msg["name"]
            if "metadata" in msg and msg["metadata"]:
                copy["metadata"] = msg["metadata"]
            result.append(copy)
        else:
            continue

    return result


def _extract_tool_calls(message_dict: Dict[str, Any]) -> List[ToolCall]:
    found: List[ToolCall] = []
    if not isinstance(message_dict, dict):
        return found
    tool_calls = message_dict.get("tool_calls")
    if not isinstance(tool_calls, list):
        return found
    for tc in tool_calls:
        if not isinstance(tc, dict):
            continue
        tc_id = str(tc.get("id") or "")
        ttype = str(tc.get("type") or "function")
        fname = None
        fargs = None
        fn = tc.get("function") or {}
        if isinstance(fn, dict):
            fname = fn.get("name")
            fargs = fn.get("arguments")
        found.append(
            ToolCall(
                id=tc_id,
                type=ttype,
                function_name=fname,
                arguments_json=fargs if isinstance(fargs, str) else None,
            )
        )
    return found


def normalize_openai_response(payload: Dict[str, Any]) -> ChatResponse:
    """
    Normalize an OpenAI-style response (chat.completions or responses API)
    into a ChatResponse.
    """
    text = ""
    finish_reason = None
    model = payload.get("model")

    usage = payload.get("usage") or {}
    usage_prompt = usage.get("prompt_tokens")
    usage_completion = usage.get("completion_tokens")
    usage_total = usage.get("total_tokens")

    tool_calls: List[ToolCall] = []

    choices = payload.get("choices") or []
    if choices:
        choice0 = choices[0] or {}
        finish_reason = choice0.get("finish_reason")
        msg = (choice0.get("message") or {})
        text = (msg.get("content") or "") if isinstance(msg, dict) else ""
        if msg:
            tool_calls = _extract_tool_calls(msg)

    # responses API style (text possibly in payload["output_text"])
    if not text:
        text = str(payload.get("output_text") or "")

    return ChatResponse(
        text=text,
        role="assistant",
        finish_reason=finish_reason,
        model=model,
        usage_tokens_prompt=usage_prompt,
        usage_tokens_completion=usage_completion,
        usage_tokens_total=usage_total,
        tool_calls=tool_calls,
        raw=payload,
    )


# --------------------------------------------------------------------------- #
# Convenience helpers
# --------------------------------------------------------------------------- #

def to_history(
    user_text: str,
    prior: Optional[Iterable[Union[ChatMessage, Dict[str, Any]]]] = None,
    system_prompt: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """
    Build a messages array, optionally with a system prompt, and append a user
    message.
    Returns (openai_messages, system_prompt_used).
    """
    history: List[Union[ChatMessage, Dict[str, Any]]] = list(prior or [])
    history.append(build_user_message(user_text))
    return messages_to_openai(history, system_prompt), system_prompt


# --------------------------------------------------------------------------- #
# LLM invocation (exported symbol expected by chatbot.core.chatbot)
# --------------------------------------------------------------------------- #

def _default_model() -> str:
    # Keep default generic; allow env override.
    return os.getenv("OPENAI_MODEL", "gpt-4.1-mini")


def _to_plain_dict(obj: Any) -> Dict[str, Any]:
    """
    Convert OpenAI SDK objects (which may be Pydantic models) to plain dicts.
    """
    if obj is None:
        return {}
    # OpenAI v2 client responses often have .model_dump()
    md = getattr(obj, "model_dump", None)
    if callable(md):
        try:
            return md()
        except Exception:
            pass
    # Fallback
    if isinstance(obj, dict):
        return obj
    try:
        # Last resort: vars() may work
        return dict(obj)  # type: ignore
    except Exception:
        try:
            return vars(obj)  # type: ignore
        except Exception:
            return {"raw": str(obj)}


def generate_response(
    messages: Optional[Iterable[Union[ChatMessage, Dict[str, Any], str]]] = None,
    *,
    prompt: Optional[str] = None,
    persona: Optional[str] = None,
    history: Optional[List[Dict[str, Any]]] = None,
    system_prompt: Optional[str] = None,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    max_tokens: Optional[int] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    client: Optional[Any] = None,
    **kwargs: Any,
) -> Union[ChatResponse, str]:
    """
    Enhanced wrapper around OpenAI v2 Chat Completions API with multi-agent support.
    
    Supports both legacy usage (messages) and new usage (prompt + persona + history).
    When persona is provided and matches multi-agent patterns, orchestrates multiple
    agents in parallel for comprehensive responses.
    
    Args:
        messages: Legacy parameter - iterable of message objects/dicts/strings
        prompt: User's current prompt (alternative to messages)
        persona: Active persona identifier for multi-agent orchestration
        history: Conversation history (alternative to messages)
        system_prompt: System-level instructions
        model: LLM model identifier
        temperature: Generation temperature
        top_p: Nucleus sampling parameter
        max_tokens: Maximum tokens to generate
        tools: Function calling tools
        tool_choice: Tool selection strategy
        metadata: Additional metadata
        client: OpenAI client instance
        **kwargs: Additional parameters
    
    Returns:
        ChatResponse object or string (for multi-agent responses)
    
    NOTE: This function is imported by app.api.v1.chatbot.core.chatbot.
    """
    
    if prompt is not None and persona and persona != 'default':
        try:
            from pathlib import Path
            from app.api.v1.chatbot.multi_agent_orchestrator import orchestrate_multi_agent_response
            from app.config.chatbot.maestro_config import load_maestro_config
            
            config = load_maestro_config()
            personas_dir_str = config.get('personas_dir')
            system_dir_str = config.get('system_dir')
            
            personas_dir = Path(personas_dir_str) if personas_dir_str else None
            system_dir = Path(system_dir_str) if system_dir_str else None
            
            if client is None:
                try:
                    from openai import OpenAI
                    client = OpenAI()
                except Exception as e:
                    log.warning("OpenAI client unavailable for multi-agent: %s", e)
                    client = None
            
            if client and (personas_dir or system_dir):
                mdl = model or _default_model()
                temp = temperature if temperature is not None else 0.2
                token_budget = max_tokens or 8192
                
                merged_response, response_metadata = orchestrate_multi_agent_response(
                    prompt=prompt,
                    persona=persona,
                    llm_client=client,
                    model=mdl,
                    temperature=temp,
                    personas_dir=personas_dir,
                    system_dir=system_dir,
                    token_budget=token_budget,
                    max_parallel=4,
                )
                
                log.info(f"Multi-agent response generated: {response_metadata}")
                return merged_response
        
        except Exception as e:
            log.warning("Multi-agent orchestration failed, falling back to standard: %s", e)
    
    if messages is None:
        if prompt is not None:
            messages = [build_user_message(prompt)]
            if history:
                messages = list(history) + list(messages)
        else:
            messages = []

    # Normalize incoming messages (allow simple string for convenience)
    normalized: List[Union[ChatMessage, Dict[str, Any]]] = []
    for m in messages:
        if isinstance(m, str):
            normalized.append(build_user_message(m))
        else:
            normalized.append(m)

    payload_messages = messages_to_openai(normalized, system_prompt)

    # Resolve model
    mdl = model or _default_model()

    # Acquire client if not provided
    if client is None:
        try:
            # OpenAI v2 client style
            from openai import OpenAI  # type: ignore
            client = OpenAI()
        except Exception as e:
            log.warning("OpenAI client unavailable: %s", e)
            return ChatResponse(
                text="",
                model=mdl,
                finish_reason="error",
                raw={
                    "error": "openai_client_unavailable",
                    "detail": str(e),
                    "note": "Set OPENAI_API_KEY and install openai>=1.0",
                },
            )

    # Call Chat Completions endpoint
    try:
        create_kwargs: Dict[str, Any] = {
            "model": mdl,
            "messages": payload_messages,
        }
        if temperature is not None:
            create_kwargs["temperature"] = float(temperature)
        if top_p is not None:
            create_kwargs["top_p"] = float(top_p)
        if max_tokens is not None:
            create_kwargs["max_tokens"] = int(max_tokens)
        if tools is not None:
            create_kwargs["tools"] = tools
        if tool_choice is not None:
            create_kwargs["tool_choice"] = tool_choice
        if metadata is not None:
            create_kwargs["metadata"] = metadata

        # v2 SDK: client.chat.completions.create(...)
        resp = client.chat.completions.create(**create_kwargs)  # type: ignore[attr-defined]
        payload = _to_plain_dict(resp)
        return normalize_openai_response(payload)

    except Exception as e:
        log.error("LLM call failed: %s", e)
        return ChatResponse(
            text="",
            model=mdl,
            finish_reason="error",
            raw={
                "error": "llm_call_failed",
                "detail": str(e),
            },
        )


__all__ = [
    "ChatMessage",
    "ChatResponse",
    "ToolCall",
    "build_system_message",
    "build_user_message",
    "build_assistant_message",
    "messages_to_openai",
    "normalize_openai_response",
    "to_history",
    "generate_response",
]