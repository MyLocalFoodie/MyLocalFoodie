"""Input Validation Utilities"""
import re
from typing import Tuple


def validate_message_content(content: str, max_length: int = 4000) -> Tuple[bool, str]:
    """
    Validate user message content.

    Args:
        content: User message text
        max_length: Maximum allowed length (default 4000)

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not content or not isinstance(content, str):
        return False, "Message content is required and must be a string"

    # Strip whitespace
    content = content.strip()

    if len(content) == 0:
        return False, "Message content cannot be empty"

    if len(content) > max_length:
        return False, f"Message content exceeds maximum length of {max_length} characters"

    return True, ""


def validate_persona_id(persona_id: str) -> Tuple[bool, str]:
    """
    Validate persona identifier.

    Args:
        persona_id: Persona ID to validate

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not persona_id or not isinstance(persona_id, str):
        return False, "Persona ID is required and must be a string"

    # Persona IDs should be alphanumeric with hyphens (e.g., 'hr-pro', 'cuisine-pro')
    if not re.match(r'^[a-z0-9\-]+$', persona_id):
        return False, "Persona ID must contain only lowercase letters, numbers, and hyphens"

    if len(persona_id) > 100:
        return False, "Persona ID exceeds maximum length of 100 characters"

    return True, ""


def sanitize_input(text: str) -> str:
    """
    Sanitize user input to prevent XSS and injection attacks.

    Args:
        text: User input text

    Returns:
        Sanitized text
    """
    if not text:
        return ""

    # Remove potential HTML/script tags
    text = re.sub(r'<[^>]+>', '', text)

    # Remove null bytes
    text = text.replace('\x00', '')

    return text.strip()
