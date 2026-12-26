# -*- coding: utf-8 -*-
# ============================================================================
#                    tests/chatkit/conftest.py
#           PyTest Fixtures and Configuration for ChatKit Tests
# ============================================================================
"""
Pytest fixtures and mocks for ChatKit integration testing.

Provides:
- Flask test client and app context
- Mock OpenAI and httpx clients
- User context fixtures
- Environment variable mocking
- Mock API responses

Usage:
    # In test files, use fixtures by declaring them as parameters:
    def test_something(client, mock_openai_client, authenticated_user):
        response = client.post('/api/v1/chatbot/chatkit/create-session', json={...})
"""

from __future__ import annotations

import pytest
import os
import json
from unittest.mock import Mock, MagicMock, patch, ANY
from typing import Dict, Any, Optional

# Flask and testing utilities
from flask import Flask, g


# ============================================================================
# Flask App Fixture
# ============================================================================

@pytest.fixture(scope="function")
def app():
    """
    Create Flask test application.

    Sets up a minimal Flask app with ChatKit blueprint for testing.
    Uses testing configuration and memory-based storage.

    Yields:
        Flask app instance configured for testing
    """
    # Import create_app from the project
    from app import create_app

    # Create app with testing config
    app = create_app('testing')

    # Ensure testing mode
    app.config['TESTING'] = True
    app.config['JSON_SORT_KEYS'] = False

    # Enable error propagation in test client
    app.config['PROPAGATE_EXCEPTIONS'] = True

    return app


@pytest.fixture(scope="function")
def client(app):
    """
    Create Flask test client.

    Provides a test client to make requests to the application
    without running a live server.

    Args:
        app: Flask application fixture

    Yields:
        Flask test client
    """
    return app.test_client()


@pytest.fixture(scope="function")
def app_context(app):
    """
    Create Flask application context.

    Useful for tests that need direct access to g object or
    require app context to be active.

    Args:
        app: Flask application fixture

    Yields:
        Flask application context
    """
    with app.app_context():
        yield app


# ============================================================================
# User Context Fixtures
# ============================================================================

@pytest.fixture
def authenticated_user():
    """
    Create an authenticated user context.

    Represents a typical authenticated user from the system.

    Returns:
        Dict with user information
    """
    return {
        'payroll_id': 'EMP-001',
        'id': 'usr_001',
        'user_id': 'usr_001',
        'linking_id': 'LINK-001',
        'company_id': 'COMP-001',
        'company_name': 'Test Company',
        'venue_id': 'VEN-001',
        'venue_name': 'Test Venue',
        'work_area_id': 'WORK-001',
        'work_area_name': 'Test Area',
        'role_id': 'ADM-EXE-001',
        'role_name': 'Admin Executive',
        'first_name': 'Test',
        'last_name': 'User',
    }


@pytest.fixture
def admin_user():
    """
    Create an authenticated admin user.

    Returns:
        Dict with admin user information
    """
    return {
        'payroll_id': 'EMP-ADMIN-001',
        'id': 'usr_admin_001',
        'user_id': 'usr_admin_001',
        'linking_id': 'LINK-ADMIN-001',
        'company_id': 'COMP-001',
        'company_name': 'Test Company',
        'venue_id': 'VEN-001',
        'venue_name': 'Test Venue',
        'work_area_id': 'WORK-001',
        'work_area_name': 'Test Area',
        'role_id': 'ADM-EXE-SUPER',
        'role_name': 'Super Admin',
        'first_name': 'Admin',
        'last_name': 'User',
    }


# ============================================================================
# Environment Variable Mocking
# ============================================================================

@pytest.fixture
def mock_env():
    """
    Mock environment variables for testing.

    Provides a clean environment with necessary ChatKit variables.

    Returns:
        Dict with mocked environment variables
    """
    return {
        'OPENAI_API_KEY': 'sk_test_123456789',
        'CHATKIT_API_BASE': 'https://api.openai.com',
        'CHATKIT_DEFAULT_WORKFLOW_ID': 'workflow_default_001',
        'CHATKIT_HR_PRO_WORKFLOW_ID': 'workflow_hr_pro_001',
        'CHATKIT_HR_MANAGER_WORKFLOW_ID': 'workflow_hr_manager_001',
        'CHATKIT_MAESTRO_WORKFLOW_ID': 'workflow_maestro_001',
        'CHATKIT_CHEF_WORKFLOW_ID': 'workflow_chef_001',
        'CHATKIT_NUTRITIONIST_WORKFLOW_ID': 'workflow_nutritionist_001',
    }


