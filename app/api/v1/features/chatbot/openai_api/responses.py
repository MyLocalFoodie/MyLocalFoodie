# app/api/v1/chatbot/responses.py
# -*- coding: utf-8 -*-
"""
Utility helpers for normalizing LLM/chat responses and building message
payloads. Migrated to OpenAI Responses API exclusively.

Updates:
- Migrated from Chat Completions API to Responses API
- Added support for reasoning controls (effort: none, low, medium, high)
- Added support for verbosity controls (low, medium, high)
- Enhanced error handling for refusals, incomplete responses, content_filter
- Supports semantic streaming events
- Enhanced with multi-agent orchestration support for persona-based workflows
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, Iterable, List, Literal, Optional, Tuple, Union, Generator
from logging import getLogger

log = getLogger(__name__)

Role = Literal["system", "user", "assistant", "tool", "function"]
ReasoningEffort = Literal["none", "low", "medium", "high"]
TextVerbosity = Literal["low", "medium", "high"]

# --------------------------------------------------------------------------- #
# Message & Response shaping
# --------------------------------------------------------------------------- #

@dataclass
class ChatMessage:
    """Message structure compatible with Responses API input format."""
    role: Role
    content: str
    name: Optional[str] = None  # for function/tool messages
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_openai(self) -> Dict[str, Any]:
        """Convert to an OpenAI-compatible message dict for Responses API input."""
        data: Dict[str, Any] = {"role": self.role, "content": self.content}
        if self.name:
            data["name"] = self.name
        if self.metadata:
            data["metadata"] = self.metadata
        return data


@dataclass
class ToolCall:
    """Tool call structure from Responses API."""
    id: str
    type: str
    function_name: Optional[str] = None
    arguments_json: Optional[str] = None


@dataclass
class ChatResponse:
    """Normalized assistant response from Responses API."""
    text: str
    role: Role = "assistant"
    finish_reason: Optional[str] = None
    model: Optional[str] = None
    usage_tokens_prompt: Optional[int] = None
    usage_tokens_completion: Optional[int] = None
    usage_tokens_total: Optional[int] = None
    tool_calls: List[ToolCall] = field(default_factory=list)
    status: Optional[str] = None  # complete, incomplete
    incomplete_reason: Optional[str] = None  # max_output_tokens, content_filter, etc.
    refusal: Optional[str] = None  # refusal text if any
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
    """Build a system message for Responses API input."""
    return ChatMessage(role="system", content=content or "")


def build_user_message(content: str) -> ChatMessage:
    """Build a user message for Responses API input."""
    return ChatMessage(role="user", content=content or "")


def build_assistant_message(content: str) -> ChatMessage:
    """Build an assistant message for Responses API input."""
    return ChatMessage(role="assistant", content=content or "")


def messages_to_responses_input(
    history: Iterable[Union[ChatMessage, Dict[str, Any]]],
    system_prompt: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Convert internal message objects to the list format accepted by OpenAI
    Responses API `input` parameter. Optionally prepend a system prompt.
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


# Legacy alias for backward compatibility
def messages_to_openai(
    history: Iterable[Union[ChatMessage, Dict[str, Any]]],
    system_prompt: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Legacy alias - redirects to messages_to_responses_input."""
    return messages_to_responses_input(history, system_prompt)


def _extract_tool_calls_from_message(message_dict: Dict[str, Any]) -> List[ToolCall]:
    """Extract tool calls from a message dictionary."""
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


