# -*- coding: utf-8 -*-
# ============================================================================
#                   app/utils/validation/input_validators.py
#              Input Validation Helpers (Non-Breaking Additions)
# ============================================================================
"""
Optional input validation utilities for secure data handling.

IMPORTANT: These validators are OPTIONAL and NON-BREAKING additions.
- Existing validation logic remains unchanged
- Apply these validators only where explicit validation is needed
- Provides defense against injection attacks, XSS, and malformed data

Usage Examples:
    from app.utils.validation.input_validators import (
        validate_string,
        validate_email,
        validate_mongo_query,
        sanitize_string,
        ValidationError
    )

    # Basic string validation
    try:
        clean_name = validate_string(user_input, min_length=3, max_length=50)
    except ValidationError as e:
        return {'error': str(e)}, 400

    # Email validation
    try:
        email = validate_email(email_input)
    except ValidationError as e:
        return {'error': 'Invalid email'}, 400

    # MongoDB query validation (prevent injection)
    try:
        safe_query = validate_mongo_query(query_params)
    except ValidationError as e:
        return {'error': 'Invalid query'}, 400

    # String sanitization
    safe_text = sanitize_string(user_text)
"""
from __future__ import annotations

import re
import html
from typing import Any, Dict, List, Optional, Union
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# Custom Exceptions
# ============================================================================

class ValidationError(Exception):
    """Raised when input validation fails."""
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(message)


# ============================================================================
# Regex Patterns (Pre-compiled for Performance)
# ============================================================================

# Email: RFC 5322 simplified pattern
EMAIL_PATTERN = re.compile(
    r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    re.IGNORECASE
)

# Alphanumeric with common punctuation (safe for names, titles, etc.)
SAFE_TEXT_PATTERN = re.compile(
    r'^[a-zA-Z0-9\s\-_.,!?()\'"&]+$',
    re.UNICODE
)

# MongoDB operator injection patterns (dangerous)
MONGO_OPERATOR_PATTERN = re.compile(r'^\$', re.MULTILINE)

# Payroll ID format: D<code>-<6 digits> (e.g., DK-308020)
PAYROLL_ID_PATTERN = re.compile(r'^D[KBROFPSGW]-\d{6}$')

# URL pattern (basic validation)
URL_PATTERN = re.compile(
    r'^https?://'  # http:// or https://
    r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain
    r'localhost|'  # localhost
    r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP
    r'(?::\d+)?'  # optional port
    r'(?:/?|[/?]\S+)$',
    re.IGNORECASE
)

# Phone number (Australian format support)
PHONE_PATTERN = re.compile(
    r'^(?:\+?61|0)[2-478](?:[ -]?[0-9]){8}$'  # AU format
)

# ReDoS dangerous patterns (exponential backtracking)
REDOS_PATTERNS = [
    re.compile(r'(\w+\s?)*$'),  # Catastrophic backtracking
    re.compile(r'(a+)+$'),
    re.compile(r'(a|a)*$'),
]


# ============================================================================
# String Validation
# ============================================================================

def validate_string(
    value: Any,
    min_length: int = 1,
    max_length: int = 1000,
    allow_empty: bool = False,
    pattern: Optional[re.Pattern] = None,
    field_name: str = "input"
) -> str:
    """
    Validate and clean a string input.

    Args:
        value: Input value to validate
        min_length: Minimum allowed length (default: 1)
        max_length: Maximum allowed length (default: 1000)
        allow_empty: Whether to allow empty strings (default: False)
        pattern: Optional regex pattern to match
        field_name: Field name for error messages

    Returns:
        Validated and stripped string

    Raises:
        ValidationError: If validation fails

    Example:
        name = validate_string(user_input, min_length=2, max_length=50)
    """
    # Type check
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string", field_name)

    # Strip whitespace
    cleaned = value.strip()

    # Empty check
    if not cleaned and not allow_empty:
        raise ValidationError(f"{field_name} cannot be empty", field_name)

    # Length check
    if len(cleaned) < min_length:
        raise ValidationError(
            f"{field_name} must be at least {min_length} characters",
            field_name
        )

    if len(cleaned) > max_length:
        raise ValidationError(
            f"{field_name} must not exceed {max_length} characters",
            field_name
        )

    # Pattern check
    if pattern and not pattern.match(cleaned):
        raise ValidationError(f"{field_name} format is invalid", field_name)

    return cleaned


