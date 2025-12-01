# -*- coding: utf-8 -*-
# ============================================================================
#              app/api/v1/chatbot/chatkit/examples.py
#                ChatKit Integration Usage Examples
# ============================================================================
"""
Example code demonstrating how to integrate with the ChatKit API endpoint.

This file contains example client code for:
- Creating ChatKit sessions
- Handling errors
- Managing session cookies
- Using different personas
- Frontend integration patterns

These examples are for documentation and testing purposes.
"""

from __future__ import annotations

import os
from typing import Optional, Dict, Any

# ============================================================================
# Python Client Examples
# ============================================================================

def example_create_session_basic(auth_token: str, base_url: str = "http://localhost:5000") -> Dict[str, Any]:
    """
    Basic example: Create a ChatKit session with default settings.

    Args:
        auth_token: Bearer authentication token
        base_url: Base URL of the API (default: localhost:5000)

    Returns:
        Response data dictionary

    Example:
        >>> token = "your_auth_token_here"
        >>> response = example_create_session_basic(token)
        >>> print(response['client_secret'])
    """
    import httpx

    response = httpx.post(
        f"{base_url}/api/v1/chatbot/chatkit/create-session",
        headers={
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json"
        },
        json={
            "persona": "default"
        }
    )

    response.raise_for_status()
    return response.json()


def example_create_session_with_persona(
    auth_token: str,
    persona: str,
    base_url: str = "http://localhost:5000"
) -> Dict[str, Any]:
    """
    Create a ChatKit session with a specific persona.

    Args:
        auth_token: Bearer authentication token
        persona: Persona name (e.g., "hr-pro", "chef", "maestro")
        base_url: Base URL of the API

    Returns:
        Response data dictionary

    Example:
        >>> token = "your_auth_token_here"
        >>> response = example_create_session_with_persona(token, "hr-pro")
        >>> print(f"Workflow ID: {response['workflow_id']}")
    """
    import httpx

    response = httpx.post(
        f"{base_url}/api/v1/chatbot/chatkit/create-session",
        headers={
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json"
        },
        json={
            "persona": persona
        }
    )

    response.raise_for_status()
    return response.json()


def example_create_session_explicit_workflow(
    auth_token: str,
    workflow_id: str,
    base_url: str = "http://localhost:5000"
) -> Dict[str, Any]:
    """
    Create a ChatKit session with an explicit workflow ID.

    Args:
        auth_token: Bearer authentication token
        workflow_id: ChatKit workflow ID (e.g., "workflow_abc123")
        base_url: Base URL of the API

    Returns:
        Response data dictionary

    Example:
        >>> token = "your_auth_token_here"
        >>> response = example_create_session_explicit_workflow(
        ...     token,
        ...     "workflow_abc123"
        ... )
    """
    import httpx

    response = httpx.post(
        f"{base_url}/api/v1/chatbot/chatkit/create-session",
        headers={
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json"
        },
        json={
            "workflow_id": workflow_id
        }
    )

    response.raise_for_status()
    return response.json()


def example_create_session_with_file_upload(
    auth_token: str,
    persona: str,
    base_url: str = "http://localhost:5000"
) -> Dict[str, Any]:
    """
    Create a ChatKit session with file upload enabled.

    Args:
        auth_token: Bearer authentication token
        persona: Persona name
        base_url: Base URL of the API

    Returns:
        Response data dictionary

    Example:
        >>> token = "your_auth_token_here"
        >>> response = example_create_session_with_file_upload(token, "chef")
        >>> print(f"File upload enabled: {response.get('file_upload_enabled')}")
    """
    import httpx

    response = httpx.post(
        f"{base_url}/api/v1/chatbot/chatkit/create-session",
        headers={
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json"
        },
        json={
            "persona": persona,
            "chatkit_configuration": {
                "file_upload": {
                    "enabled": True
                }
            }
        }
    )

    response.raise_for_status()
    return response.json()


def example_error_handling(auth_token: str, base_url: str = "http://localhost:5000") -> None:
    """
    Example demonstrating proper error handling.

    Args:
        auth_token: Bearer authentication token
        base_url: Base URL of the API

    Example:
        >>> token = "your_auth_token_here"
        >>> example_error_handling(token)
    """
    import httpx

    try:
        response = httpx.post(
            f"{base_url}/api/v1/chatbot/chatkit/create-session",
            headers={
                "Authorization": f"Bearer {auth_token}",
                "Content-Type": "application/json"
            },
            json={
                "persona": "non-existent-persona"
            }
        )

        response.raise_for_status()
        data = response.json()

        if not data.get("ok"):
            print(f"Error: {data.get('error')}")
        else:
            print(f"Success! Client secret: {data.get('client_secret')}")

    except httpx.HTTPStatusError as e:
        print(f"HTTP error: {e.response.status_code}")
        print(f"Response: {e.response.json()}")

    except httpx.RequestError as e:
        print(f"Request error: {e}")

    except Exception as e:
        print(f"Unexpected error: {e}")


