# app/api/v1/features/maestro/personas/hr-pro/bp.py
# -*- coding: utf-8 -*-
"""
HR Assistant Persona with RAG Integration

Provides job description generation powered by employment roles database.
Implements a RAG-first approach where database content is authoritative
when available, avoiding unnecessary questions and providing immediate value.

Features:
- Database-driven job descriptions
- YAML configuration for defaults
- Guardrails to prevent questionnaire responses
- Integration with existing OpenAI helper
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from logging import getLogger

log = getLogger(__name__)


def _find_app_root() -> Path:
    """
    Find application root directory robustly.

    Returns:
        Path to the app directory
    """
    current = Path(__file__).resolve()

    # Strategy 1: Look for known marker files
    for parent in [current] + list(current.parents):
        # Check for app/__init__.py
        if (parent / "app" / "__init__.py").exists():
            return parent / "app"

        # Check for requirements.txt (project root)
        if (parent / "requirements.txt").exists() and (parent / "app").exists():
            return parent / "app"

    # Strategy 2: Count up from known depth
    # Current file is at: app/api/v1/features/maestro/personas/hr_assistant.py
    # Need to go up 6 levels to reach app/
    return Path(__file__).resolve().parents[5]


APP_ROOT = _find_app_root()


def _load_yaml_from_frontmatter(file_path: Path) -> Optional[Dict[str, Any]]:
    """
    Extract YAML front matter from a markdown file.

    Front matter format:
        ---
        key: value
        list: [item1, item2]
        ---
        # Markdown content here

    Args:
        file_path: Path to markdown file

    Returns:
        Dictionary of YAML data, or None if not found/invalid
    """
    if not file_path.exists():
        return None

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Check for YAML front matter
        if not content.startswith("---\n") and not content.startswith("---\r\n"):
            return None

        # Find closing ---
        # Split on --- with newline, max 2 splits to get: ['', yaml_content, rest]
        parts = re.split(r'^---\s*$', content, maxsplit=2, flags=re.MULTILINE)

        if len(parts) < 3:
            return None

        yaml_str = parts[1].strip()

        if not yaml_str:
            return None

        # Parse YAML
        try:
            import yaml
            return yaml.safe_load(yaml_str)
        except Exception as yaml_err:
            log.error(f"Failed to parse YAML front matter in {file_path}: {yaml_err}")
            return None

    except Exception as e:
        log.error(f"Error reading file {file_path}: {e}")
        return None


def _load_hr_assistant_config() -> Dict[str, Any]:
    """
    Load HR Assistant configuration from persona file.

    Looks in multiple locations to support both 'references' and 'refrences' spellings.

    Returns:
        Configuration dictionary with defaults if file not found
    """
    # Try multiple paths
    candidate_paths = [
        APP_ROOT / "api" / "v1" / "chatbot" / "references" / "personas" / "hr-pro" / "hr-persona.md",
        APP_ROOT / "api" / "v1" / "chatbot" / "refrences" / "personas" / "hr-pro" / "hr-persona.md",
        APP_ROOT / "api" / "v1" / "chatbot" / "references" / "personas" / "hr_assistant.yml",
        APP_ROOT / "api" / "v1" / "chatbot" / "refrences" / "personas" / "hr_assistant.yml",
    ]

    for path in candidate_paths:
        config = _load_yaml_from_frontmatter(path)
        if config:
            log.debug(f"Loaded HR assistant config from {path}")
            return config

    # Return defaults if no config found
    log.warning("HR assistant config not found, using defaults")
    return {
        "defaults": {
            "schedule": "Full-time; evenings/weekends as needed",
            "compensation": "Competitive; commensurate with experience",
            "benefits": [
                "Health insurance",
                "PTO",
                "Staff meals",
                "Professional development"
            ],
            "equal_opportunity": "We are an equal opportunity employer."
        }
    }


def _compose_hr_prompt(
    user_text: str,
    role_context: str,
    defaults: Dict[str, Any]
) -> Dict[str, str]:
    """
    Compose the system and user prompts for HR job description generation.

    Args:
        user_text: User's request or notes
        role_context: Formatted database results (if any)
        defaults: Default values from configuration

    Returns:
        Dictionary with 'system' and 'user' keys containing composed prompts
    """
    system_prompt = (
        "You are an HR Assistant specializing in hospitality roles. "
        "\n\n"
        "CRITICAL RULES:\n"
        "1. If EMPLOYMENT ROLE DATABASE RESULTS are present below, they are AUTHORITATIVE. "
        "Use the exact responsibilities and qualifications from the database.\n"
        "2. DO NOT ask clarifying questions when database results are present. "
        "Deliver a complete job description immediately.\n"
        "3. DO NOT invent or add responsibilities/qualifications beyond what's in the database "
        "unless the user explicitly requests additions.\n"
        "4. Your response must be a COMPLETE JOB DESCRIPTION in markdown format, "
        "NOT a questionnaire.\n"
        "5. After delivering the complete JD, you may optionally suggest 3-5 refinements "
        "the user could request.\n"
        "\n"
        "OUTPUT FORMAT:\n"
        "Structure your job description with these sections:\n"
        "1. Role Summary\n"
        "2. Key Responsibilities (from database; keep substance, may refine wording)\n"
        "3. Required Qualifications (from database)\n"
        "4. Preferred Qualifications (only if in database or requested)\n"
        "5. Schedule & Work Conditions\n"
        "6. Compensation & Benefits\n"
        "7. About the Employer\n"
        "8. Equal Opportunity Statement\n"
    )

    # Build defaults block
    defaults_block = (
        f"DEFAULT VALUES TO USE (unless database or user specifies otherwise):\n"
        f"- Schedule: {defaults.get('schedule', 'Full-time')}\n"
        f"- Compensation: {defaults.get('compensation', 'Competitive')}\n"
        f"- Benefits: {', '.join(defaults.get('benefits', ['Health insurance', 'PTO']))}\n"
        f"- Equal Opportunity: {defaults.get('equal_opportunity', 'We are an equal opportunity employer.')}\n"
    )

    user_prompt_parts = [
        defaults_block,
        "\n" + "="*80 + "\n",
    ]

    if role_context and role_context.strip():
        user_prompt_parts.extend([
            "DATABASE RESULTS (AUTHORITATIVE - Use these!):",
            role_context.strip(),
            "\n" + "="*80 + "\n",
        ])
    else:
        user_prompt_parts.extend([
            "No matching roles found in database.",
            "Create a reasonable job description based on industry standards.",
            "\n" + "="*80 + "\n",
        ])

    user_prompt_parts.append(
        f"USER REQUEST: {user_text or 'Create a comprehensive job description.'}"
    )

    return {
        "system": system_prompt,
        "user": "\n".join(user_prompt_parts)
    }


def generate_hr_jd(role_hint: str = "", user_notes: str = "") -> Dict[str, Any]:
    """
    Generate an HR job description using RAG integration.

    This is the main entry point for job description generation. It:
    1. Loads configuration defaults
    2. Searches the employment roles database
    3. Composes a prompt with database context
    4. Generates the JD using OpenAI
    5. Validates the output

    Args:
        role_hint: Role identifier or search term (e.g., "Senior Sous Chef" or "BOH-FD-SRM-201")
        user_notes: Additional user requirements or notes

    Returns:
        Dictionary with keys:
        - text: Generated job description (markdown)
        - usage: Token usage information
        - error: Error message if generation failed (optional)
        - validation_passed: Boolean indicating if guardrails passed
        - validation_errors: List of validation errors if any

    Example:
        >>> result = generate_hr_jd(
        ...     role_hint="Senior Sous Chef",
        ...     user_notes="Emphasize fine dining experience"
        ... )
        >>> logger.info(result["text"])
    """
    try:
        # Load configuration
        config = _load_hr_assistant_config()
        defaults = config.get("defaults", {})

        # Search employment roles database
        role_context = ""
        try:
            from app.api.v1.chatbot.services.employment_role_search import (
                search_employment_roles_for_context
            )

            search_query = role_hint or user_notes
            if search_query:
                role_context = search_employment_roles_for_context(
                    search_query,
                    max_results=3
                )
                log.info(f"Found database context for query: {search_query[:50]}")
            else:
                log.warning("No search query provided for role search")

        except ImportError as e:
            log.error(f"Could not import employment role search: {e}")
        except Exception as e:
            log.warning(f"Role search failed: {e}")

        # Compose prompt
        prompt = _compose_hr_prompt(user_notes, role_context, defaults)

        # Generate using OpenAI
        try:
            from app.utils.chatbot.maestro.openai_wrapper import complete_chat

            completion = complete_chat(prompt)

            if completion.get("error"):
                return {
                    "text": f"Error: {completion['error']}",
                    "usage": {},
                    "error": completion["error"]
                }

            generated_text = completion.get("text", "")

            # Validate with guardrails
            validation_passed = True
            validation_errors = []

            try:
                from app.utils.chatbot.maestro.guardrails import validate_jd_structure

                validation_passed, validation_errors = validate_jd_structure(
                    generated_text,
                    strict=False
                )

                if not validation_passed:
                    log.warning(f"JD validation failed: {validation_errors}")

            except ImportError:
                log.warning("Guardrails module not available, skipping validation")
            except Exception as e:
                log.error(f"Validation error: {e}")

            return {
                "text": generated_text,
                "usage": completion.get("usage", {}),
                "validation_passed": validation_passed,
                "validation_errors": validation_errors
            }

        except ImportError as e:
            log.error(f"Could not import OpenAI wrapper: {e}")
            return {
                "text": "Error: OpenAI integration not available",
                "usage": {},
                "error": str(e)
            }

    except Exception as e:
        log.exception("HR JD generation failed")
        return {
            "text": "System error occurred during generation",
            "usage": {},
            "error": str(e)
        }


__all__ = [
    "generate_hr_jd",
]