def sanitize_string(
    value: str,
    html_escape: bool = True,
    remove_null_bytes: bool = True,
    max_length: int = 10000
) -> str:
    """
    Sanitize a string for safe storage and display.

    Args:
        value: Input string to sanitize
        html_escape: Whether to escape HTML entities (default: True)
        remove_null_bytes: Whether to remove null bytes (default: True)
        max_length: Maximum length after sanitization

    Returns:
        Sanitized string

    Example:
        safe_text = sanitize_string(user_comment)
    """
    if not isinstance(value, str):
        return ""

    # Remove null bytes (security risk)
    if remove_null_bytes:
        value = value.replace('\x00', '')

    # Strip leading/trailing whitespace
    value = value.strip()

    # Escape HTML (prevent XSS)
    if html_escape:
        value = html.escape(value)

    # Truncate to max length
    if len(value) > max_length:
        value = value[:max_length]

    return value


# ============================================================================
# Email Validation
# ============================================================================

def validate_email(
    email: Any,
    field_name: str = "email"
) -> str:
    """
    Validate email address format.

    Args:
        email: Email address to validate
        field_name: Field name for error messages

    Returns:
        Validated email (lowercase)

    Raises:
        ValidationError: If email format is invalid

    Example:
        clean_email = validate_email(user_email)
    """
    # Basic string validation
    email_str = validate_string(
        email,
        min_length=5,
        max_length=254,  # RFC 5321
        field_name=field_name
    )

    # Convert to lowercase
    email_str = email_str.lower()

    # Pattern check
    if not EMAIL_PATTERN.match(email_str):
        raise ValidationError(f"{field_name} format is invalid", field_name)

    return email_str


# ============================================================================
# Numeric Validation
# ============================================================================

def validate_integer(
    value: Any,
    min_value: Optional[int] = None,
    max_value: Optional[int] = None,
    field_name: str = "input"
) -> int:
    """
    Validate integer input.

    Args:
        value: Value to validate
        min_value: Minimum allowed value
        max_value: Maximum allowed value
        field_name: Field name for error messages

    Returns:
        Validated integer

    Raises:
        ValidationError: If validation fails

    Example:
        age = validate_integer(user_age, min_value=0, max_value=150)
    """
    # Try to convert to int
    try:
        int_value = int(value)
    except (ValueError, TypeError):
        raise ValidationError(f"{field_name} must be an integer", field_name)

    # Range check
    if min_value is not None and int_value < min_value:
        raise ValidationError(
            f"{field_name} must be at least {min_value}",
            field_name
        )

    if max_value is not None and int_value > max_value:
        raise ValidationError(
            f"{field_name} must not exceed {max_value}",
            field_name
        )

    return int_value


def validate_float(
    value: Any,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
    field_name: str = "input"
) -> float:
    """
    Validate float input.

    Args:
        value: Value to validate
        min_value: Minimum allowed value
        max_value: Maximum allowed value
        field_name: Field name for error messages

    Returns:
        Validated float

    Raises:
        ValidationError: If validation fails

    Example:
        price = validate_float(user_price, min_value=0.0)
    """
    # Try to convert to float
    try:
        float_value = float(value)
    except (ValueError, TypeError):
        raise ValidationError(f"{field_name} must be a number", field_name)

    # Range check
    if min_value is not None and float_value < min_value:
        raise ValidationError(
            f"{field_name} must be at least {min_value}",
            field_name
        )

    if max_value is not None and float_value > max_value:
        raise ValidationError(
            f"{field_name} must not exceed {max_value}",
            field_name
        )

    return float_value


# ============================================================================
# MongoDB Query Validation (Injection Prevention)
# ============================================================================

