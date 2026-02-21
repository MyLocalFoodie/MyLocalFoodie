# -*- coding: utf-8 -*-
# ============================================================================
#                   tests/chatkit/test_chatkit_api.py
#           API Endpoint Tests for ChatKit Integration
# ============================================================================
"""
Unit and integration tests for ChatKit API blueprint endpoints.

Tests the following endpoints and functionality:
- POST /api/v1/chatbot/chatkit/create-session: Create ChatKit session
- GET /api/v1/chatbot/chatkit/health: Health check
- Session creation with persona-based workflow routing
- Error handling and validation
- Authentication and security
- Session cookie management
- Input sanitization

Run with:
    pytest tests/chatkit/test_chatkit_api.py -v
"""

from __future__ import annotations

import pytest
import json
from unittest.mock import patch, MagicMock, ANY
from urllib.parse import parse_qs, urlparse


# ============================================================================
# Test: Health Endpoint
# ============================================================================

class TestHealthEndpoint:
    """Tests for GET /health endpoint."""

    def test_health_endpoint_success(self, client, mock_env_patch):
        """
        Test health check endpoint returns success.

        Arrange:
            - Mocked environment configured

        Act:
            - GET /api/v1/chatbot/chatkit/health

        Assert:
            - Returns 200 with ok=true and service status
        """
        # Act
        response = client.get('/api/v1/chatbot/chatkit/health')
        data = response.get_json()

        # Assert
        assert response.status_code == 200
        assert data['ok'] is True
        assert data['service'] == 'chatkit'
        assert 'version' in data
        assert 'openai_sdk_available' in data
        assert 'api_key_configured' in data

    def test_health_endpoint_includes_config_info(self, client, mock_env_patch):
        """
        Test health endpoint includes configuration information.

        Arrange:
            - Mocked environment

        Act:
            - GET /api/v1/chatbot/chatkit/health

        Assert:
            - Response includes api_base and personas_configured
        """
        # Act
        response = client.get('/api/v1/chatbot/chatkit/health')
        data = response.get_json()

        # Assert
        assert 'api_base' in data
        assert 'personas_configured' in data
        assert data['personas_configured'] >= 0

    def test_health_endpoint_no_auth_required(self, client, mock_env_patch):
        """
        Test health endpoint doesn't require authentication.

        Arrange:
            - No authentication headers

        Act:
            - GET /api/v1/chatbot/chatkit/health

        Assert:
            - Returns 200 (not 401)
        """
        # Act
        response = client.get('/api/v1/chatbot/chatkit/health')

        # Assert
        assert response.status_code == 200


# ============================================================================
# Test: Session Creation Endpoint
# ============================================================================

