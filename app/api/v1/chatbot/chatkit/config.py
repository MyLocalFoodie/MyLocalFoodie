# -*- coding: utf-8 -*-
# ============================================================================
#              app/api/v1/chatbot/chatkit/config.py
#                  ChatKit Configuration Management
# ============================================================================
"""
ChatKit configuration management and workflow mapping utilities.

This module provides:
- Centralized persona-to-workflow mapping
- Workflow ID validation
- Configuration validation helpers
- Dynamic workflow registration

Usage:
    from app.api.v1.chatbot.chatkit.config import (
        get_workflow_for_persona,
        register_persona_workflow,
        list_configured_personas
    )

    # Get workflow ID for persona
    workflow_id = get_workflow_for_persona("hr-pro")

    # Register new persona mapping
    register_persona_workflow("new-persona", "workflow_xyz123")

    # List all configured personas
    personas = list_configured_personas()
"""

from __future__ import annotations

import logging
import os
from typing import Dict, Optional, List

logger = logging.getLogger(__name__)

# ============================================================================
# Configuration Constants
# ============================================================================

DEFAULT_CHATKIT_BASE = "https://api.openai.com"
SESSION_COOKIE_NAME = "chatkit_session_id"
SESSION_COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 days

# ============================================================================
# Workflow Mapping Registry
# ============================================================================

# This is the source of truth for persona-to-workflow mappings
# It's loaded from environment variables at module import time
_PERSONA_WORKFLOW_MAP: Dict[str, str] = {}


def _load_persona_workflow_map() -> Dict[str, str]:
    """
    Load persona-to-workflow mappings from environment variables.

    Environment variable format:
        CHATKIT_{PERSONA_NAME}_WORKFLOW_ID=workflow_id

    Example:
        CHATKIT_HR_PRO_WORKFLOW_ID=workflow_abc123

    Returns:
        Dictionary mapping persona names to workflow IDs
    """
    mapping = {
        "default": os.getenv("CHATKIT_DEFAULT_WORKFLOW_ID", ""),
        "hr-pro": os.getenv("CHATKIT_HR_PRO_WORKFLOW_ID", ""),
        "hr-manager": os.getenv("CHATKIT_HR_MANAGER_WORKFLOW_ID", ""),
        "maestro": os.getenv("CHATKIT_MAESTRO_WORKFLOW_ID", ""),
        "chef": os.getenv("CHATKIT_CHEF_WORKFLOW_ID", ""),
        "nutritionist": os.getenv("CHATKIT_NUTRITIONIST_WORKFLOW_ID", ""),
    }

    # Remove empty mappings
    mapping = {k: v for k, v in mapping.items() if v}

    logger.debug(f"Loaded {len(mapping)} persona workflow mappings")
    return mapping


# Initialize the mapping on module import
_PERSONA_WORKFLOW_MAP = _load_persona_workflow_map()


# ============================================================================
# Public API Functions
# ============================================================================

def get_workflow_for_persona(persona: str) -> Optional[str]:
    """
    Get the ChatKit workflow ID for a given persona.

    Args:
        persona: Persona name (case-insensitive)

    Returns:
        Workflow ID if found, None otherwise

    Example:
        >>> workflow_id = get_workflow_for_persona("hr-pro")
        >>> print(workflow_id)
        'workflow_abc123'
    """
    if not persona:
        return _PERSONA_WORKFLOW_MAP.get("default")

    normalized_persona = persona.strip().lower()
    workflow_id = _PERSONA_WORKFLOW_MAP.get(normalized_persona)

    if not workflow_id:
        logger.debug(f"No workflow found for persona '{persona}'")
        return _PERSONA_WORKFLOW_MAP.get("default")

    return workflow_id


def register_persona_workflow(persona: str, workflow_id: str) -> None:
    """
    Register a new persona-to-workflow mapping at runtime.

    This is useful for dynamic workflow registration without restarting
    the application.

    Args:
        persona: Persona name
        workflow_id: ChatKit workflow ID

    Example:
        >>> register_persona_workflow("custom-bot", "workflow_xyz789")
    """
    if not persona or not workflow_id:
        raise ValueError("Both persona and workflow_id are required")

    normalized_persona = persona.strip().lower()
    _PERSONA_WORKFLOW_MAP[normalized_persona] = workflow_id

    logger.info(f"Registered persona '{persona}' -> workflow '{workflow_id}'")