# ============================================================================
# Python Client Class
# ============================================================================

class ChatkitClient:
    """
    Python client for ChatKit session management.

    This class provides a convenient interface for creating and managing
    ChatKit sessions.

    Example:
        >>> client = ChatkitClient(auth_token="your_token", base_url="http://localhost:5000")
        >>> session = client.create_session(persona="hr-pro")
        >>> print(session.client_secret)
    """

    def __init__(self, auth_token: str, base_url: str = "http://localhost:5000"):
        """
        Initialize the ChatKit client.

        Args:
            auth_token: Bearer authentication token
            base_url: Base URL of the API
        """
        self.auth_token = auth_token
        self.base_url = base_url.rstrip("/")
        self._client = None

    def _get_client(self):
        """Get or create httpx client."""
        if self._client is None:
            import httpx
            self._client = httpx.Client(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.auth_token}",
                    "Content-Type": "application/json"
                },
                timeout=30.0
            )
        return self._client

    def create_session(
        self,
        persona: Optional[str] = None,
        workflow_id: Optional[str] = None,
        file_upload_enabled: bool = False
    ) -> Dict[str, Any]:
        """
        Create a new ChatKit session.

        Args:
            persona: Persona name (optional)
            workflow_id: Explicit workflow ID (optional, overrides persona)
            file_upload_enabled: Enable file uploads (default: False)

        Returns:
            Session data dictionary with client_secret, expires_after, etc.

        Raises:
            httpx.HTTPStatusError: If the request fails

        Example:
            >>> client = ChatkitClient("your_token")
            >>> session = client.create_session(persona="chef")
            >>> print(session['client_secret'])
        """
        payload = {}

        if workflow_id:
            payload["workflow_id"] = workflow_id
        elif persona:
            payload["persona"] = persona

        if file_upload_enabled:
            payload["chatkit_configuration"] = {
                "file_upload": {"enabled": True}
            }

        response = self._get_client().post(
            "/api/v1/chatbot/chatkit/create-session",
            json=payload
        )

        response.raise_for_status()
        return response.json()

    def health_check(self) -> Dict[str, Any]:
        """
        Check the health of the ChatKit service.

        Returns:
            Health status dictionary

        Example:
            >>> client = ChatkitClient("your_token")
            >>> health = client.health_check()
            >>> print(health['ok'])
        """
        response = self._get_client().get("/api/v1/chatbot/chatkit/health")
        response.raise_for_status()
        return response.json()

    def close(self):
        """Close the HTTP client."""
        if self._client:
            self._client.close()
            self._client = None

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


# ============================================================================
# JavaScript/TypeScript Examples (as comments)
# ============================================================================