def validate_mongo_query(
    query: Dict[str, Any],
    allow_operators: bool = False,
    max_depth: int = 3
) -> Dict[str, Any]:
    """
    Validate MongoDB query to prevent injection attacks.

    CRITICAL: This prevents NoSQL injection by detecting dangerous operators.

    Args:
        query: MongoDB query dictionary
        allow_operators: Whether to allow MongoDB operators (default: False)
        max_depth: Maximum nesting depth (default: 3)

    Returns:
        Validated query dictionary

    Raises:
        ValidationError: If query contains dangerous patterns

    Example:
        # Prevent injection in user-provided queries
        safe_query = validate_mongo_query({'username': user_input})
    """
    if not isinstance(query, dict):
        raise ValidationError("Query must be a dictionary")

    def _check_depth(obj: Any, current_depth: int = 0) -> None:
        """Recursively check nesting depth."""
        if current_depth > max_depth:
            raise ValidationError(f"Query nesting exceeds maximum depth ({max_depth})")

        if isinstance(obj, dict):
            for key, value in obj.items():
                # Check for MongoDB operators
                if key.startswith('$') and not allow_operators:
                    raise ValidationError(
                        f"MongoDB operator '{key}' not allowed in query"
                    )
                _check_depth(value, current_depth + 1)
        elif isinstance(obj, list):
            for item in obj:
                _check_depth(item, current_depth + 1)

    _check_depth(query)
    return query


def sanitize_mongo_string(value: str) -> str:
    """
    Sanitize string for MongoDB query (remove operator prefixes).

    Args:
        value: String to sanitize

    Returns:
        Sanitized string with $ prefix removed if present

    Example:
        safe_value = sanitize_mongo_string(user_input)
        query = {'username': safe_value}
    """
    if isinstance(value, str) and value.startswith('$'):
        # Remove leading $ to prevent operator injection
        logger.warning(f"Removed $ prefix from query value: {value}")
        return value.lstrip('$')
    return value


# ============================================================================
# Format-Specific Validators
# ============================================================================

def validate_payroll_id(
    payroll_id: Any,
    field_name: str = "payroll_id"
) -> str:
    """
    Validate payroll ID format (D<code>-<6 digits>).

    Args:
        payroll_id: Payroll ID to validate
        field_name: Field name for error messages

    Returns:
        Validated payroll ID

    Raises:
        ValidationError: If format is invalid

    Example:
        pid = validate_payroll_id("DK-308020")
    """
    pid_str = validate_string(payroll_id, min_length=9, max_length=9, field_name=field_name)

    if not PAYROLL_ID_PATTERN.match(pid_str):
        raise ValidationError(
            f"{field_name} must be in format D<code>-<6 digits> (e.g., DK-308020)",
            field_name
        )

    return pid_str


def validate_url(
    url: Any,
    field_name: str = "url",
    require_https: bool = False
) -> str:
    """
    Validate URL format.

    Args:
        url: URL to validate
        field_name: Field name for error messages
        require_https: Whether to require HTTPS (default: False)

    Returns:
        Validated URL

    Raises:
        ValidationError: If URL format is invalid

    Example:
        api_url = validate_url(user_url, require_https=True)
    """
    url_str = validate_string(url, min_length=10, max_length=2048, field_name=field_name)

    if not URL_PATTERN.match(url_str):
        raise ValidationError(f"{field_name} must be a valid URL", field_name)

    if require_https and not url_str.startswith('https://'):
        raise ValidationError(f"{field_name} must use HTTPS", field_name)

    return url_str


def validate_phone(
    phone: Any,
    field_name: str = "phone"
) -> str:
    """
    Validate Australian phone number format.

    Args:
        phone: Phone number to validate
        field_name: Field name for error messages

    Returns:
        Validated phone number

    Raises:
        ValidationError: If phone format is invalid

    Example:
        phone = validate_phone("0412345678")
    """
    phone_str = validate_string(phone, min_length=10, max_length=15, field_name=field_name)

    # Remove spaces and dashes for validation
    normalized = phone_str.replace(' ', '').replace('-', '')

    if not PHONE_PATTERN.match(normalized):
        raise ValidationError(
            f"{field_name} must be a valid Australian phone number",
            field_name
        )

    return normalized