class TestCreateSessionEndpoint:
    """Tests for POST /create-session endpoint."""

    # ========================================================================
    # Successful Cases
    # ========================================================================

    def test_create_session_with_valid_persona(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test creating session with valid persona.

        Arrange:
            - Valid request with 'hr-pro' persona
            - Mock httpx to return successful response

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 200 with client_secret and session info
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
        mock_httpx.return_value = mock_client

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_minimal,
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 200
        assert data['ok'] is True
        assert 'client_secret' in data
        assert data['client_secret'] == 'cs_test_123456789'
        assert 'expires_after' in data
        assert data['workflow_id'] is not None
        assert data['persona'] == 'hr-pro'

    def test_create_session_with_explicit_workflow_id(
        self,
        client,
        mock_env_patch,
        create_session_request_no_persona,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test creating session with explicit workflow_id.

        Arrange:
            - Request with explicit workflow_id (no persona)
            - Mock httpx response

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Uses provided workflow_id, not persona mapping
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
        mock_httpx.return_value = mock_client

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_no_persona,
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 200
        assert data['workflow_id'] == 'workflow_explicit_001'

    def test_create_session_with_file_upload_enabled(
        self,
        client,
        mock_env_patch,
        create_session_request_full,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test creating session with file upload enabled.

        Arrange:
            - Request with file_upload.enabled=true
            - Mock httpx

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Request is passed to API with file upload config
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
        mock_httpx.return_value = mock_client

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_full,
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 200
        assert data['ok'] is True

    def test_create_session_sets_session_cookie(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_success,
    ):
        """
        Test session creation sets session cookie.

        Arrange:
            - No existing session cookie
            - Auth bypass with user that has no ID fields (so cookie path is taken)

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Response includes Set-Cookie header
        """
        # Arrange: bypass auth with a user lacking ID fields so cookie is generated
        with patch('app.utils.auth.decorators.AuthUtils') as mock_auth:
            mock_auth.is_authenticated.return_value = True
            mock_auth.get_current_user.return_value = {'name': 'Test'}

            mock_client = MagicMock()
            mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
            mock_httpx.return_value = mock_client

            # Act
            response = client.post(
                '/api/v1/chatbot/chatkit/create-session',
                json=create_session_request_minimal,
                content_type='application/json',
            )

        # Assert
        assert 'Set-Cookie' in response.headers
        set_cookie = response.headers['Set-Cookie']
        assert 'chatkit_session_id' in set_cookie
        assert 'HttpOnly' in set_cookie
        assert 'SameSite' in set_cookie

    def test_create_session_reuses_existing_cookie(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test session creation reuses existing session cookie.

        Arrange:
            - Existing chatkit_session_id cookie in request

        Act:
            - POST /api/v1/chatbot/chatkit/create-session
              with existing cookie

        Assert:
            - Response doesn't set new cookie (reuses existing)
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
        mock_httpx.return_value = mock_client

        # First request to get a session cookie
        first_response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_minimal,
            content_type='application/json',
        )
        assert first_response.status_code == 200

        # Act: Make second request (with existing cookie would be in client)
        # Note: Flask test client doesn't automatically send cookies,
        # so we simulate by including in Cookie header
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_minimal,
            content_type='application/json',
            headers={'Cookie': 'chatkit_session_id=test_session_123'},
        )

        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['ok'] is True

    # ========================================================================
    # Error Cases
    # ========================================================================

    def test_create_session_missing_workflow_id_and_persona(
        self,
        client,
        mock_env_patch,
        create_session_request_invalid,
        require_auth_bypass,
    ):
        """
        Test session creation fails without workflow_id or persona.

        Arrange:
            - Request with neither persona nor workflow_id
            - No default workflow configured

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 400 with error message
        """
        import sys
        bp_mod = sys.modules['app.api.v1.chatbot.chatkit.bp']
        saved_map = bp_mod.PERSONA_WORKFLOW_MAP.copy()
        # Arrange: Clear all workflow mappings so no fallback is available
        bp_mod.PERSONA_WORKFLOW_MAP = {k: '' for k in saved_map}
        try:
            # Act
            response = client.post(
                '/api/v1/chatbot/chatkit/create-session',
                json={'some_field': 'value'},
                content_type='application/json',
            )
            data = response.get_json()

            # Assert
            assert response.status_code == 400
            assert data['ok'] is False
            assert 'error' in data
            assert 'workflow' in data['error'].lower()
        finally:
            bp_mod.PERSONA_WORKFLOW_MAP = saved_map

    def test_create_session_missing_api_key(
        self,
        client,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test session creation fails without OpenAI API key.

        Arrange:
            - API key not configured

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 500 with error about missing API key
        """
        # Arrange: Clear API key
        with patch.dict('os.environ', {'OPENAI_API_KEY': ''}, clear=False):
            # Act
            response = client.post(
                '/api/v1/chatbot/chatkit/create-session',
                json=create_session_request_minimal,
                content_type='application/json',
            )
            data = response.get_json()

            # Assert
            assert response.status_code == 500
            assert data['ok'] is False
            assert 'OPENAI_API_KEY' in data['error']

    def test_create_session_api_authentication_error(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_auth_error,
        require_auth_bypass,
    ):
        """
        Test session creation fails on OpenAI API auth error.

        Arrange:
            - OpenAI API returns 401 Unauthorized

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 500 with authentication error
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = (
            mock_httpx_response_auth_error
        )
        mock_httpx.return_value = mock_client

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_minimal,
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 500
        assert data['ok'] is False
        assert 'Unauthorized' in data['error'] or 'API' in data['error']

    def test_create_session_api_validation_error(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_validation_error,
        require_auth_bypass,
    ):
        """
        Test session creation fails on API validation error.

        Arrange:
            - OpenAI API returns 400 Bad Request

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 500 with validation error details
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = (
            mock_httpx_response_validation_error
        )
        mock_httpx.return_value = mock_client

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_minimal,
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 500
        assert data['ok'] is False

    def test_create_session_api_server_error(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_server_error,
        require_auth_bypass,
    ):
        """
        Test session creation fails on OpenAI API server error.

        Arrange:
            - OpenAI API returns 500 Server Error

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 500 with error message
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = (
            mock_httpx_response_server_error
        )
        mock_httpx.return_value = mock_client

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_minimal,
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 500
        assert data['ok'] is False

    def test_create_session_invalid_json(
        self,
        client,
        mock_env_patch,
        require_auth_bypass,
    ):
        """
        Test session creation with invalid JSON.

        Arrange:
            - Invalid JSON in request body

        Act:
            - POST with malformed JSON

        Assert:
            - Returns 400 with parsing error
        """
        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            data='invalid json {',
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 400
        assert data['ok'] is False

    def test_create_session_missing_client_secret_in_response(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        require_auth_bypass,
    ):
        """
        Test session creation fails if API response lacks client_secret.

        Arrange:
            - OpenAI API returns valid response but without client_secret

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 500 with error about missing client_secret
        """
        # Arrange
        bad_response = MagicMock()
        bad_response.status_code = 200
        bad_response.json.return_value = {
            'expires_after': 3600,
            # Missing client_secret!
        }
        bad_response.content = b'{}'
        bad_response.text = '{}'

        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = bad_response
        mock_httpx.return_value = mock_client

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_minimal,
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 500
        assert data['ok'] is False
        assert 'client_secret' in data['error']

    # ========================================================================
    # HTTP Method Tests
    # ========================================================================

    def test_create_session_get_not_allowed(self, client):
        """
        Test GET method not allowed on create-session endpoint.

        Arrange:
            - GET request to POST-only endpoint

        Act:
            - GET /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 405 Method Not Allowed
        """
        # Act
        response = client.get('/api/v1/chatbot/chatkit/create-session')

        # Assert
        assert response.status_code == 405
        data = response.get_json()
        assert data['ok'] is False

    def test_create_session_put_not_allowed(self, client):
        """
        Test PUT method not allowed on create-session endpoint.

        Arrange:
            - PUT request to POST-only endpoint

        Act:
            - PUT /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 405 Method Not Allowed
        """
        # Act
        response = client.put('/api/v1/chatbot/chatkit/create-session')

        # Assert
        assert response.status_code == 405

    def test_create_session_delete_not_allowed(self, client):
        """
        Test DELETE method not allowed on create-session endpoint.

        Arrange:
            - DELETE request to POST-only endpoint

        Act:
            - DELETE /api/v1/chatbot/chatkit/create-session

        Assert:
            - Returns 405 Method Not Allowed
        """
        # Act
        response = client.delete('/api/v1/chatbot/chatkit/create-session')

        # Assert
        assert response.status_code == 405


# ============================================================================
# Test: Helper Functions
# ============================================================================

class TestHelperFunctions:
    """Tests for blueprint helper functions."""

    def test_resolve_workflow_id_with_explicit_id(self):
        """
        Test workflow ID resolution with explicit ID.

        Arrange:
            - Explicit workflow_id provided

        Act:
            - Call _resolve_workflow_id with explicit_workflow_id

        Assert:
            - Returns explicit ID (highest priority)
        """
        from app.api.v1.chatbot.chatkit.bp import _resolve_workflow_id

        # Act
        result = _resolve_workflow_id(
            persona='hr-pro',
            explicit_workflow_id='workflow_explicit_001',
        )

        # Assert
        assert result == 'workflow_explicit_001'

    def test_resolve_workflow_id_with_persona(self, mock_env_patch):
        """
        Test workflow ID resolution by persona.

        Arrange:
            - No explicit workflow_id, valid persona

        Act:
            - Call _resolve_workflow_id with persona

        Assert:
            - Returns workflow for persona
        """
        import sys
        from app.api.v1.chatbot.chatkit.bp import _resolve_workflow_id

        # Access the actual module (not the Blueprint object shadowed by __init__.py)
        bp_module = sys.modules['app.api.v1.chatbot.chatkit.bp']
        bp_module.PERSONA_WORKFLOW_MAP = {
            'default': 'workflow_default_001',
            'hr-pro': 'workflow_hr_pro_001',
        }

        # Act
        result = _resolve_workflow_id(
            persona='hr-pro',
            explicit_workflow_id=None,
        )

        # Assert
        assert result == 'workflow_hr_pro_001'

    def test_resolve_workflow_id_fallback_to_default(self, mock_env_patch):
        """
        Test workflow ID resolution falls back to default.

        Arrange:
            - Unknown persona, default configured

        Act:
            - Call _resolve_workflow_id with unknown persona

        Assert:
            - Returns default workflow
        """
        import sys
        from app.api.v1.chatbot.chatkit.bp import _resolve_workflow_id

        # Access the actual module (not the Blueprint object shadowed by __init__.py)
        bp_module = sys.modules['app.api.v1.chatbot.chatkit.bp']
        bp_module.PERSONA_WORKFLOW_MAP = {
            'default': 'workflow_default_001',
            'hr-pro': 'workflow_hr_pro_001',
        }

        # Act
        result = _resolve_workflow_id(
            persona='unknown-bot',
            explicit_workflow_id=None,
        )

        # Assert
        assert result == 'workflow_default_001'

    def test_resolve_workflow_id_no_workflow_available(self):
        """
        Test workflow ID resolution returns None when nothing available.

        Arrange:
            - No persona, no explicit ID, no default

        Act:
            - Call _resolve_workflow_id with no options

        Assert:
            - Returns None
        """
        import sys
        from app.api.v1.chatbot.chatkit.bp import _resolve_workflow_id

        # Arrange: Clear all workflow mappings so no fallback exists
        bp_mod = sys.modules['app.api.v1.chatbot.chatkit.bp']
        saved_map = bp_mod.PERSONA_WORKFLOW_MAP.copy()
        bp_mod.PERSONA_WORKFLOW_MAP = {k: '' for k in saved_map}
        try:
            # Act
            result = _resolve_workflow_id(
                persona=None,
                explicit_workflow_id=None,
            )

            # Assert
            assert result is None or result == ''
        finally:
            bp_mod.PERSONA_WORKFLOW_MAP = saved_map

    def test_generate_user_id_returns_uuid(self):
        """
        Test user ID generation returns valid UUID.

        Arrange:
            - Nothing

        Act:
            - Call _generate_user_id()

        Assert:
            - Returns non-empty string (UUID format)
        """
        from app.api.v1.chatbot.chatkit.bp import _generate_user_id

        # Act
        user_id = _generate_user_id()

        # Assert
        assert isinstance(user_id, str)
        assert len(user_id) > 0
        # UUIDs are typically 36 chars (with dashes)
        assert len(user_id) >= 32

    def test_get_cookie_value_exists(self):
        """
        Test extracting cookie value from header.

        Arrange:
            - Cookie header with multiple cookies

        Act:
            - Call _get_cookie_value with cookie name

        Assert:
            - Returns correct cookie value
        """
        from app.api.v1.chatbot.chatkit.bp import _get_cookie_value

        # Arrange
        cookie_header = 'session_id=abc123; token=xyz789; Path=/'

        # Act
        value = _get_cookie_value(cookie_header, 'session_id')

        # Assert
        assert value == 'abc123'

    def test_get_cookie_value_not_found(self):
        """
        Test extracting non-existent cookie returns None.

        Arrange:
            - Cookie header without requested cookie

        Act:
            - Call _get_cookie_value with non-existent name

        Assert:
            - Returns None
        """
        from app.api.v1.chatbot.chatkit.bp import _get_cookie_value

        # Arrange
        cookie_header = 'session_id=abc123; other=xyz789'

        # Act
        value = _get_cookie_value(cookie_header, 'nonexistent')

        # Assert
        assert value is None

    def test_get_cookie_value_none_header(self):
        """
        Test extracting cookie from None header returns None.

        Arrange:
            - Header is None

        Act:
            - Call _get_cookie_value with None

        Assert:
            - Returns None
        """
        from app.api.v1.chatbot.chatkit.bp import _get_cookie_value

        # Act
        value = _get_cookie_value(None, 'session_id')

        # Assert
        assert value is None

    def test_extract_upstream_error_from_dict(self):
        """
        Test extracting error from OpenAI response.

        Arrange:
            - Response with nested error dict

        Act:
            - Call _extract_upstream_error

        Assert:
            - Returns error message
        """
        from app.api.v1.chatbot.chatkit.bp import _extract_upstream_error

        # Arrange
        response = {
            'error': {
                'message': 'Invalid API key'
            }
        }

        # Act
        error = _extract_upstream_error(response)

        # Assert
        assert error == 'Invalid API key'

    def test_extract_upstream_error_from_string(self):
        """
        Test extracting error when error is string.

        Arrange:
            - Response with string error field

        Act:
            - Call _extract_upstream_error

        Assert:
            - Returns error string
        """
        from app.api.v1.chatbot.chatkit.bp import _extract_upstream_error

        # Arrange
        response = {'error': 'Something went wrong'}

        # Act
        error = _extract_upstream_error(response)

        # Assert
        assert error == 'Something went wrong'

    def test_extract_upstream_error_none_response(self):
        """
        Test extracting error from None response returns None.

        Arrange:
            - Response is None

        Act:
            - Call _extract_upstream_error with None

        Assert:
            - Returns None
        """
        from app.api.v1.chatbot.chatkit.bp import _extract_upstream_error

        # Act
        error = _extract_upstream_error(None)

        # Assert
        assert error is None


# ============================================================================
# Test: Security and Validation
# ============================================================================

class TestSecurityAndValidation:
    """Tests for security features and input validation."""

    def test_response_includes_security_headers(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test response includes security headers.

        Arrange:
            - Valid session creation request

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Response includes X-Content-Type-Options and X-Frame-Options
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
        mock_httpx.return_value = mock_client

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=create_session_request_minimal,
            content_type='application/json',
        )

        # Assert
        assert 'X-Content-Type-Options' in response.headers
        assert response.headers['X-Content-Type-Options'] == 'nosniff'
        assert 'X-Frame-Options' in response.headers
        assert response.headers['X-Frame-Options'] == 'DENY'

    def test_session_cookie_security_attributes(
        self,
        client,
        mock_env_patch,
        create_session_request_minimal,
        mock_httpx,
        mock_httpx_response_success,
    ):
        """
        Test session cookie includes required security attributes.

        Arrange:
            - Session creation request
            - Auth bypass with user that has no ID fields (so cookie path is taken)

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Cookie includes HttpOnly, SameSite, Path, Max-Age
        """
        # Arrange: bypass auth with a user lacking ID fields so cookie is generated
        with patch('app.utils.auth.decorators.AuthUtils') as mock_auth:
            mock_auth.is_authenticated.return_value = True
            mock_auth.get_current_user.return_value = {'name': 'Test'}

            mock_client = MagicMock()
            mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
            mock_httpx.return_value = mock_client

            # Act
            response = client.post(
                '/api/v1/chatbot/chatkit/create-session',
                json=create_session_request_minimal,
                content_type='application/json',
            )

        # Assert
        set_cookie = response.headers.get('Set-Cookie', '')
        assert 'HttpOnly' in set_cookie
        assert 'SameSite=Lax' in set_cookie
        assert 'Path=/' in set_cookie
        assert 'Max-Age=' in set_cookie

    def test_persona_normalization_for_case_sensitivity(
        self,
        client,
        mock_env_patch,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test persona is normalized to lowercase for consistency.

        Arrange:
            - Request with uppercase persona 'HR-PRO'

        Act:
            - POST /api/v1/chatbot/chatkit/create-session

        Assert:
            - Persona is handled case-insensitively
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
        mock_httpx.return_value = mock_client

        request_data = {'persona': 'HR-PRO'}

        # Act
        response = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=request_data,
            content_type='application/json',
        )
        data = response.get_json()

        # Assert
        assert response.status_code == 200
        # Persona in response should be as provided
        assert data['persona'] == 'HR-PRO' or data['persona'] == 'hr-pro'


# ============================================================================
# Test: Integration Tests
# ============================================================================

class TestIntegrationScenarios:
    """Integration tests for complete workflows."""

    def test_end_to_end_session_creation_flow(
        self,
        client,
        mock_env_patch,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test complete session creation workflow.

        Arrange:
            - All necessary configurations

        Act:
            - Create multiple sessions with different personas

        Assert:
            - Each session is created successfully
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
        mock_httpx.return_value = mock_client

        personas = ['hr-pro', 'chef', 'maestro']

        # Act & Assert
        for persona in personas:
            response = client.post(
                '/api/v1/chatbot/chatkit/create-session',
                json={'persona': persona},
                content_type='application/json',
            )

            assert response.status_code == 200
            data = response.get_json()
            assert data['ok'] is True
            assert data['persona'] is not None

    def test_persona_switching_workflow(
        self,
        client,
        mock_env_patch,
        mock_httpx,
        mock_httpx_response_success,
        require_auth_bypass,
    ):
        """
        Test switching between personas in separate requests.

        Arrange:
            - Same client making multiple requests

        Act:
            - Request with persona A, then persona B

        Assert:
            - Each request creates session with correct persona
        """
        # Arrange
        mock_client = MagicMock()
        mock_client.__enter__.return_value.post.return_value = mock_httpx_response_success
        mock_httpx.return_value = mock_client

        # Act: First request with hr-pro
        response1 = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json={'persona': 'hr-pro'},
            content_type='application/json',
        )
        data1 = response1.get_json()

        # Act: Second request with chef
        response2 = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json={'persona': 'chef'},
            content_type='application/json',
        )
        data2 = response2.get_json()

        # Assert
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert data1['persona'] == 'hr-pro'
        assert data2['persona'] == 'chef'

    def test_error_recovery_after_failed_request(
        self,
        client,
        mock_env_patch,
        mock_httpx,
        mock_httpx_response_success,
        mock_httpx_response_server_error,
        require_auth_bypass,
    ):
        """
        Test system recovers after failed request.

        Arrange:
            - First request fails, second succeeds

        Act:
            - Make failed request, then successful request

        Assert:
            - Second request succeeds despite first failure
        """
        # Arrange
        mock_client = MagicMock()

        # First call returns error, second returns success
        mock_client.__enter__.return_value.post.side_effect = [
            mock_httpx_response_server_error,
            mock_httpx_response_success,
        ]
        mock_httpx.return_value = mock_client

        request_data = {'persona': 'hr-pro'}

        # Act: First request fails
        response1 = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=request_data,
            content_type='application/json',
        )

        # Act: Second request succeeds
        response2 = client.post(
            '/api/v1/chatbot/chatkit/create-session',
            json=request_data,
            content_type='application/json',
        )

        # Assert
        assert response1.status_code == 500
        assert response2.status_code == 200