"""
// ============================================================================
// JavaScript/Fetch API Example
// ============================================================================

async function createChatkitSession(authToken, persona) {
  const response = await fetch('/api/v1/chatbot/chatkit/create-session', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${authToken}`
    },
    body: JSON.stringify({ persona })
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || 'Failed to create ChatKit session');
  }

  return await response.json();
}

// Usage
const authToken = 'your_auth_token_here';
const session = await createChatkitSession(authToken, 'hr-pro');
console.log('Client Secret:', session.client_secret);

// ============================================================================
// TypeScript Example with Types
// ============================================================================

interface ChatkitSession {
  ok: boolean;
  client_secret: string;
  expires_after: number;
  workflow_id: string;
  persona: string;
  user_id: string;
}

interface ChatkitError {
  ok: false;
  error: string;
  debug?: {
    type: string;
    message: string;
    traceback: string;
  };
}

async function createChatkitSessionTyped(
  authToken: string,
  options: {
    persona?: string;
    workflow_id?: string;
    file_upload_enabled?: boolean;
  }
): Promise<ChatkitSession> {
  const payload: any = {};

  if (options.workflow_id) {
    payload.workflow_id = options.workflow_id;
  } else if (options.persona) {
    payload.persona = options.persona;
  }

  if (options.file_upload_enabled) {
    payload.chatkit_configuration = {
      file_upload: { enabled: true }
    };
  }

  const response = await fetch('/api/v1/chatbot/chatkit/create-session', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${authToken}`
    },
    body: JSON.stringify(payload)
  });

  const data = await response.json();

  if (!response.ok || !data.ok) {
    throw new Error((data as ChatkitError).error || 'Failed to create session');
  }

  return data as ChatkitSession;
}

// Usage with TypeScript
const session = await createChatkitSessionTyped('your_token', {
  persona: 'chef',
  file_upload_enabled: true
});

// ============================================================================
// React Hook Example
// ============================================================================

import { useState, useCallback } from 'react';

function useChatkitSession() {
  const [session, setSession] = useState<ChatkitSession | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const createSession = useCallback(async (
    authToken: string,
    persona: string
  ) => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch('/api/v1/chatbot/chatkit/create-session', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify({ persona })
      });

      const data = await response.json();

      if (!response.ok || !data.ok) {
        throw new Error(data.error || 'Failed to create session');
      }

      setSession(data);
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  return { session, loading, error, createSession };
}

// Usage in React component
function ChatComponent() {
  const { session, loading, error, createSession } = useChatkitSession();
  const authToken = 'your_auth_token_here';

  const handleStartChat = async () => {
    try {
      await createSession(authToken, 'hr-pro');
      // Use session.client_secret to establish WebSocket connection
    } catch (err) {
      console.error('Failed to create session:', err);
    }
  };

  return (
    <div>
      <button onClick={handleStartChat} disabled={loading}>
        {loading ? 'Creating session...' : 'Start Chat'}
      </button>
      {error && <div className="error">{error}</div>}
      {session && <div>Session ID: {session.user_id}</div>}
    </div>
  );
}

// ============================================================================
// Axios Example
// ============================================================================

import axios from 'axios';

const chatkitApi = axios.create({
  baseURL: '/api/v1/chatbot/chatkit',
  headers: {
    'Content-Type': 'application/json'
  }
});

// Add auth token to all requests
chatkitApi.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Create session with error handling
async function createSessionAxios(persona: string): Promise<ChatkitSession> {
  try {
    const response = await chatkitApi.post('/create-session', { persona });
    return response.data;
  } catch (error) {
    if (axios.isAxiosError(error) && error.response) {
      throw new Error(error.response.data.error || 'Failed to create session');
    }
    throw error;
  }
}

// Health check
async function checkHealth(): Promise<boolean> {
  try {
    const response = await chatkitApi.get('/health');
    return response.data.ok;
  } catch {
    return false;
  }
}
"""

# ============================================================================
# Testing Examples
# ============================================================================

def test_chatkit_integration():
    """
    Example test demonstrating how to test ChatKit integration.

    This would typically be in a test file with pytest.
    """
    import httpx
    from unittest.mock import patch, MagicMock

    # Mock the OpenAI API response
    mock_response = {
        "client_secret": "cs_test123",
        "expires_after": 3600
    }

    with patch('httpx.Client') as mock_client:
        mock_client.return_value.__enter__.return_value.post.return_value.status_code = 200
        mock_client.return_value.__enter__.return_value.post.return_value.json.return_value = mock_response

        # Test session creation
        client = ChatkitClient(auth_token="test_token")
        session = client.create_session(persona="hr-pro")

        assert session["client_secret"] == "cs_test123"
        assert session["expires_after"] == 3600


# ============================================================================
# CLI Examples
# ============================================================================

def cli_example():
    """
    Command-line interface example for testing ChatKit integration.

    Usage:
        python examples.py --token YOUR_TOKEN --persona hr-pro
    """
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="ChatKit Session Creator")
    parser.add_argument("--token", required=True, help="Authentication token")
    parser.add_argument("--persona", default="default", help="Persona name")
    parser.add_argument("--base-url", default="http://localhost:5000", help="API base URL")
    parser.add_argument("--file-upload", action="store_true", help="Enable file uploads")

    args = parser.parse_args()

    try:
        with ChatkitClient(auth_token=args.token, base_url=args.base_url) as client:
            print(f"Creating session for persona: {args.persona}")

            session = client.create_session(
                persona=args.persona,
                file_upload_enabled=args.file_upload
            )

            print("\n✅ Session created successfully!")
            print(f"Client Secret: {session['client_secret']}")
            print(f"Expires After: {session['expires_after']} seconds")
            print(f"Workflow ID: {session['workflow_id']}")
            print(f"User ID: {session['user_id']}")

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    # Run CLI if executed directly
    cli_example()
