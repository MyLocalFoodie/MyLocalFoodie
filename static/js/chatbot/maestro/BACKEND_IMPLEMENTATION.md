# Backend Implementation Guide for ChatKit

This guide shows how to implement the backend endpoint required by `chatkit_client.js`.

## Overview

The backend needs to:
1. Create ChatKit sessions with OpenAI API
2. Return client secrets to the frontend
3. Handle session refresh requests
4. Include persona context (optional)
5. Handle errors gracefully

## Prerequisites

```bash
# Install OpenAI Python SDK
pip install openai

# Set environment variables
export OPENAI_API_KEY="sk-xxxxxxxxxxxxx"
export CHATKIT_WORKFLOW_ID="wf_xxxxxxxxxxxxx"
```

## Flask Implementation

### 1. Create Blueprint

```python
# routes/chatkit.py
from flask import Blueprint, request, jsonify, current_app
from openai import OpenAI
import os
from functools import wraps

chatkit_bp = Blueprint('chatkit', __name__)
```

### 2. Authentication Decorator (Optional)

```python
def require_auth(f):
    """Ensure user is authenticated before accessing ChatKit"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Your authentication logic here
        if not current_user.is_authenticated:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function
```

### 3. Session Creation Endpoint

```python
@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
@require_auth  # Optional: remove if no auth needed
def create_chatkit_session():
    """
    Create a new ChatKit session with OpenAI.

    Request body:
    {
      "workflow": {"id": "wf_xxx"},  // Optional, uses env if not provided
      "chatkit_configuration": {
        "file_upload": {"enabled": true}
      },
      "persona": "executive_chef"  // Optional persona context
    }

    Returns:
    {
      "client_secret": "cs_xxx",
      "expires_after": 3600
    }
    """
    try:
        # Get request data
        data = request.get_json() or {}

        # Get workflow ID (from request or environment)
        workflow_id = (
            data.get('workflow', {}).get('id') or
            os.environ.get('CHATKIT_WORKFLOW_ID')
        )

        if not workflow_id:
            return jsonify({
                'error': 'ChatKit workflow ID not configured',
                'details': 'Set CHATKIT_WORKFLOW_ID environment variable'
            }), 500

        # Get OpenAI API key
        api_key = os.environ.get('OPENAI_API_KEY')
        if not api_key:
            return jsonify({
                'error': 'OpenAI API key not configured',
                'details': 'Set OPENAI_API_KEY environment variable'
            }), 500

        # Initialize OpenAI client
        client = OpenAI(api_key=api_key)

        # Get user identifier (use session ID, user ID, or generate)
        user_id = get_user_identifier()

        # Build session configuration
        session_config = {
            'workflow': {'id': workflow_id},
            'user': user_id,
            'chatkit_configuration': {
                'file_upload': {
                    'enabled': data.get('chatkit_configuration', {})
                                  .get('file_upload', {})
                                  .get('enabled', True)
                }
            }
        }

        # Optional: Add persona to metadata (if your workflow supports it)
        persona = data.get('persona')
        if persona:
            session_config['metadata'] = {
                'persona': persona,
                'source': 'maestro'
            }

        # Create ChatKit session with OpenAI
        current_app.logger.info(f'Creating ChatKit session for user {user_id}')
        session = client.chatkit.sessions.create(**session_config)

        # Return session details
        response_data = {
            'client_secret': session.client_secret,
            'expires_after': getattr(session, 'expires_after', 3600)
        }

        current_app.logger.info(f'ChatKit session created: {session.id}')

        return jsonify(response_data), 200

    except Exception as e:
        current_app.logger.error(f'ChatKit session creation failed: {str(e)}')

        # Return structured error
        return jsonify({
            'error': 'Failed to create ChatKit session',
            'details': str(e)
        }), 500


def get_user_identifier():
    """
    Get or generate a user identifier for ChatKit sessions.

    Options:
    1. Use Flask session ID
    2. Use authenticated user ID
    3. Generate random ID
    """
    # Option 1: Use Flask session ID
    from flask import session
    if 'chatkit_user_id' not in session:
        import uuid
        session['chatkit_user_id'] = str(uuid.uuid4())
    return session['chatkit_user_id']

    # Option 2: Use authenticated user ID
    # from flask_login import current_user
    # return str(current_user.id)

    # Option 3: Generate random ID (less recommended)
    # import uuid
    # return str(uuid.uuid4())
```