@pytest.fixture
def mock_env_patch(mock_env):
    """
    Patch environment variables for entire test.

    Also reloads the PERSONA_WORKFLOW_MAP on the blueprint module so that
    the map reflects the mocked environment variables (since the map is
    initialized at import time with os.getenv).

    Args:
        mock_env: Dict with environment variables

    Yields:
        Context with patched environment
    """
    import sys
    with patch.dict(os.environ, mock_env):
        # Reload PERSONA_WORKFLOW_MAP from the patched environment
        bp_mod = sys.modules.get('app.api.v1.chatbot.chatkit.bp')
        if bp_mod:
            bp_mod.PERSONA_WORKFLOW_MAP = {
                "default": os.environ.get("CHATKIT_DEFAULT_WORKFLOW_ID", ""),
                "hr-pro": os.environ.get("CHATKIT_HR_PRO_WORKFLOW_ID", ""),
                "hr-manager": os.environ.get("CHATKIT_HR_MANAGER_WORKFLOW_ID", ""),
                "maestro": os.environ.get("CHATKIT_MAESTRO_WORKFLOW_ID", ""),
                "chef": os.environ.get("CHATKIT_CHEF_WORKFLOW_ID", ""),
                "nutritionist": os.environ.get("CHATKIT_NUTRITIONIST_WORKFLOW_ID", ""),
            }
        yield mock_env


# ============================================================================
# Mock OpenAI Client
# ============================================================================

@pytest.fixture
def mock_openai_client():
    """
    Create a mock OpenAI client.

    Returns:
        Mock OpenAI client object
    """
    client = MagicMock()
    client.api_key = 'sk_test_123456789'
    return client


@pytest.fixture
def mock_openai():
    """
    Patch OpenAI client globally.

    Yields:
        Mock OpenAI class
    """
    with patch('app.api.v1.chatbot.chatkit.bp.OpenAI') as mock:
        yield mock


# ============================================================================
# Mock HTTP Client (httpx)
# ============================================================================

@pytest.fixture
def mock_httpx():
    """
    Patch httpx.Client for testing API calls.

    Yields:
        Mock httpx.Client context manager
    """
    with patch('app.api.v1.chatbot.chatkit.bp.httpx.Client') as mock:
        yield mock


@pytest.fixture
def mock_httpx_response_success():
    """
    Create a successful mock httpx response.

    Returns:
        Mock response object with 200 status
    """
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        'client_secret': 'cs_test_123456789',
        'expires_after': 3600,
        'user_id': 'usr_test_001',
        'session_id': 'session_test_001',
    }
    response.content = b'{"client_secret": "cs_test_123456789"}'
    response.text = '{"client_secret": "cs_test_123456789"}'
    return response


@pytest.fixture
def mock_httpx_response_auth_error():
    """
    Create a mock httpx response for authentication error.

    Returns:
        Mock response object with 401 status
    """
    response = MagicMock()
    response.status_code = 401
    response.json.return_value = {
        'error': {
            'message': 'Unauthorized: invalid API key'
        }
    }
    response.content = b'{"error": {"message": "Unauthorized"}}'
    response.text = '{"error": {"message": "Unauthorized"}}'
    return response


@pytest.fixture
def mock_httpx_response_validation_error():
    """
    Create a mock httpx response for validation error.

    Returns:
        Mock response object with 400 status
    """
    response = MagicMock()
    response.status_code = 400
    response.json.return_value = {
        'error': {
            'message': 'Invalid request: missing workflow ID'
        }
    }
    response.content = b'{"error": {"message": "Invalid request"}}'
    response.text = '{"error": {"message": "Invalid request"}}'
    return response


@pytest.fixture
def mock_httpx_response_server_error():
    """
    Create a mock httpx response for server error.

    Returns:
        Mock response object with 500 status
    """
    response = MagicMock()
    response.status_code = 500
    response.json.return_value = {
        'error': 'Internal server error'
    }
    response.content = b'{"error": "Internal server error"}'
    response.text = '{"error": "Internal server error"}'
    return response


# ============================================================================
# Request Data Fixtures
# ============================================================================

@pytest.fixture
def create_session_request_minimal():
    """
    Minimal create-session request payload.

    Returns:
        Dict with minimal request data
    """
    return {
        'persona': 'hr-pro',
    }


@pytest.fixture
def create_session_request_full():
    """
    Complete create-session request payload with all options.

    Returns:
        Dict with complete request data
    """
    return {
        'persona': 'hr-pro',
        'workflow_id': 'workflow_custom_001',
        'chatkit_configuration': {
            'file_upload': {
                'enabled': True
            }
        }
    }


