# -*- coding: utf-8 -*-
# ============================================================================
#              app/utils/validation/mongodb_sanitization.py
#       MongoDB Input Sanitization Decorator for NoSQL Injection Prevention
# ============================================================================
"""
Flask decorator for automatic MongoDB query sanitization.

CRITICAL SECURITY: Prevents NoSQL injection attacks by validating user input
before it reaches MongoDB queries.

Usage Examples:
    from app.utils.validation.mongodb_sanitization import sanitize_request_args

    @bp.route('/search')
    @sanitize_request_args(['query', 'username', 'email'])
    def search():
        # request.args is now sanitized
        query = request.args.get('query')  # safe to use
        ...

    @bp.route('/filter', methods=['POST'])
    @sanitize_request_json(['name', 'status'])
    def filter_data():
        # request.json is now sanitized
        data = request.json  # safe to use in queries
        ...

Security Notes:
    - All $ prefixes are removed from user input
    - MongoDB operators ($eq, $ne, etc.) are blocked in user data
    - Nested objects are recursively sanitized
    - Does NOT affect server-side query construction
"""
from __future__ import annotations

import logging
from functools import wraps
from typing import Any, Dict, List, Optional, Callable
from flask import request, jsonify
from werkzeug.exceptions import BadRequest as WerkzeugBadRequest

from app.utils.validation.input_validators import (
    validate_mongo_query,
    sanitize_mongo_string,
    ValidationError
)

logger = logging.getLogger(__name__)

# ============================================================================
# Helper Functions
# ============================================================================

def _sanitize_value(value: Any, depth: int = 0, max_depth: int = 5) -> Any:
    """
    Recursively sanitize a value for MongoDB queries.

    Args:
        value: Value to sanitize
        depth: Current recursion depth
        max_depth: Maximum recursion depth (prevents DoS)

    Returns:
        Sanitized value

    Raises:
        ValidationError: If max depth exceeded
    """
    # Prevent deep nesting attacks
    if depth > max_depth:
        raise ValidationError(f"Input nesting exceeds maximum depth ({max_depth})")

    # Sanitize strings (remove $ prefix)
    if isinstance(value, str):
        return sanitize_mongo_string(value)

    # Recursively sanitize dictionaries
    elif isinstance(value, dict):
        # Validate no MongoDB operators in user data
        validate_mongo_query(value, allow_operators=False, max_depth=max_depth - depth)
        return {
            sanitize_mongo_string(k) if isinstance(k, str) else k:
            _sanitize_value(v, depth + 1, max_depth)
            for k, v in value.items()
        }

    # Recursively sanitize lists
    elif isinstance(value, list):
        return [_sanitize_value(item, depth + 1, max_depth) for item in value]

    # Return other types unchanged (int, float, bool, None)
    else:
        return value