def unregister_persona_workflow(persona: str) -> bool:
    """
    Remove a persona-to-workflow mapping.

    Args:
        persona: Persona name to unregister

    Returns:
        True if persona was removed, False if it didn't exist

    Example:
        >>> success = unregister_persona_workflow("old-bot")
    """
    normalized_persona = persona.strip().lower() if persona else ""

    if normalized_persona in _PERSONA_WORKFLOW_MAP:
        del _PERSONA_WORKFLOW_MAP[normalized_persona]
        logger.info(f"Unregistered persona '{persona}'")
        return True

    return False


def list_configured_personas() -> List[str]:
    """
    Get a list of all configured persona names.

    Returns:
        List of persona names that have workflow mappings

    Example:
        >>> personas = list_configured_personas()
        >>> print(personas)
        ['default', 'hr-pro', 'chef', 'maestro']
    """
    return list(_PERSONA_WORKFLOW_MAP.keys())


def get_all_workflow_mappings() -> Dict[str, str]:
    """
    Get a copy of all persona-to-workflow mappings.

    Returns:
        Dictionary mapping persona names to workflow IDs

    Example:
        >>> mappings = get_all_workflow_mappings()
        >>> for persona, workflow in mappings.items():
        ...     print(f"{persona}: {workflow}")
    """
    return _PERSONA_WORKFLOW_MAP.copy()


def reload_workflow_mappings() -> int:
    """
    Reload workflow mappings from environment variables.

    This is useful after environment variables have been changed
    without restarting the application.

    Returns:
        Number of personas loaded

    Example:
        >>> count = reload_workflow_mappings()
        >>> print(f"Loaded {count} persona mappings")
    """
    global _PERSONA_WORKFLOW_MAP
    _PERSONA_WORKFLOW_MAP = _load_persona_workflow_map()
    logger.info(f"Reloaded {len(_PERSONA_WORKFLOW_MAP)} persona workflow mappings")
    return len(_PERSONA_WORKFLOW_MAP)


# ============================================================================
# Validation Functions
# ============================================================================

def validate_workflow_id(workflow_id: str) -> bool:
    """
    Validate that a workflow ID has the correct format.

    OpenAI workflow IDs typically start with 'workflow_' and contain
    alphanumeric characters and underscores.

    Args:
        workflow_id: Workflow ID to validate

    Returns:
        True if valid format, False otherwise

    Example:
        >>> validate_workflow_id("workflow_abc123")
        True
        >>> validate_workflow_id("invalid")
        False
    """
    if not workflow_id or not isinstance(workflow_id, str):
        return False

    # Basic format check
    if not workflow_id.startswith("workflow_"):
        logger.debug(f"Invalid workflow ID format: {workflow_id}")
        return False

    # Length check (reasonable bounds)
    if len(workflow_id) < 11 or len(workflow_id) > 100:
        logger.debug(f"Invalid workflow ID length: {len(workflow_id)}")
        return False

    return True


def is_persona_configured(persona: str) -> bool:
    """
    Check if a persona has a workflow mapping configured.

    Args:
        persona: Persona name to check

    Returns:
        True if persona is configured, False otherwise

    Example:
        >>> if is_persona_configured("hr-pro"):
        ...     print("HR Pro is configured")
    """
    if not persona:
        return False

    normalized_persona = persona.strip().lower()
    return normalized_persona in _PERSONA_WORKFLOW_MAP


def get_chatkit_config() -> Dict[str, any]:
    """
    Get all ChatKit configuration as a dictionary.

    Returns:
        Dictionary with all ChatKit configuration values

    Example:
        >>> config = get_chatkit_config()
        >>> print(config['api_base'])
        'https://api.openai.com'
    """
    return {
        "api_key_configured": bool(os.getenv("OPENAI_API_KEY")),
        "api_base": os.getenv("CHATKIT_API_BASE", DEFAULT_CHATKIT_BASE),
        "default_workflow": _PERSONA_WORKFLOW_MAP.get("default"),
        "persona_count": len(_PERSONA_WORKFLOW_MAP),
        "personas": list(_PERSONA_WORKFLOW_MAP.keys()),
        "cookie_name": SESSION_COOKIE_NAME,
        "cookie_max_age": SESSION_COOKIE_MAX_AGE,
    }


# ============================================================================
# Export Public API
# ============================================================================

__all__ = [
    # Main functions
    "get_workflow_for_persona",
    "register_persona_workflow",
    "unregister_persona_workflow",
    "list_configured_personas",
    "get_all_workflow_mappings",
    "reload_workflow_mappings",
    # Validation
    "validate_workflow_id",
    "is_persona_configured",
    "get_chatkit_config",
    # Constants
    "DEFAULT_CHATKIT_BASE",
    "SESSION_COOKIE_NAME",
    "SESSION_COOKIE_MAX_AGE",
]