### 4. Register Blueprint

```python
# app.py or __init__.py
from routes.chatkit import chatkit_bp

def create_app():
    app = Flask(__name__)

    # Register ChatKit blueprint
    app.register_blueprint(chatkit_bp)

    return app
```

## Django Implementation

### 1. Create View

```python
# views/chatkit.py
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from openai import OpenAI
import os
import json

@require_http_methods(["POST"])
def create_chatkit_session(request):
    """Create ChatKit session endpoint"""
    try:
        # Parse request body
        data = json.loads(request.body) if request.body else {}

        # Get workflow ID
        workflow_id = (
            data.get('workflow', {}).get('id') or
            os.environ.get('CHATKIT_WORKFLOW_ID')
        )

        if not workflow_id:
            return JsonResponse({
                'error': 'Workflow ID not configured'
            }, status=500)

        # Get API key
        api_key = os.environ.get('OPENAI_API_KEY')
        if not api_key:
            return JsonResponse({
                'error': 'API key not configured'
            }, status=500)

        # Initialize OpenAI client
        client = OpenAI(api_key=api_key)

        # Get or create user ID
        user_id = request.session.get('chatkit_user_id')
        if not user_id:
            import uuid
            user_id = str(uuid.uuid4())
            request.session['chatkit_user_id'] = user_id

        # Create session
        session = client.chatkit.sessions.create(
            workflow={'id': workflow_id},
            user=user_id,
            chatkit_configuration={
                'file_upload': {
                    'enabled': data.get('chatkit_configuration', {})
                                  .get('file_upload', {})
                                  .get('enabled', True)
                }
            }
        )

        # Return response
        return JsonResponse({
            'client_secret': session.client_secret,
            'expires_after': getattr(session, 'expires_after', 3600)
        })

    except Exception as e:
        return JsonResponse({
            'error': 'Failed to create session',
            'details': str(e)
        }, status=500)
```

### 2. Add URL Pattern

```python
# urls.py
from django.urls import path
from .views import chatkit

urlpatterns = [
    path('api/v1/chatbot/chatkit/create-session',
         chatkit.create_chatkit_session,
         name='chatkit_create_session'),
]
```

## FastAPI Implementation

```python
# main.py
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from openai import OpenAI
import os
from typing import Optional
import uuid

app = FastAPI()

class WorkflowConfig(BaseModel):
    id: Optional[str] = None

class FileUploadConfig(BaseModel):
    enabled: bool = True

class ChatKitConfig(BaseModel):
    file_upload: FileUploadConfig = FileUploadConfig()

class SessionRequest(BaseModel):
    workflow: Optional[WorkflowConfig] = None
    chatkit_configuration: Optional[ChatKitConfig] = None
    persona: Optional[str] = None


@app.post("/api/v1/chatbot/chatkit/create-session")
async def create_chatkit_session(
    request: Request,
    session_request: SessionRequest
):
    """Create ChatKit session endpoint"""
    try:
        # Get workflow ID
        workflow_id = (
            session_request.workflow.id if session_request.workflow else None
        ) or os.environ.get('CHATKIT_WORKFLOW_ID')

        if not workflow_id:
            raise HTTPException(
                status_code=500,
                detail="Workflow ID not configured"
            )

        # Get API key
        api_key = os.environ.get('OPENAI_API_KEY')
        if not api_key:
            raise HTTPException(
                status_code=500,
                detail="API key not configured"
            )

        # Initialize OpenAI client
        client = OpenAI(api_key=api_key)

        # Get or generate user ID
        user_id = request.session.get('chatkit_user_id', str(uuid.uuid4()))

        # Create session
        session = client.chatkit.sessions.create(
            workflow={'id': workflow_id},
            user=user_id,
            chatkit_configuration={
                'file_upload': {
                    'enabled': session_request.chatkit_configuration.file_upload.enabled
                    if session_request.chatkit_configuration else True
                }
            }
        )

        return {
            'client_secret': session.client_secret,
            'expires_after': getattr(session, 'expires_after', 3600)
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create session: {str(e)}"
        )
```