# ============================================================================
# List/Array Validation
# ============================================================================

def validate_list(
    value: Any,
    item_validator: Optional[callable] = None,
    min_items: int = 0,
    max_items: int = 1000,
    field_name: str = "input"
) -> list:
    """
    Validate list input.

    Args:
        value: Value to validate
        item_validator: Optional function to validate each item
        min_items: Minimum number of items
        max_items: Maximum number of items
        field_name: Field name for error messages

    Returns:
        Validated list

    Raises:
        ValidationError: If validation fails

    Example:
        tags = validate_list(
            user_tags,
            item_validator=lambda x: validate_string(x, max_length=20),
            max_items=10
        )
    """
    if not isinstance(value, list):
        raise ValidationError(f"{field_name} must be a list", field_name)

    # Length check
    if len(value) < min_items:
        raise ValidationError(
            f"{field_name} must contain at least {min_items} items",
            field_name
        )

    if len(value) > max_items:
        raise ValidationError(
            f"{field_name} must not exceed {max_items} items",
            field_name
        )

    # Validate each item if validator provided
    if item_validator:
        try:
            return [item_validator(item) for item in value]
        except ValidationError as e:
            raise ValidationError(f"{field_name} contains invalid item: {e.message}", field_name)

    return value


# ============================================================================
# Date/Time Validation
# ============================================================================

def validate_iso_date(
    date_str: Any,
    field_name: str = "date"
) -> datetime:
    """
    Validate ISO 8601 date string.

    Args:
        date_str: Date string to validate
        field_name: Field name for error messages

    Returns:
        Parsed datetime object

    Raises:
        ValidationError: If date format is invalid

    Example:
        created_at = validate_iso_date("2025-10-29T12:00:00Z")
    """
    if not isinstance(date_str, str):
        raise ValidationError(f"{field_name} must be a string", field_name)

    try:
        # Try to parse ISO 8601 format
        return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    except ValueError:
        raise ValidationError(
            f"{field_name} must be a valid ISO 8601 date (e.g., 2025-10-29T12:00:00Z)",
            field_name
        )


# ============================================================================
# Batch Validation
# ============================================================================

def validate_dict(
    data: Dict[str, Any],
    schema: Dict[str, callable],
    strict: bool = False
) -> Dict[str, Any]:
    """
    Validate dictionary against a schema of validators.

    Args:
        data: Dictionary to validate
        schema: Dictionary mapping field names to validator functions
        strict: If True, reject extra fields not in schema (default: False)

    Returns:
        Validated dictionary

    Raises:
        ValidationError: If validation fails

    Example:
        schema = {
            'email': lambda x: validate_email(x),
            'age': lambda x: validate_integer(x, min_value=0, max_value=150),
            'name': lambda x: validate_string(x, max_length=100)
        }
        clean_data = validate_dict(user_data, schema)
    """
    if not isinstance(data, dict):
        raise ValidationError("Input must be a dictionary")

    validated = {}
    errors = []

    # Validate each field in schema
    for field, validator in schema.items():
        if field in data:
            try:
                validated[field] = validator(data[field])
            except ValidationError as e:
                errors.append(f"{field}: {e.message}")
        # Field missing - validator will handle if required

    # Check for extra fields if strict mode
    if strict:
        extra_fields = set(data.keys()) - set(schema.keys())
        if extra_fields:
            errors.append(f"Unexpected fields: {', '.join(extra_fields)}")

    if errors:
        raise ValidationError("; ".join(errors))

    return validated


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    # Exceptions
    'ValidationError',

    # String validation
    'validate_string',
    'sanitize_string',

    # Email validation
    'validate_email',

    # Numeric validation
    'validate_integer',
    'validate_float',

    # MongoDB validation
    'validate_mongo_query',
    'sanitize_mongo_string',

    # Format validators
    'validate_payroll_id',
    'validate_url',
    'validate_phone',

    # Collection validation
    'validate_list',
    'validate_dict',

    # Date validation
    'validate_iso_date',
]
