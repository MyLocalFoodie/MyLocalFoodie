# app/api/v1/chatbot/services/responses_agent/openAI_responses.py
"""
OpenAI Responses API service with full streaming support, error handling,
and reasoning/verbosity controls.

Features:
- Responses API (not Chat Completions)
- Streaming with semantic event handling
- Proper error handling (refusals, incomplete, content_filter)
- Reasoning effort controls (none, low, medium, high)
- Verbosity controls (low, medium, high)
- Tool integration
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Generator, Literal
from logging import getLogger

from openai import OpenAI
from app.config.chatbot.responses_config import (
    DEFAULT_MODEL,
    ToolConfig,
    build_tools_list,
)

log = getLogger(__name__)

_client: Optional[OpenAI] = None

ReasoningEffort = Literal["none", "low", "medium", "high"]
TextVerbosity = Literal["low", "medium", "high"]


def get_client() -> OpenAI:
    """Get or create OpenAI client instance."""
    global _client
    if _client is None:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        _client = OpenAI(api_key=api_key)
    return _client


def _extract_text_from_response(rsp: Any) -> str:
    """
    Extract text from Responses API response.output structure.

    Handles multiple content types:
    - output_text (standard text response)
    - text (simple text)
    - refusal (model refused to respond)
    """
    text_chunks: List[str] = []

    # Access response.output (list of message items)
    output = getattr(rsp, "output", []) or []

    for item in output:
        # Each item has content array
        content_list = getattr(item, "content", []) or []

        for content_item in content_list:
            content_type = getattr(content_item, "type", None)

            # Handle output_text type
            if content_type == "output_text":
                text_obj = getattr(content_item, "text", None)
                if text_obj:
                    # text can be object with .value or string
                    if hasattr(text_obj, "value"):
                        text_chunks.append(text_obj.value)
                    elif isinstance(text_obj, str):
                        text_chunks.append(text_obj)

            # Handle simple text type
            elif content_type == "text":
                text_value = getattr(content_item, "text", None)
                if isinstance(text_value, str):
                    text_chunks.append(text_value)

            # Handle refusal type
            elif content_type == "refusal":
                refusal_text = getattr(content_item, "refusal", "")
                log.warning(f"Model refused: {refusal_text}")
                text_chunks.append(f"[Refusal: {refusal_text}]")

    return "\n".join(chunk for chunk in text_chunks if chunk)


def _check_response_status(rsp: Any) -> Dict[str, Any]:
    """
    Check response status and handle incomplete responses.

    Returns dict with:
    - status: complete, incomplete, error
    - error_type: content_filter, max_output_tokens, etc.
    - error_message: human-readable error
    """
    status = getattr(rsp, "status", "complete")

    if status == "incomplete":
        incomplete_details = getattr(rsp, "incomplete_details", None)
        if incomplete_details:
            reason = getattr(incomplete_details, "reason", "unknown")

            if reason == "content_filter":
                return {
                    "status": "error",
                    "error_type": "content_filter",
                    "error_message": "Content was filtered due to policy violation"
                }
            elif reason == "max_output_tokens":
                return {
                    "status": "incomplete",
                    "error_type": "max_output_tokens",
                    "error_message": "Response truncated due to token limit"
                }
            else:
                return {
                    "status": "incomplete",
                    "error_type": reason,
                    "error_message": f"Response incomplete: {reason}"
                }

    return {"status": "complete", "error_type": None, "error_message": None}


def create_responses_reply(
    payload: Dict[str, Any],
    app=None
) -> Dict[str, Any]:
    """
    Create a response using OpenAI Responses API (non-streaming).

    Expected payload structure:
    {
        "conversation_id": "...",
        "model": "gpt-5.1",
        "system_prompt": "...",
        "tools": {
            "web_search": bool,
            "file_search": bool,
            "code_interpreter": bool,
            "google_connector": bool
        },
        "reasoning": {
            "effort": "none" | "low" | "medium" | "high"
        },
        "text": {
            "verbosity": "low" | "medium" | "high"
        },
        "messages": [
            {"role": "user", "content": "..."},
            ...
        ]
    }

    Returns:
    {
        "conversation_id": "...",
        "output": {...},  # full raw response
        "text": "...",
        "status": "complete" | "incomplete" | "error",
        "error_type": str | None,
        "error_message": str | None,
        "usage": {
            "input_tokens": int,
            "output_tokens": int,
            "total_tokens": int
        }
    }
    """
    try:
        client = get_client()

        # Extract parameters
        model = payload.get("model") or DEFAULT_MODEL
        system_prompt = payload.get("system_prompt") or None
        convo_id = payload.get("conversation_id")

        # Build tool configuration
        tool_cfg = ToolConfig(
            web_search=payload.get("tools", {}).get("web_search", False),
            file_search=payload.get("tools", {}).get("file_search", False),
            code_interpreter=payload.get("tools", {}).get("code_interpreter", False),
            google_connector=payload.get("tools", {}).get("google_connector", False),
        )
        tools = build_tools_list(tool_cfg)

        # Build input messages
        messages: List[Dict[str, str]] = payload.get("messages", [])
        if system_prompt:
            messages = [{"role": "system", "content": system_prompt}] + messages

        # Build API request parameters
        request_params: Dict[str, Any] = {
            "model": model,
            "input": messages,
        }

        # Add tools if configured
        if tools:
            request_params["tools"] = tools

        # Add reasoning controls
        reasoning_config = payload.get("reasoning", {})
        if reasoning_config and "effort" in reasoning_config:
            effort = reasoning_config["effort"]
            if effort in ("none", "low", "medium", "high"):
                request_params["reasoning"] = {"effort": effort}

        # Add verbosity controls
        text_config = payload.get("text", {})
        if text_config and "verbosity" in text_config:
            verbosity = text_config["verbosity"]
            if verbosity in ("low", "medium", "high"):
                request_params["text"] = {"verbosity": verbosity}

        # Add metadata
        if convo_id:
            request_params["metadata"] = {"conversation_id": convo_id}

        # Call Responses API
        log.info(f"Calling Responses API: model={model}, tools={len(tools) if tools else 0}")
        rsp = client.responses.create(**request_params)

        # Extract text from response
        answer = _extract_text_from_response(rsp)

        # Check response status
        status_info = _check_response_status(rsp)

        # Extract usage information
        usage_obj = getattr(rsp, "usage", None)
        usage = {}
        if usage_obj:
            usage = {
                "input_tokens": getattr(usage_obj, "input_tokens", 0),
                "output_tokens": getattr(usage_obj, "output_tokens", 0),
                "total_tokens": getattr(usage_obj, "total_tokens", 0),
            }

        # Build response
        result = {
            "conversation_id": convo_id or getattr(rsp, "id", None),
            "output": rsp.model_dump(mode="json"),
            "text": answer,
            "status": status_info["status"],
            "error_type": status_info["error_type"],
            "error_message": status_info["error_message"],
            "usage": usage,
        }

        # Log warnings for incomplete/error responses
        if status_info["status"] != "complete":
            log.warning(f"Response {status_info['status']}: {status_info['error_message']}")

        return result

    except Exception as e:
        log.error(f"Responses API call failed: {e}", exc_info=True)
        return {
            "conversation_id": payload.get("conversation_id"),
            "output": {},
            "text": "",
            "status": "error",
            "error_type": "api_error",
            "error_message": f"API call failed: {str(e)}",
            "usage": {},
        }


def create_responses_reply_streaming(
    payload: Dict[str, Any],
    app=None
) -> Generator[str, None, None]:
    """
    Create a streaming response using OpenAI Responses API.

    Yields text deltas as Server-Sent Events (SSE) or raw text chunks.

    Expected payload: Same as create_responses_reply().

    Yields:
    - Text deltas as they arrive
    - Error messages if streaming fails
    """
    try:
        client = get_client()

        # Extract parameters
        model = payload.get("model") or DEFAULT_MODEL
        system_prompt = payload.get("system_prompt") or None
        convo_id = payload.get("conversation_id")

        # Build tool configuration
        tool_cfg = ToolConfig(
            web_search=payload.get("tools", {}).get("web_search", False),
            file_search=payload.get("tools", {}).get("file_search", False),
            code_interpreter=payload.get("tools", {}).get("code_interpreter", False),
            google_connector=payload.get("tools", {}).get("google_connector", False),
        )
        tools = build_tools_list(tool_cfg)

        # Build input messages
        messages: List[Dict[str, str]] = payload.get("messages", [])
        if system_prompt:
            messages = [{"role": "system", "content": system_prompt}] + messages

        # Build API request parameters
        request_params: Dict[str, Any] = {
            "model": model,
            "input": messages,
            "stream": True,  # Enable streaming
        }

        # Add tools if configured
        if tools:
            request_params["tools"] = tools

        # Add reasoning controls
        reasoning_config = payload.get("reasoning", {})
        if reasoning_config and "effort" in reasoning_config:
            effort = reasoning_config["effort"]
            if effort in ("none", "low", "medium", "high"):
                request_params["reasoning"] = {"effort": effort}

        # Add verbosity controls
        text_config = payload.get("text", {})
        if text_config and "verbosity" in text_config:
            verbosity = text_config["verbosity"]
            if verbosity in ("low", "medium", "high"):
                request_params["text"] = {"verbosity": verbosity}

        # Add metadata
        if convo_id:
            request_params["metadata"] = {"conversation_id": convo_id}

        # Call Responses API with streaming
        log.info(f"Starting streaming Responses API: model={model}")
        stream = client.responses.create(**request_params)

        # Process streaming events
        for event in stream:
            # Get event type from the event object
            event_type = getattr(event, "type", None)

            # Handle semantic streaming events
            if event_type == "response.output_text.delta":
                # Text delta event
                delta = getattr(event, "delta", "")
                if delta:
                    yield delta

            elif event_type == "response.output_text.done":
                # Text segment completed
                log.debug("Text segment completed")
                continue

            elif event_type == "response.done":
                # Full response completed
                log.info("Streaming response completed")
                break

            elif event_type == "response.failed":
                # Response failed
                error = getattr(event, "error", {})
                error_msg = "Streaming failed"
                if hasattr(error, "message"):
                    error_msg = error.message
                elif isinstance(error, dict):
                    error_msg = error.get("message", error_msg)

                log.error(f"Streaming response failed: {error_msg}")
                yield f"\n\n[Error: {error_msg}]"
                break

            elif event_type == "error":
                # Error event
                error = getattr(event, "error", {})
                error_msg = "Unknown error"
                if hasattr(error, "message"):
                    error_msg = error.message
                elif isinstance(error, dict):
                    error_msg = error.get("message", error_msg)

                log.error(f"Streaming error: {error_msg}")
                yield f"\n\n[Error: {error_msg}]"
                break

    except Exception as e:
        log.error(f"Streaming Responses API failed: {e}", exc_info=True)
        yield f"\n\n[Streaming error: {str(e)}]"


__all__ = [
    "get_client",
    "create_responses_reply",
    "create_responses_reply_streaming",
    "ReasoningEffort",
    "TextVerbosity",
]