## Environment Configuration

### Development (.env)

```bash
# OpenAI Configuration
OPENAI_API_KEY=sk-xxxxxxxxxxxxx
CHATKIT_WORKFLOW_ID=wf_xxxxxxxxxxxxx

# Optional: Custom ChatKit API base
CHATKIT_API_BASE=https://api.openai.com

# Flask configuration
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
```

### Production

```bash
# Use secure environment variable management
# AWS Secrets Manager, HashiCorp Vault, etc.

export OPENAI_API_KEY=$(aws secretsmanager get-secret-value --secret-id openai-api-key --query SecretString --output text)
export CHATKIT_WORKFLOW_ID=$(aws secretsmanager get-secret-value --secret-id chatkit-workflow-id --query SecretString --output text)
```

## Error Handling Best Practices

### 1. Structured Error Responses

```python
def error_response(message, details=None, status_code=500):
    """Return structured error response"""
    response = {'error': message}
    if details:
        response['details'] = details
    return jsonify(response), status_code
```

### 2. Logging

```python
import logging

logger = logging.getLogger(__name__)

@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
def create_chatkit_session():
    try:
        logger.info('ChatKit session creation requested')
        # ... session creation logic
        logger.info(f'Session created successfully: {session.id}')
        return response
    except Exception as e:
        logger.error(f'Session creation failed: {str(e)}', exc_info=True)
        return error_response('Session creation failed', str(e))
```

### 3. Rate Limiting

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
@limiter.limit("10 per minute")
def create_chatkit_session():
    # ... session creation logic
```

## Testing

### Unit Test Example (pytest)

```python
# test_chatkit.py
import pytest
from unittest.mock import Mock, patch
from app import create_app

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@patch('routes.chatkit.OpenAI')
def test_create_session_success(mock_openai, client):
    """Test successful session creation"""
    # Mock OpenAI response
    mock_session = Mock()
    mock_session.client_secret = 'cs_test123'
    mock_session.expires_after = 3600

    mock_openai.return_value.chatkit.sessions.create.return_value = mock_session

    # Make request
    response = client.post(
        '/api/v1/chatbot/chatkit/create-session',
        json={'workflow': {'id': 'wf_test'}},
        content_type='application/json'
    )

    # Assert
    assert response.status_code == 200
    data = response.get_json()
    assert data['client_secret'] == 'cs_test123'
    assert data['expires_after'] == 3600

@patch('routes.chatkit.OpenAI')
def test_create_session_missing_workflow(mock_openai, client):
    """Test session creation with missing workflow ID"""
    response = client.post(
        '/api/v1/chatbot/chatkit/create-session',
        json={},
        content_type='application/json'
    )

    assert response.status_code == 500
    data = response.get_json()
    assert 'error' in data
```

### Integration Test Example

```python
def test_chatkit_integration(client):
    """Test full ChatKit integration flow"""
    # Create session
    response = client.post('/api/v1/chatbot/chatkit/create-session')
    assert response.status_code == 200

    data = response.get_json()
    assert 'client_secret' in data

    # Verify session works (would require actual OpenAI API call)
    # ... additional verification
```

## Security Considerations

### 1. CSRF Protection

```python
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect(app)

# Exempt if using session-based auth
@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
@csrf.exempt  # Only if you have other auth
def create_chatkit_session():
    # ... implementation