def _sanitize_dict(data: Dict[str, Any], fields: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Sanitize a dictionary, optionally limiting to specific fields.

    Args:
        data: Dictionary to sanitize
        fields: Optional list of field names to sanitize (None = all fields)

    Returns:
        Sanitized dictionary
    """
    if fields is None:
        # Sanitize all fields
        return {k: _sanitize_value(v) for k, v in data.items()}
    else:
        # Sanitize only specified fields
        sanitized = data.copy()
        for field in fields:
            if field in sanitized:
                sanitized[field] = _sanitize_value(sanitized[field])
        return sanitized


# ============================================================================
# Flask Decorators
# ============================================================================

def sanitize_request_args(fields: Optional[List[str]] = None):
    """
    Decorator to sanitize query string parameters (request.args).

    Args:
        fields: Optional list of field names to sanitize (None = all fields)

    Returns:
        Decorated function

    Example:
        @bp.route('/search')
        @sanitize_request_args(['query', 'username'])
        def search():
            query = request.args.get('query')  # sanitized
            ...

    Security:
        - Prevents NoSQL injection via URL parameters
        - Removes $ prefixes from user input
        - Blocks MongoDB operators
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Get mutable copy of request.args
                sanitized_args = request.args.to_dict(flat=False)

                # Flatten single-item lists
                sanitized_args = {
                    k: v[0] if len(v) == 1 else v
                    for k, v in sanitized_args.items()
                }

                # Sanitize specified fields or all fields
                sanitized_args = _sanitize_dict(sanitized_args, fields)

                # Replace request.args with properly constructed ImmutableMultiDict
                from werkzeug.datastructures import ImmutableMultiDict
                # Convert back to list of tuples for ImmutableMultiDict constructor
                args_items = []
                for key, value in sanitized_args.items():
                    if isinstance(value, list):
                        for v in value:
                            args_items.append((key, v))
                    else:
                        args_items.append((key, value))
                request.args = ImmutableMultiDict(args_items)

                logger.debug(f"Sanitized request.args for {f.__name__}: {list(sanitized_args.keys())}")

            except ValidationError as e:
                logger.warning(f"Validation error in {f.__name__}: {e.message}")
                return jsonify({
                    'success': False,
                    'error': 'Invalid input: ' + e.message
                }), 400
            except Exception as e:
                logger.error(f"Sanitization error in {f.__name__}: {e}", exc_info=True)
                return jsonify({
                    'success': False,
                    'error': 'Input validation failed'
                }), 500

            return f(*args, **kwargs)

        return decorated_function
    return decorator


def sanitize_request_json(fields: Optional[List[str]] = None, required: bool = False):
    """
    Decorator to sanitize JSON request body (request.json).

    Args:
        fields: Optional list of field names to sanitize (None = all fields)
        required: Whether JSON body is required (default: False)

    Returns:
        Decorated function

    Example:
        @bp.route('/create', methods=['POST'])
        @sanitize_request_json(['name', 'email'], required=True)
        def create_user():
            data = request.json  # sanitized
            ...

    Security:
        - Prevents NoSQL injection via POST/PUT request bodies
        - Removes $ prefixes from user input
        - Blocks MongoDB operators
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Check if JSON body is present
                if request.json is None:
                    if required:
                        return jsonify({
                            'success': False,
                            'error': 'JSON request body required'
                        }), 400
                    else:
                        # No JSON body, skip sanitization
                        return f(*args, **kwargs)

                # Validate JSON is a dictionary
                if not isinstance(request.json, dict):
                    return jsonify({
                        'success': False,
                        'error': 'JSON body must be an object'
                    }), 400

                # Sanitize JSON data
                sanitized_json = _sanitize_dict(request.json, fields)

                # Replace request.json with sanitized version
                request._cached_json = (sanitized_json, sanitized_json)

                logger.debug(f"Sanitized request.json for {f.__name__}: {list(sanitized_json.keys())}")

            except WerkzeugBadRequest:
                logger.warning(f"Invalid JSON in request body for {f.__name__}")
                return jsonify({
                    'ok': False,
                    'error': 'Invalid JSON in request body'
                }), 400
            except ValidationError as e:
                logger.warning(f"Validation error in {f.__name__}: {e.message}")
                return jsonify({
                    'success': False,
                    'error': 'Invalid input: ' + e.message
                }), 400
            except Exception as e:
                logger.error(f"Sanitization error in {f.__name__}: {e}", exc_info=True)
                return jsonify({
                    'success': False,
                    'error': 'Input validation failed'
                }), 500

            return f(*args, **kwargs)

        return decorated_function
    return decorator


def sanitize_form_data(fields: Optional[List[str]] = None):
    """
    Decorator to sanitize form data (request.form).

    Args:
        fields: Optional list of field names to sanitize (None = all fields)

    Returns:
        Decorated function

    Example:
        @bp.route('/submit', methods=['POST'])
        @sanitize_form_data(['username', 'comment'])
        def submit_form():
            username = request.form.get('username')  # sanitized
            ...

    Security:
        - Prevents NoSQL injection via form submissions
        - Removes $ prefixes from user input
        - Blocks MongoDB operators
    """
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Get mutable copy of request.form
                sanitized_form = request.form.to_dict(flat=False)

                # Flatten single-item lists
                sanitized_form = {
                    k: v[0] if len(v) == 1 else v
                    for k, v in sanitized_form.items()
                }

                # Sanitize specified fields or all fields
                sanitized_form = _sanitize_dict(sanitized_form, fields)

                # Replace request.form with properly constructed ImmutableMultiDict
                from werkzeug.datastructures import ImmutableMultiDict
                # Convert back to list of tuples for ImmutableMultiDict constructor
                form_items = []
                for key, value in sanitized_form.items():
                    if isinstance(value, list):
                        for v in value:
                            form_items.append((key, v))
                    else:
                        form_items.append((key, value))
                request.form = ImmutableMultiDict(form_items)

                logger.debug(f"Sanitized request.form for {f.__name__}: {list(sanitized_form.keys())}")

            except ValidationError as e:
                logger.warning(f"Validation error in {f.__name__}: {e.message}")
                return jsonify({
                    'success': False,
                    'error': 'Invalid input: ' + e.message
                }), 400
            except Exception as e:
                logger.error(f"Sanitization error in {f.__name__}: {e}", exc_info=True)
                return jsonify({
                    'success': False,
                    'error': 'Input validation failed'
                }), 500

            return f(*args, **kwargs)

        return decorated_function
    return decorator


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'sanitize_request_args',
    'sanitize_request_json',
    'sanitize_form_data',
]
