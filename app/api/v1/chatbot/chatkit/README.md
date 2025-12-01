# ChatKit Integration for MyLocalFoodie

OpenAI ChatKit session management for real-time conversational AI experiences.

## Overview

This module provides a Flask blueprint for creating and managing OpenAI ChatKit sessions. It integrates seamlessly with the MyLocalFoodie project's authentication, security, and persona systems.

## Features

- **Persona-Based Routing**: Automatically select ChatKit workflows based on persona
- **Session Persistence**: Manage user sessions via secure cookies
- **Authentication**: Integrated with MyLocalFoodie's `@require_auth` decorator
- **Security**: MongoDB sanitization, CSRF protection, secure cookies
- **Error Handling**: Comprehensive logging and graceful error responses
- **Flexible Configuration**: Environment-based workflow mapping

## Endpoints

### POST `/api/v1/chatbot/chatkit/create-session`

Creates a new ChatKit session with OpenAI.

**Authentication**: Required (Bearer token or session)

**Request Body**:
```json
{
  "persona": "hr-pro",  // Optional - auto-selects workflow
  "workflow_id": "workflow_abc123",  // Optional - explicit workflow ID
  "chatkit_configuration": {  // Optional
    "file_upload": {
      "enabled": false
    }
  }
}
```

**Response** (200 OK):
```json
{
  "ok": true,
  "client_secret": "cs_...",  // Use for WebSocket authentication
  "expires_after": 3600,       // Seconds until expiration
  "workflow_id": "workflow_abc123",
  "persona": "hr-pro",
  "user_id": "usr_..."
}
```

**Error Responses**:
- `400 Bad Request`: Invalid request body or missing workflow configuration
- `401 Unauthorized`: Authentication required
- `500 Internal Server Error`: OpenAI API error or server misconfiguration

### GET `/api/v1/chatbot/chatkit/health`

Health check endpoint (no authentication required).

**Response**:
```json
{
  "ok": true,
  "service": "chatkit",
  "version": "1.0.0",
  "openai_sdk_available": true,
  "api_key_configured": true,
  "api_base": "https://api.openai.com",
  "personas_configured": 5
}
```

## Environment Variables

Add these to your `.env` file:

### Required

```bash
# OpenAI API Key (required)
OPENAI_API_KEY=sk-...
```

### Optional

```bash
# ChatKit API Base URL (default: https://api.openai.com)
CHATKIT_API_BASE=https://api.openai.com

# Default workflow (fallback when no persona matches)
CHATKIT_DEFAULT_WORKFLOW_ID=workflow_abc123

# Persona-specific workflows
CHATKIT_HR_PRO_WORKFLOW_ID=workflow_hr_pro_123
CHATKIT_HR_MANAGER_WORKFLOW_ID=workflow_hr_mgr_456
CHATKIT_MAESTRO_WORKFLOW_ID=workflow_maestro_789
CHATKIT_CHEF_WORKFLOW_ID=workflow_chef_012
CHATKIT_NUTRITIONIST_WORKFLOW_ID=workflow_nutrition_345
```

## Persona to Workflow Mapping

The blueprint automatically maps persona names to ChatKit workflow IDs:

| Persona | Environment Variable | Description |
|---------|---------------------|-------------|
| `default` | `CHATKIT_DEFAULT_WORKFLOW_ID` | Fallback workflow |
| `hr-pro` | `CHATKIT_HR_PRO_WORKFLOW_ID` | HR Professional assistant |
| `hr-manager` | `CHATKIT_HR_MANAGER_WORKFLOW_ID` | HR Manager assistant |
| `maestro` | `CHATKIT_MAESTRO_WORKFLOW_ID` | General purpose assistant |
| `chef` | `CHATKIT_CHEF_WORKFLOW_ID` | Culinary assistant |
| `nutritionist` | `CHATKIT_NUTRITIONIST_WORKFLOW_ID` | Nutrition assistant |

To add new personas, update:
1. Environment variables (`.env`)
2. `PERSONA_WORKFLOW_MAP` in `bp.py`

## Session Management

### Session Cookies

The blueprint manages user sessions via the `chatkit_session_id` cookie:

- **Name**: `chatkit_session_id`
- **Max-Age**: 30 days
- **Attributes**: HttpOnly, SameSite=Lax, Secure (production only)
- **Purpose**: Persistent user identification across requests

### User ID Resolution

User IDs are resolved in this priority order:

1. **Authenticated User**: Uses `g.user.payroll_id` from `@require_auth`
2. **Existing Cookie**: Reuses `chatkit_session_id` if present
3. **New UUID**: Generates UUID4 for new sessions

## Security Features

### Authentication
- **Decorator**: `@require_auth` ensures only authenticated users can create sessions
- **Token Support**: Accepts Bearer tokens and session-based auth

### Input Sanitization
- **Decorator**: `@sanitize_request_json()` prevents NoSQL injection
- **Validation**: All request fields are sanitized before processing

### Secure Cookies
- **HttpOnly**: Prevents JavaScript access (XSS protection)
- **SameSite=Lax**: CSRF protection
- **Secure**: HTTPS-only in production
- **Max-Age**: Automatic expiration after 30 days

### CSRF Protection
- Integrated with Flask-WTF CSRF protection
- Session-based CSRF tokens

## Usage Examples

### Basic Session Creation

```python
import httpx

response = httpx.post(
    "http://localhost:5000/api/v1/chatbot/chatkit/create-session",
    headers={
        "Authorization": "Bearer YOUR_TOKEN",
        "Content-Type": "application/json"
    },
    json={
        "persona": "hr-pro"
    }
)

data = response.json()
client_secret = data["client_secret"]
# Use client_secret to establish WebSocket connection
```

