# app/utils/chatbot/maestro/maestro_guardrails_utils.py
# -*- coding: utf-8 -*-
"""
Guardrails for HR Assistant / Maestro outputs.

Validates job description quality and structure to ensure the assistant
provides value-first responses rather than questionnaires.

This module is:
- Safe and side-effect free (pure functions only).
- Auto-discoverable by utils_registry (name ends with `_utils.py`).
- Registered under the namespace: "chatbot.maestro.guardrails".
"""

from __future__ import annotations

logger = logging.getLogger(__name__)

import logging

import re
from typing import List, Tuple
from logging import getLogger

log = getLogger(__name__)


class JobDescriptionValidationError(ValueError):
    """Raised when a job description fails validation."""
    pass


def validate_jd_structure(text: str, strict: bool = True) -> Tuple[bool, List[str]]:
    """
    Validate job description has required structure.

    Args:
        text: Job description markdown
        strict: If True, raise exception on failure; if False, return (False, errors)

    Returns:
        Tuple of (is_valid: bool, error_messages: List[str])

    Raises:
        JobDescriptionValidationError: If strict=True and validation fails

    Example:
        >>> is_valid, errors = validate_jd_structure(jd_text, strict=False)
        >>> if not is_valid:
        ...     logger.error("Validation errors:", errors)
    """
    errors: List[str] = []
    text_lower = text.lower()

    # Required sections (case-insensitive, flexible matching)
    required_sections = [
        (r"(?:key\s+)?responsibilities(?:\s+and\s+duties)?", "Key Responsibilities section"),
        (r"(?:required\s+)?qualifications(?:\s+and\s+skills)?", "Required Qualifications section"),
    ]

    for pattern, section_name in required_sections:
        if not re.search(pattern, text_lower):
            errors.append(f"Missing expected section: {section_name}")

    # Check for question format instead of declarative
    lines = text.split("\n")
    question_lines = [
        line
        for line in lines[:15]  # First 15 lines
        if "?" in line
        and not any(
            keyword in line.lower()
            for keyword in ["optional", "preferred", "bonus", "nice to have"]
        )
    ]

    if len(question_lines) >= 3:
        errors.append(
            "Job description appears to be in questionnaire format rather than "
            "declarative format. Expected a complete job description with actual "
            "responsibilities and qualifications, not questions."
        )

    # Check minimum length
    if len(text.strip()) < 200:
        errors.append("Job description is too short (minimum 200 characters)")

    # Check for excessive placeholders
    placeholder_pattern = r"\{\{[A-Z][a-zA-Z_]+\}\}"
    placeholders = re.findall(placeholder_pattern, text)
    if len(placeholders) > 10:
        errors.append(
            f"Too many unresolved placeholders ({len(placeholders)}). "
            "Please complete the template with actual values."
        )

    # Check for common problematic patterns
    problematic_patterns = [
        (r"what\s+(type|kind)\s+of", "Asks 'what type/kind of' instead of declaring"),
        (
            r"(?:can|could)\s+you\s+(?:please\s+)?(?:provide|tell|specify)",
            "Asks user to provide info instead of providing value",
        ),
        (
            r"(?:i\s+need|i\s+would\s+like)\s+(?:more|additional)\s+(?:information|details)",
            "Requests more information from user",
        ),
    ]

    for pattern, description in problematic_patterns:
        if re.search(pattern, text_lower):
            errors.append(f"Problematic pattern detected: {description}")

    is_valid = len(errors) == 0

    if strict and not is_valid:
        error_message = "Job description validation failed:\n" + "\n".join(
            f"  • {e}" for e in errors
        )
        raise JobDescriptionValidationError(error_message)

    return is_valid, errors


def assert_jd_has_sections(text: str) -> None:
    """
    Assert that JD has required sections (legacy interface).

    This is a simplified interface that maintains compatibility
    with the original proposed API.

    Args:
        text: Job description text to validate

    Raises:
        ValueError: If validation fails with details about what's missing

    Example:
        >>> try:
        ...     assert_jd_has_sections(job_description)
        ... except ValueError as e:
        ...     logger.error("Validation failed: %s", e)
    """
    try:
        validate_jd_structure(text, strict=True)
    except JobDescriptionValidationError as e:
        raise ValueError(str(e)) from e


def check_for_questionnaire_pattern(text: str) -> bool:
    """
    Quick check if text looks like a questionnaire rather than a JD.

    Args:
        text: Text to check

    Returns:
        True if text appears to be asking questions, False otherwise
    """
    lines = text.split("\n")[:20]  # Check first 20 lines
    question_count = sum(1 for line in lines if "?" in line)

    # If more than 30% of early lines have questions, it's likely a questionnaire
    if len(lines) > 0 and (question_count / len(lines)) > 0.3:
        return True

    # Check for common questionnaire phrases
    questionnaire_indicators = [
        r"could\s+you\s+(?:please\s+)?(?:provide|specify|clarify)",
        r"i\s+need\s+(?:more|additional)\s+(?:information|details)",
        r"what\s+(?:is|are)\s+the\s+(?:specific|exact)",
        r"can\s+you\s+tell\s+me\s+(?:more\s+)?about",
    ]

    text_lower = text.lower()
    matches = sum(1 for pattern in questionnaire_indicators if re.search(pattern, text_lower))

    return matches >= 2


__all__ = [
    "validate_jd_structure",
    "assert_jd_has_sections",
    "check_for_questionnaire_pattern",
    "JobDescriptionValidationError",
]


# ---------------------------------------------------------------------------
# Utils Registry integration
# ---------------------------------------------------------------------------

# Namespace for this module's exports when registered in utils_registry.
UTIL_NAMESPACE = "chatbot.maestro.guardrails"

# Explicit exports so utils_registry doesn't rely on `__all__` heuristics.
UTIL_EXPORTS = {
    "validate_jd_structure": validate_jd_structure,
    "assert_jd_has_sections": assert_jd_has_sections,
    "check_for_questionnaire_pattern": check_for_questionnaire_pattern,
    "JobDescriptionValidationError": JobDescriptionValidationError,
}


def init_utils(app, registry=None) -> None:
    """
    Optional utils auto-loader entrypoint (called by utils_registry).

    Currently no warm-up is required; this function exists to keep the
    interface symmetric with other Maestro utils and to allow future
    initialization if needed.
    """
    if registry is not None and hasattr(registry, "register_func"):
        try:
            # This is optional; UTIL_EXPORTS is enough, but this keeps it explicit
            registry.register_func(
                f"{UTIL_NAMESPACE}.validate_jd_structure", validate_jd_structure
            )
            registry.register_func(
                f"{UTIL_NAMESPACE}.assert_jd_has_sections", assert_jd_has_sections
            )
            registry.register_func(
                f"{UTIL_NAMESPACE}.check_for_questionnaire_pattern",
                check_for_questionnaire_pattern,
            )
        except Exception as e:
            app.logger.debug(
                "[maestro-guardrails-utils] utils registry registration skipped: %s",
                e,
            )