```

### 2. Input Validation

```python
from marshmallow import Schema, fields, validate

class SessionRequestSchema(Schema):
    workflow = fields.Dict(keys=fields.Str(), values=fields.Str())
    chatkit_configuration = fields.Dict()
    persona = fields.Str(validate=validate.OneOf([
        'default', 'executive_chef', 'business_manager',
        'accountant', 'hr_manager'
    ]))

schema = SessionRequestSchema()

@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
def create_chatkit_session():
    errors = schema.validate(request.json)
    if errors:
        return jsonify({'error': 'Invalid request', 'details': errors}), 400
    # ... proceed with validated data
```

### 3. API Key Protection

```python
# Never expose API key in responses
# Never log API key
# Use environment variables
# Rotate keys regularly

# Good
api_key = os.environ.get('OPENAI_API_KEY')

# Bad
api_key = 'sk-xxxxxxxxxxxxx'  # Hardcoded
```

## Monitoring

### 1. Metrics Collection

```python
from prometheus_client import Counter, Histogram

session_created = Counter(
    'chatkit_sessions_created_total',
    'Total number of ChatKit sessions created'
)

session_duration = Histogram(
    'chatkit_session_creation_duration_seconds',
    'Time spent creating ChatKit sessions'
)

@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
def create_chatkit_session():
    with session_duration.time():
        # ... session creation logic
        session_created.inc()
        return response
```

### 2. Health Check

```python
@chatkit_bp.route('/api/v1/chatbot/chatkit/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Verify OpenAI API key is set
        if not os.environ.get('OPENAI_API_KEY'):
            return jsonify({'status': 'unhealthy', 'reason': 'Missing API key'}), 503

        # Verify workflow ID is set
        if not os.environ.get('CHATKIT_WORKFLOW_ID'):
            return jsonify({'status': 'unhealthy', 'reason': 'Missing workflow ID'}), 503

        return jsonify({'status': 'healthy'}), 200

    except Exception as e:
        return jsonify({'status': 'unhealthy', 'reason': str(e)}), 503
```

## Deployment Checklist

- [ ] Set `OPENAI_API_KEY` in production environment
- [ ] Set `CHATKIT_WORKFLOW_ID` in production environment
- [ ] Enable HTTPS for all ChatKit endpoints
- [ ] Configure CORS if frontend is on different domain
- [ ] Set up rate limiting
- [ ] Enable logging and monitoring
- [ ] Test session creation in production
- [ ] Verify CSP headers allow ChatKit script
- [ ] Test with real workflow from Agent Builder
- [ ] Set up error alerting
- [ ] Document API for team

## Troubleshooting

### Session Creation Fails

1. Check API key is valid: `echo $OPENAI_API_KEY`
2. Verify workflow ID exists in Agent Builder
3. Check OpenAI API status: https://status.openai.com
4. Review backend logs for errors
5. Test with curl:

```bash
curl -X POST http://localhost:5000/api/v1/chatbot/chatkit/create-session \
  -H "Content-Type: application/json" \
  -d '{"workflow":{"id":"wf_xxx"}}'
```

### CORS Issues

```python
from flask_cors import CORS

# Allow specific origin
CORS(app, resources={
    r"/api/v1/chatbot/chatkit/*": {
        "origins": ["https://yourdomain.com"]
    }
})
```

### Rate Limit Issues

```python
# Increase limits for ChatKit endpoints
@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
@limiter.limit("30 per minute")  # Higher limit
def create_chatkit_session():
    # ... implementation
```

## Additional Resources

- [OpenAI ChatKit Documentation](https://platform.openai.com/docs/guides/chatkit)
- [OpenAI Python SDK](https://github.com/openai/openai-python)
- [Agent Builder Guide](https://platform.openai.com/docs/guides/agent-builder)
- [Flask Best Practices](https://flask.palletsprojects.com/en/latest/patterns/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