### With Explicit Workflow ID

```python
response = httpx.post(
    "http://localhost:5000/api/v1/chatbot/chatkit/create-session",
    headers={
        "Authorization": "Bearer YOUR_TOKEN",
        "Content-Type": "application/json"
    },
    json={
        "workflow_id": "workflow_custom_123"
    }
)
```

### With File Upload Enabled

```python
response = httpx.post(
    "http://localhost:5000/api/v1/chatbot/chatkit/create-session",
    headers={
        "Authorization": "Bearer YOUR_TOKEN",
        "Content-Type": "application/json"
    },
    json={
        "persona": "chef",
        "chatkit_configuration": {
            "file_upload": {
                "enabled": True
            }
        }
    }
)
```

## Frontend Integration

### JavaScript Example

```javascript
async function createChatkitSession(persona) {
  const response = await fetch('/api/v1/chatbot/chatkit/create-session', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${authToken}`
    },
    body: JSON.stringify({ persona })
  });

  if (!response.ok) {
    throw new Error('Failed to create ChatKit session');
  }

  const data = await response.json();
  return data.client_secret;  // Use for WebSocket auth
}

// Usage
const clientSecret = await createChatkitSession('hr-pro');
// Establish ChatKit WebSocket connection with clientSecret
```

### React Hook Example

```typescript
import { useState } from 'react';

interface ChatkitSession {
  client_secret: string;
  expires_after: number;
  workflow_id: string;
  persona: string;
  user_id: string;
}

export function useChatkitSession() {
  const [session, setSession] = useState<ChatkitSession | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const createSession = async (persona: string) => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch('/api/v1/chatbot/chatkit/create-session', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`
        },
        body: JSON.stringify({ persona })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to create session');
      }

      const data = await response.json();
      setSession(data);
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  };

  return { session, loading, error, createSession };
}
```

## Error Handling

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| `Missing OPENAI_API_KEY` | API key not configured | Set `OPENAI_API_KEY` in `.env` |
| `Missing workflow configuration` | No workflow ID or persona mapping | Provide `workflow_id` or configure persona mappings |
| `Authentication required` | Missing or invalid auth token | Include valid Bearer token |
| `OpenAI SDK not installed` | Missing dependency | Run `pip install openai` |
| `ChatKit API error: 401` | Invalid API key | Check `OPENAI_API_KEY` is correct |
| `ChatKit API error: 404` | Invalid workflow ID | Verify workflow ID exists in OpenAI |

### Debug Mode

Enable debug mode for detailed error traces:

```bash
# .env
FLASK_ENV=development
DEBUG=True
```

In debug mode, 500 errors include:
- Exception type
- Exception message
- Full traceback (limited to 10 frames)

## Integration with Existing Features

### Maestro Integration

The ChatKit blueprint can be used alongside the existing Maestro endpoint:

```python
# Create ChatKit session
chatkit_response = requests.post('/api/v1/chatbot/chatkit/create-session', json={
    'persona': 'maestro'
})
client_secret = chatkit_response.json()['client_secret']

# Use ChatKit WebSocket for real-time chat
# OR fall back to existing Maestro REST API
maestro_response = requests.post('/api/v1/maestro/chat', json={
    'message': 'Hello',
    'persona': 'maestro'
})
```

### Persona System

ChatKit automatically integrates with the persona system:

```python
# Personas are loaded from:
# app/api/v1/chatbot/references/personas/

# Example directory structure:
# personas/
#   hr-pro/
#     hr-pro-persona.md
#   chef/
#     chef-persona.md
```

## Testing

### Unit Tests

```bash
# Run ChatKit blueprint tests
pytest app/api/v1/chatbot/chatkit/tests/

# Run with coverage
pytest --cov=app.api.v1.chatbot.chatkit app/api/v1/chatbot/chatkit/tests/
```

### Manual Testing

```bash
# Health check
curl http://localhost:5000/api/v1/chatbot/chatkit/health

# Create session (requires auth token)
curl -X POST http://localhost:5000/api/v1/chatbot/chatkit/create-session \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"persona": "hr-pro"}'
```

## Monitoring and Logging

### Log Levels

- **DEBUG**: Session creation details, workflow resolution, cookie management
- **INFO**: Successful session creations, user ID assignments
- **WARNING**: Missing workflow mappings, invalid personas
- **ERROR**: API errors, exception traces

### Log Format

```
2025-11-20 10:30:45 - app.api.v1.chatbot.chatkit.bp - INFO - ChatKit session created successfully for user=usr_123
2025-11-20 10:30:45 - app.api.v1.chatbot.chatkit.bp - DEBUG - Using explicit workflow_id: workflow_abc123
```

## Performance Considerations

- **Timeout**: OpenAI API requests timeout after 30 seconds
- **Connection Pooling**: Uses httpx client with connection reuse
- **Session Caching**: Session cookies persist for 30 days to minimize API calls

## Roadmap

- [ ] WebSocket proxy endpoint for ChatKit real-time connections
- [ ] Session refresh endpoint (extend expiration)
- [ ] Session deletion/revocation endpoint
- [ ] Rate limiting per user
- [ ] Session analytics and metrics
- [ ] Admin endpoint for workflow management
- [ ] Batch session creation for multiple users

## Support

For issues or questions:
- Check logs in `app.log`
- Review OpenAI ChatKit documentation
- Enable debug mode for detailed traces
- Check health endpoint for configuration status

## License

Part of MyLocalFoodie project. Internal use only.
