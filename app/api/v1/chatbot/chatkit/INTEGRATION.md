# ChatKit Blueprint Integration Guide

This guide explains how to integrate the ChatKit blueprint into the MyLocalFoodie Flask application.

## Quick Start

### 1. Install Dependencies

Ensure you have the required dependencies installed:

```bash
# Activate virtual environment
source .venv/bin/activate

# Install dependencies
.venv/bin/pip install openai httpx
```

### 2. Configure Environment Variables

Add the following to your `.env` file:

```bash
# Required: OpenAI API Key
OPENAI_API_KEY=sk-your-api-key-here

# Optional: Custom ChatKit API Base URL
# CHATKIT_API_BASE=https://api.openai.com

# Optional: Workflow ID mappings for personas
CHATKIT_DEFAULT_WORKFLOW_ID=workflow_your_default_id
CHATKIT_HR_PRO_WORKFLOW_ID=workflow_hr_pro_id
CHATKIT_MAESTRO_WORKFLOW_ID=workflow_maestro_id
# ... add more as needed
```

### 3. Register the Blueprint

The ChatKit blueprint needs to be registered with your Flask application. There are two methods:

#### Method A: Auto-Discovery (Recommended)

If your app uses the blueprint registry system, the ChatKit blueprint should be auto-discovered if it's in the correct location.

Update `app/__init__.py` to include chatbot blueprints in the discovery:

```python
# In app/__init__.py, after line 217
# Add chatbot blueprints discovery
try:
    from app.api.v1.chatbot.chatkit import bp as chatkit_bp
    app.register_blueprint(chatkit_bp)
    logger.info("Registered ChatKit blueprint at /api/v1/chatbot/chatkit")
except Exception as e:
    logger.error(f"Failed to register ChatKit blueprint: {e}")
    if config_name == 'production':
        raise
```

#### Method B: Manual Registration

Alternatively, manually register the blueprint in `app/__init__.py`:

```python
def register_chatkit_blueprint(app: Flask) -> None:
    """Register the ChatKit blueprint."""
    try:
        from app.api.v1.chatbot.chatkit import bp as chatkit_bp
        app.register_blueprint(chatkit_bp)
        logger.info("Registered ChatKit blueprint")
    except ImportError as e:
        logger.warning(f"ChatKit blueprint not available: {e}")
    except Exception as e:
        logger.error(f"Failed to register ChatKit blueprint: {e}")
        raise

# Call this function in create_app()
register_chatkit_blueprint(app)
```

### 4. Verify Installation

Start your Flask application:

```bash
.venv/bin/python run.py
```

Test the health endpoint:

```bash
curl http://localhost:5000/api/v1/chatbot/chatkit/health
```

Expected response:

```json
{
  "ok": true,
  "service": "chatkit",
  "version": "1.0.0",
  "openai_sdk_available": true,
  "api_key_configured": true,
  "api_base": "https://api.openai.com",
  "personas_configured": 3
}
```

## Testing the Endpoint

### Get an Auth Token

First, authenticate to get a Bearer token (adjust based on your auth system):

```bash
# Example: Login via auth endpoint
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"payroll_id": "YOUR_PAYROLL_ID", "password": "YOUR_PASSWORD"}'
```

### Create a ChatKit Session

```bash
curl -X POST http://localhost:5000/api/v1/chatbot/chatkit/create-session \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -H "Content-Type: application/json" \
  -d '{
    "persona": "hr-pro"
  }'
```

Expected response:

```json
{
  "ok": true,
  "client_secret": "cs_abc123...",
  "expires_after": 3600,
  "workflow_id": "workflow_hr_pro_id",
  "persona": "hr-pro",
  "user_id": "usr_..."
}
```

## Frontend Integration

### JavaScript Example

```javascript
// Create ChatKit session
async function startChat(persona) {
  const token = localStorage.getItem('auth_token');

  const response = await fetch('/api/v1/chatbot/chatkit/create-session', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ persona })
  });

  if (!response.ok) {
    throw new Error('Failed to create ChatKit session');
  }

  const session = await response.json();
  return session.client_secret;  // Use this for WebSocket auth
}

// Usage
const clientSecret = await startChat('hr-pro');
// Now use clientSecret to establish ChatKit WebSocket connection
```

### React Integration

```typescript
import { useState } from 'react';

function useChatkitSession() {
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(false);

  const createSession = async (persona: string) => {
    setLoading(true);
    try {
      const response = await fetch('/api/v1/chatbot/chatkit/create-session', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${getAuthToken()}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ persona })
      });

      const data = await response.json();
      setSession(data);
      return data;
    } finally {
      setLoading(false);
    }
  };

  return { session, loading, createSession };
}
```

## Troubleshooting

### Error: "Missing OPENAI_API_KEY"

**Solution**: Set `OPENAI_API_KEY` in your `.env` file:

```bash
OPENAI_API_KEY=sk-your-key-here
```

### Error: "Missing workflow configuration"

**Solution**: Either:
1. Provide an explicit `workflow_id` in the request, OR
2. Configure persona-to-workflow mappings in `.env`:

```bash
CHATKIT_DEFAULT_WORKFLOW_ID=workflow_default_123
CHATKIT_HR_PRO_WORKFLOW_ID=workflow_hr_pro_456
```

### Error: "Authentication required"

**Solution**: Include a valid Bearer token in the `Authorization` header:

```bash
Authorization: Bearer YOUR_TOKEN_HERE
```

### Error: "OpenAI SDK not installed"

