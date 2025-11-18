# app/api/v1/chatbot/services/maestro_agent/planning.py
# -*- coding: utf-8 -*-
"""
Planning + response generation for Maestro agentic RAG.

Public entrypoint:
    generate_maestro_response(session_id, user_input, persona_system_prompt=None)

Uses configuration and clients from:
    app.api.v1.chatbot.services.maestro_agent.config_from_registry
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .config_from_registry import (
    openai_client,
    RAG_LLM_MODEL,
    MAESTRO_MODEL,
)
from .tools import maestro_vector_search, maestro_calculator
from .memory import store_chat_message, retrieve_session_history


# ---------------------------------------------------------------------------
# Tool selector
# ---------------------------------------------------------------------------

def _tool_selector(
    user_input: str,
    session_history: List[Dict[str, str]] | None = None,
) -> Tuple[str, str]:
    """
    Decide which tool to use based on current question + conversation history.

    Returns (tool_name, tool_input).

    tool_name in {"vector_search", "calculator", "none"}.
    """
    messages: List[Dict[str, str]] = [
        {
            "role": "system",
            "content": (
                "You are a tool selector for Maestro.\n"
                "Choose ONE of the following tools based on the user's request:\n"
                "- vector_search: when the question requires knowledge from Maestro's RAG knowledge base.\n"
                "- calculator: when the user explicitly asks for a numeric calculation.\n"
                "- none: when neither tool would help.\n\n"
                "Return ONLY a JSON object of the form:\n"
                '{"tool": "vector_search|calculator|none", "input": "query for the tool or original question"}'
            ),
        }
    ]

    if session_history:
        messages.extend(session_history)

    messages.append({"role": "user", "content": user_input})

    completion = openai_client.chat.completions.create(
        model=RAG_LLM_MODEL or MAESTRO_MODEL,
        messages=messages,
        temperature=0.0,
    )

    raw = completion.choices[0].message.content or ""
    # Very small parser: assume the model obeys and returns a JSON-like literal.
    try:
        tool_call = eval(raw, {"__builtins__": {}}, {})
        tool_name = str(tool_call.get("tool", "none"))
        tool_input = str(tool_call.get("input", user_input))
    except Exception:
        tool_name = "none"
        tool_input = user_input

    if tool_name not in {"vector_search", "calculator", "none"}:
        tool_name = "none"

    return tool_name, tool_input


# ---------------------------------------------------------------------------
# LLM helper
# ---------------------------------------------------------------------------

def _llm_chat(
    messages: List[Dict[str, str]],
    system_message_content: str,
) -> str:
    """
    Call the LLM with a system message + prior messages.
    """
    system_message = {"role": "system", "content": system_message_content}

    if any(m.get("role") == "system" for m in messages):
        messages.append(system_message)
    else:
        messages = [system_message] + messages

    completion = openai_client.chat.completions.create(
        model=RAG_LLM_MODEL or MAESTRO_MODEL,
        messages=messages,
        temperature=0.1,
    )
    return completion.choices[0].message.content or ""


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------

def generate_maestro_response(
    session_id: str,
    user_input: str,
    persona_system_prompt: str | None = None,
) -> str:
    """
    Main entrypoint for Maestro agentic RAG.

    - Persists user message to memory.
    - Retrieves full session history.
    - Chooses appropriate tool.
    - Runs tool (if any).
    - Uses LLM to generate final response.
    - Persists assistant reply to memory.
    """
    user_input = (user_input or "").strip()
    if not user_input:
        return "Please provide a question or message."

    # 1) Store user message
    store_chat_message(session_id, "user", user_input)

    # 2) Build LLM conversation input from history
    session_history = retrieve_session_history(session_id)
    llm_messages: List[Dict[str, str]] = list(session_history)
    llm_messages.append({"role": "user", "content": user_input})

    # 3) Decide which tool to use
    tool_name, tool_input = _tool_selector(user_input, session_history=session_history)

    # 4) Execute tool & build system instructions
    if tool_name == "vector_search":
        context_docs = maestro_vector_search(tool_input)
        context_texts = [doc.get("text", "") for doc in context_docs if doc.get("text")]
        context_blob = "\n\n---\n\n".join(context_texts)

        base_system = (
            "You are Maestro, an AI assistant using Retrieval-Augmented Generation.\n"
            "Answer the user's question using ONLY the factual context below and "
            "the conversation history. If you cannot find the answer, reply with "
            "'I DON'T KNOW' instead of inventing details.\n\n"
            f"Context:\n{context_blob}\n\n"
            "When answering:\n"
            "- Be concise and precise.\n"
            "- Cite relevant details from the context in plain language.\n"
        )

        if persona_system_prompt:
            system_prompt = persona_system_prompt + "\n\n" + base_system
        else:
            system_prompt = base_system

        assistant_reply = _llm_chat(llm_messages, system_prompt)

    elif tool_name == "calculator":
        calc_result = maestro_calculator(tool_input)

        system_prompt = (
            "You are Maestro, a precise assistant.\n"
            "The calculator tool has already evaluated the user's expression.\n"
            "Explain the result briefly in words if helpful."
        )

        llm_messages.append(
            {
                "role": "system",
                "content": f"Calculator result: {calc_result}",
            }
        )
        assistant_reply = _llm_chat(llm_messages, system_prompt)

    else:
        # No tool; straight LLM conversational answer (still persona-aware)
        system_prompt = persona_system_prompt or (
            "You are Maestro, a helpful AI assistant. Answer clearly and accurately."
        )
        assistant_reply = _llm_chat(llm_messages, system_prompt)

    # 5) Store assistant reply
    store_chat_message(session_id, "assistant", assistant_reply)

    return assistant_reply