def normalize_responses_api_response(payload: Dict[str, Any]) -> ChatResponse:
    """
    Normalize an OpenAI Responses API response into a ChatResponse.

    Handles:
    - response.output structure with message items
    - output_text content extraction
    - refusal detection
    - incomplete response handling
    - status and incomplete_details
    """
    text_chunks: List[str] = []
    finish_reason = None
    model = payload.get("model")
    status = payload.get("status")  # "complete" or "incomplete"
    incomplete_reason = None
    refusal = None
    tool_calls: List[ToolCall] = []

    # Extract usage information
    usage = payload.get("usage") or {}
    usage_prompt = usage.get("input_tokens") or usage.get("prompt_tokens")
    usage_completion = usage.get("output_tokens") or usage.get("completion_tokens")
    usage_total = usage.get("total_tokens")

    # Handle incomplete responses
    if status == "incomplete":
        incomplete_details = payload.get("incomplete_details") or {}
        incomplete_reason = incomplete_details.get("reason")  # max_output_tokens, content_filter, etc.
        log.warning(f"Response incomplete: {incomplete_reason}")

    # Extract text from response.output structure
    output = payload.get("output") or []
    for item in output:
        if not isinstance(item, dict):
            continue

        # Extract content from message items
        content_list = item.get("content") or []
        if not isinstance(content_list, list):
            continue

        for content in content_list:
            if not isinstance(content, dict):
                continue

            content_type = content.get("type")

            # Handle output_text (standard text output)
            if content_type == "output_text":
                text_obj = content.get("text")
                if isinstance(text_obj, dict):
                    text_chunks.append(text_obj.get("value", ""))
                elif isinstance(text_obj, str):
                    text_chunks.append(text_obj)

            # Handle text content
            elif content_type == "text":
                if isinstance(content.get("text"), str):
                    text_chunks.append(content.get("text"))

            # Handle refusals
            elif content_type == "refusal":
                refusal = content.get("refusal", "")
                log.warning(f"Response refused: {refusal}")

        # Extract tool calls if present
        item_tool_calls = item.get("tool_calls")
        if isinstance(item_tool_calls, list):
            tool_calls.extend(_extract_tool_calls_from_message({"tool_calls": item_tool_calls}))

        # Extract finish reason
        if "finish_reason" in item:
            finish_reason = item.get("finish_reason")

    text = "\n".join(chunk for chunk in text_chunks if chunk)

    return ChatResponse(
        text=text,
        role="assistant",
        finish_reason=finish_reason,
        model=model,
        usage_tokens_prompt=usage_prompt,
        usage_tokens_completion=usage_completion,
        usage_tokens_total=usage_total,
        tool_calls=tool_calls,
        status=status,
        incomplete_reason=incomplete_reason,
        refusal=refusal,
        raw=payload,
    )


# Legacy alias for backward compatibility
def normalize_openai_response(payload: Dict[str, Any]) -> ChatResponse:
    """Legacy alias - redirects to normalize_responses_api_response."""
    return normalize_responses_api_response(payload)


# --------------------------------------------------------------------------- #
# Convenience helpers
# --------------------------------------------------------------------------- #