**Solution**: Install the OpenAI SDK:

```bash
.venv/bin/pip install openai
```

### Blueprint Not Registered

If you get a 404 error, the blueprint may not be registered. Check:

1. **Verify blueprint is imported** in `app/__init__.py`
2. **Check Flask startup logs** for registration messages
3. **List all registered blueprints**:

```python
# In Flask shell
flask shell
>>> from flask import current_app
>>> print(current_app.blueprints.keys())
```

You should see `'chatkit'` in the list.

### CSRF Token Errors

If you're getting CSRF errors, ensure:

1. **CSRF is properly configured** in your Flask app
2. **Include CSRF token** in requests (for browser-based clients)
3. **API clients should use Bearer tokens** (CSRF exempt for API endpoints)

## Advanced Configuration

### Custom Workflow Mapping

To add custom persona-to-workflow mappings at runtime:

```python
from app.api.v1.chatbot.chatkit.config import register_persona_workflow

# Register a new persona
register_persona_workflow("custom-bot", "workflow_custom_123")
```

### Dynamic Workflow Selection

You can override the persona-based routing by providing an explicit `workflow_id`:

```bash
curl -X POST http://localhost:5000/api/v1/chatbot/chatkit/create-session \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "workflow_custom_override"
  }'
```

### Enable File Uploads

To enable file uploads in ChatKit sessions:

```json
{
  "persona": "chef",
  "chatkit_configuration": {
    "file_upload": {
      "enabled": true
    }
  }
}
```

## Security Considerations

### Authentication

- **Required**: All endpoints (except `/health`) require authentication
- **Methods supported**: Bearer tokens, session-based auth
- **Decorator**: `@require_auth` ensures only authenticated users can create sessions

### Input Sanitization

- **MongoDB injection protection**: `@sanitize_request_json()` decorator
- **Automatic**: All request data is sanitized before processing

### Session Cookies

- **HttpOnly**: JavaScript cannot access the cookie
- **SameSite=Lax**: CSRF protection
- **Secure**: HTTPS-only in production
- **Max-Age**: 30 days expiration

### CSRF Protection

- Integrated with Flask-WTF CSRF protection
- Session-based CSRF tokens for browser clients
- API tokens are CSRF-exempt

## Monitoring

### Logging

The ChatKit blueprint logs at various levels:

- **DEBUG**: Session details, workflow resolution, cookie management
- **INFO**: Successful operations, session creation
- **WARNING**: Missing configurations, invalid personas
- **ERROR**: API errors, exceptions

### Log Examples

```
INFO - Registered ChatKit blueprint
INFO - ChatKit session created successfully for user=usr_123
DEBUG - Resolved persona 'hr-pro' to workflow_id: workflow_abc123
WARNING - Persona 'unknown' not found in workflow map
ERROR - ChatKit session creation failed: status=401, error=Invalid API key
```

### Health Check Monitoring

Monitor the health endpoint for service status:

```bash
# Automated health check
curl -f http://localhost:5000/api/v1/chatbot/chatkit/health || echo "Service unhealthy"
```

## Performance

### Timeout Configuration

- **OpenAI API timeout**: 30 seconds
- **HTTP client timeout**: 30 seconds
- **Session expiration**: 3600 seconds (1 hour)

### Connection Pooling

The blueprint uses `httpx.Client` with connection pooling for efficient HTTP requests to OpenAI.

### Caching

Session cookies are cached for 30 days to minimize repeated API calls for the same user.

## Production Deployment

### Checklist

- [ ] Set `OPENAI_API_KEY` in production environment
- [ ] Configure all required workflow IDs
- [ ] Set `FLASK_ENV=production`
- [ ] Enable HTTPS (Secure cookies)
- [ ] Configure proper CORS origins
- [ ] Set up monitoring and alerting
- [ ] Test error handling and fallbacks
- [ ] Review security headers
- [ ] Enable rate limiting (if applicable)

### Environment Variables (Production)

```bash
# Production settings
FLASK_ENV=production
DEBUG=False
SESSION_COOKIE_SECURE=True

# OpenAI Configuration
OPENAI_API_KEY=sk-prod-key-here
CHATKIT_API_BASE=https://api.openai.com

# Workflow mappings
CHATKIT_DEFAULT_WORKFLOW_ID=workflow_prod_default
CHATKIT_HR_PRO_WORKFLOW_ID=workflow_prod_hr_pro
# ... etc
```

## Support

For issues or questions:

1. Check logs in `app.log` or console output
2. Test the health endpoint
3. Enable debug mode for detailed traces
4. Review OpenAI ChatKit documentation
5. Check Flask blueprint registration logs

## Next Steps

After integrating the ChatKit blueprint:

1. **Configure personas**: Map all your personas to ChatKit workflows
2. **Test endpoints**: Verify session creation with different personas
3. **Integrate frontend**: Connect your chat UI to the endpoint
4. **Set up monitoring**: Track session creation and errors
5. **Configure rate limiting**: Prevent abuse
6. **Add analytics**: Track usage patterns

## Resources

- [OpenAI ChatKit Documentation](https://platform.openai.com/docs/chatkit)
- [Flask Blueprints Documentation](https://flask.palletsprojects.com/en/latest/blueprints/)
- [MyLocalFoodie Persona System](../references/personas/)
- [Authentication System](../../../../utils/auth/)
- [MongoDB Sanitization](../../../../utils/validation/)

---

**Created**: 2025-11-20
**Version**: 1.0.0
**Maintainer**: MyLocalFoodie Team
