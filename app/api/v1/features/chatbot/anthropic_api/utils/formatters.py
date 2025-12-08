"""Response Formatting Utilities"""
from typing import List, Dict


def format_conversation_history(messages: List[Dict], max_messages: int = 10) -> str:
    """
    Format messages for LLM prompt context.

    Args:
        messages: List of message dicts with 'role' and 'content'
        max_messages: Maximum number of recent messages to include

    Returns:
        Formatted conversation history string
    """
    if not messages:
        return ""

    # Take last N messages
    recent_messages = messages[-max_messages:] if len(messages) > max_messages else messages

    formatted_lines = []
    for msg in recent_messages:
        role = msg.get('role', 'unknown').capitalize()
        content = msg.get('content', '')
        formatted_lines.append(f"{role}: {content}")

    return "\n\n".join(formatted_lines)


def format_persona_response(persona_data: Dict) -> Dict:
    """
    Format persona data for API response.

    Args:
        persona_data: Raw persona dict from PersonaService

    Returns:
        Formatted persona dict for API
    """
    return {
        'id': persona_data.get('id'),
        'name': persona_data.get('name'),
        'description': persona_data.get('description'),
        'scope': persona_data.get('scope', []),
        'tone': persona_data.get('tone', 'professional'),
    }


def format_rag_context(context_chunks: List[Dict]) -> str:
    """
    Format RAG context chunks for LLM prompt injection.

    Args:
        context_chunks: List of dicts with 'text' and 'source'

    Returns:
        Formatted context string
    """
    if not context_chunks:
        return ""

    formatted_chunks = []
    for i, chunk in enumerate(context_chunks, 1):
        text = chunk.get('text', '')
        source = chunk.get('source', 'Unknown')
        formatted_chunks.append(f"[Context {i} from {source}]\n{text}")

    return "\n\n".join(formatted_chunks)