def to_history(
    user_text: str,
    prior: Optional[Iterable[Union[ChatMessage, Dict[str, Any]]]] = None,
    system_prompt: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """
    Build a messages array for Responses API input, optionally with a system
    prompt, and append a user message.

    Returns (input_messages, system_prompt_used).
    """
    history: List[Union[ChatMessage, Dict[str, Any]]] = list(prior or [])
    history.append(build_user_message(user_text))
    return messages_to_responses_input(history, system_prompt), system_prompt


# --------------------------------------------------------------------------- #
# LLM invocation using Responses API (exported symbol expected by chatbot.core.chatbot)
# --------------------------------------------------------------------------- #

def _default_model() -> str:
    """Get default model from environment or use GPT-5.1."""
    return os.getenv("OPENAI_MODEL", "gpt-5.1")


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
    reasoning_effort: Optional[ReasoningEffort] = None,
    text_verbosity: Optional[TextVerbosity] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    stream: bool = False,
    client: Optional[Any] = None,
    **kwargs: Any,
) -> Union[ChatResponse, str, Generator[str, None, None]]:
    """
    Enhanced wrapper around OpenAI Responses API with multi-agent support.

    Supports both legacy usage (messages) and new usage (prompt + persona + history).
    When persona is provided and matches multi-agent patterns, orchestrates multiple
    agents in parallel for comprehensive responses.

    Args:
        messages: Legacy parameter - iterable of message objects/dicts/strings
        prompt: User's current prompt (alternative to messages)
        persona: Active persona identifier for multi-agent orchestration
        history: Conversation history (alternative to messages)
        system_prompt: System-level instructions
        model: LLM model identifier (default: gpt-5.1)
        temperature: Generation temperature
        top_p: Nucleus sampling parameter
        max_tokens: Maximum tokens to generate
        reasoning_effort: Reasoning effort level (none, low, medium, high)
        text_verbosity: Text verbosity level (low, medium, high)
        tools: Function calling tools
        tool_choice: Tool selection strategy
        metadata: Additional metadata
        stream: Enable streaming responses
        client: OpenAI client instance
        **kwargs: Additional parameters

    Returns:
        ChatResponse object, string (for multi-agent), or Generator (for streaming)

    NOTE: This function is imported by app.api.v1.chatbot.core.chatbot.
    """

    # Multi-agent orchestration for persona-based workflows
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

    # Standard Responses API flow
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

    input_messages = messages_to_responses_input(normalized, system_prompt)

    # Resolve model
    mdl = model or _default_model()

    # Acquire client if not provided
    if client is None:
        try:
            from openai import OpenAI  # type: ignore
            client = OpenAI()
        except Exception as e:
            log.warning("OpenAI client unavailable: %s", e)
            return ChatResponse(
                text="",
                model=mdl,
                finish_reason="error",
                status="error",
                raw={
                    "error": "openai_client_unavailable",
                    "detail": str(e),
                    "note": "Set OPENAI_API_KEY and install openai>=1.0",
                },
            )

    # Build Responses API request parameters
    try:
        create_kwargs: Dict[str, Any] = {
            "model": mdl,
            "input": input_messages,  # Responses API uses 'input' not 'messages'
        }

        if temperature is not None:
            create_kwargs["temperature"] = float(temperature)
        if top_p is not None:
            create_kwargs["top_p"] = float(top_p)
        if max_tokens is not None:
            create_kwargs["max_output_tokens"] = int(max_tokens)  # Responses API param

        # Reasoning controls
        if reasoning_effort is not None:
            create_kwargs["reasoning"] = {"effort": reasoning_effort}

        # Verbosity controls
        if text_verbosity is not None:
            create_kwargs["text"] = {"verbosity": text_verbosity}

        if tools is not None:
            create_kwargs["tools"] = tools
        if tool_choice is not None:
            create_kwargs["tool_choice"] = tool_choice
        if metadata is not None:
            create_kwargs["metadata"] = metadata

        # Streaming support
        if stream:
            create_kwargs["stream"] = True

        # Call Responses API: client.responses.create(...)
        if stream:
            return _stream_responses_api(client, create_kwargs, mdl)
        else:
            resp = client.responses.create(**create_kwargs)  # type: ignore[attr-defined]
            payload = _to_plain_dict(resp)
            return normalize_responses_api_response(payload)

    except Exception as e:
        log.error("Responses API call failed: %s", e)
        return ChatResponse(
            text="",
            model=mdl,
            finish_reason="error",
            status="error",
            raw={
                "error": "responses_api_call_failed",
                "detail": str(e),
            },
        )


def _stream_responses_api(
    client: Any,
    create_kwargs: Dict[str, Any],
    model: str
) -> Generator[str, None, None]:
    """
    Handle streaming Responses API calls with semantic event handling.

    Yields text deltas as they arrive.
    """
    try:
        stream = client.responses.create(**create_kwargs)

        for event in stream:
            event_dict = _to_plain_dict(event)
            event_type = event_dict.get("type")

            # Handle semantic streaming events
            if event_type == "response.output_text.delta":
                delta = event_dict.get("delta", "")
                if delta:
                    yield delta

            elif event_type == "response.output_text.done":
                # Text generation completed for this segment
                continue

            elif event_type == "response.done":
                # Full response completed
                log.info("Streaming response completed")
                break

            elif event_type == "response.failed":
                # Response failed
                error_info = event_dict.get("error", {})
                log.error(f"Streaming response failed: {error_info}")
                yield f"\n\n[Error: {error_info.get('message', 'Unknown error')}]"
                break

            elif event_type == "error":
                # Error event
                error_msg = event_dict.get("error", {}).get("message", "Unknown error")
                log.error(f"Streaming error: {error_msg}")
                yield f"\n\n[Error: {error_msg}]"
                break

    except Exception as e:
        log.error(f"Streaming failed: {e}")
        yield f"\n\n[Streaming error: {str(e)}]"


__all__ = [
    "ChatMessage",
    "ChatResponse",
    "ToolCall",
    "build_system_message",
    "build_user_message",
    "build_assistant_message",
    "messages_to_openai",
    "messages_to_responses_input",
    "normalize_openai_response",
    "normalize_responses_api_response",
    "to_history",
    "generate_response",
    "ReasoningEffort",
    "TextVerbosity",
]