@pytest.fixture
def create_session_request_no_persona():
    """
    Create-session request with explicit workflow_id (no persona).

    Returns:
        Dict with request data
    """
    return {
        'workflow_id': 'workflow_explicit_001',
    }


@pytest.fixture
def create_session_request_invalid():
    """
    Invalid create-session request (missing required data).

    Returns:
        Dict with invalid request data
    """
    return {
        'invalid_field': 'value',
    }


# ============================================================================
# Authentication Mocking Helpers
# ============================================================================

@pytest.fixture
def require_auth_bypass(app, authenticated_user):
    """
    Bypass @require_auth by patching the underlying auth checks.

    Since the decorator is applied at import time, patching the decorator
    reference has no effect. Instead, we patch AuthUtils.is_authenticated
    and AuthUtils.get_current_user to return a valid user.

    Args:
        app: Flask application fixture
        authenticated_user: User context fixture

    Yields:
        Patched auth context
    """
    with patch('app.utils.auth.decorators.AuthUtils') as mock_auth:
        mock_auth.is_authenticated.return_value = True
        mock_auth.get_current_user.return_value = authenticated_user
        yield mock_auth


@pytest.fixture
def require_auth_with_user(authenticated_user):
    """
    Patch @require_auth to inject test user.

    Patches the underlying AuthUtils so the already-applied decorator
    passes through and injects the test user.

    Args:
        authenticated_user: User context fixture

    Yields:
        Patched auth context
    """
    with patch('app.utils.auth.decorators.AuthUtils') as mock_auth:
        mock_auth.is_authenticated.return_value = True
        mock_auth.get_current_user.return_value = authenticated_user
        yield mock_auth


# ============================================================================
# Mock Sanitization Decorator
# ============================================================================

@pytest.fixture
def sanitize_bypass(app):
    """
    Patch @sanitize_request_json() to skip sanitization.

    This prevents NoSQL injection validation from interfering with tests.

    Args:
        app: Flask application fixture

    Yields:
        Patched decorator
    """
    def decorator(f=None):
        """Bypass decorator for sanitization."""
        def actual_decorator(func):
            return func
        if f is None:
            return actual_decorator
        return f

    with patch('app.api.v1.chatbot.chatkit.bp.sanitize_request_json', decorator):
        yield decorator


# ============================================================================
# Configuration Mocking
# ============================================================================

@pytest.fixture
def reload_config():
    """
    Reload ChatKit configuration after mocking.

    Useful when tests modify environment variables and need
    the configuration module to reload.

    Yields:
        reload_workflow_mappings function
    """
    # Import after patches are applied
    from app.api.v1.chatbot.chatkit.config import reload_workflow_mappings

    yield reload_workflow_mappings


# ============================================================================
# Response Validation Helpers
# ============================================================================

@pytest.fixture
def validate_success_response():
    """
    Validate a successful ChatKit response.

    Returns:
        Function to validate response structure
    """
    def validator(response_data: Dict[str, Any]) -> bool:
        """
        Validate response contains required success fields.

        Args:
            response_data: Response JSON data

        Returns:
            True if valid, raises AssertionError otherwise
        """
        assert response_data.get('ok') is True, "Response should have ok=true"
        assert 'client_secret' in response_data, "Response should have client_secret"
        assert 'expires_after' in response_data, "Response should have expires_after"
        assert 'workflow_id' in response_data, "Response should have workflow_id"
        assert 'user_id' in response_data, "Response should have user_id"
        return True

    return validator


@pytest.fixture
def validate_error_response():
    """
    Validate an error ChatKit response.

    Returns:
        Function to validate error response structure
    """
    def validator(response_data: Dict[str, Any]) -> bool:
        """
        Validate response contains error fields.

        Args:
            response_data: Response JSON data

        Returns:
            True if valid, raises AssertionError otherwise
        """
        assert response_data.get('ok') is False, "Response should have ok=false"
        assert 'error' in response_data, "Error response should have error field"
        return True

    return validator


# ============================================================================
# Cleanup and Teardown
# ============================================================================

@pytest.fixture(autouse=True)
def cleanup_g(app):
    """
    Auto-cleanup Flask g object after each test.

    Ensures test isolation by clearing g between tests.

    Args:
        app: Flask application fixture

    Yields:
        None
    """
    yield
    # Cleanup after test
    g.__dict__.clear()
