# -*- coding: utf-8 -*-
# ============================================================================
#                     app/utils/validation/__init__.py
#                   Validation Package Initialization
# ============================================================================
"""
Input validation utilities for secure data handling.

This package provides optional, non-breaking validation helpers that can be
used throughout the application to validate and sanitize user input.
"""

from .input_validators import (
    # Exceptions
    ValidationError,

    # String validation
    validate_string,
    sanitize_string,

    # Email validation
    validate_email,

    # Numeric validation
    validate_integer,
    validate_float,

    # MongoDB validation
    validate_mongo_query,
    sanitize_mongo_string,

    # Format validators
    validate_payroll_id,
    validate_url,
    validate_phone,

    # Collection validation
    validate_list,
    validate_dict,

    # Date validation
    validate_iso_date,
)

# MongoDB sanitization decorators (NoSQL injection prevention)
from .mongodb_sanitization import (
    sanitize_request_args,
    sanitize_request_json,
    sanitize_form_data,
)

__all__ = [
    # Exceptions
    'ValidationError',

    # Validators
    'validate_string',
    'sanitize_string',
    'validate_email',
    'validate_integer',
    'validate_float',
    'validate_mongo_query',
    'sanitize_mongo_string',
    'validate_payroll_id',
    'validate_url',
    'validate_phone',
    'validate_list',
    'validate_dict',
    'validate_iso_date',

    # Security Decorators (NoSQL injection prevention)
    'sanitize_request_args',
    'sanitize_request_json',
    'sanitize_form_data',
]
