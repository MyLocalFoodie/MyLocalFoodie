# ChatKit Integration for Maestro

This document describes the ChatKit integration client for the Maestro chat interface.

## Files Created

1. **`chatkit_client.js`** - Main ChatKit client implementation
2. **`/static/css/chatkit.css`** - ChatKit styling and error overlay

## Overview

The ChatKit client provides a complete integration layer between the Maestro chat interface and OpenAI's ChatKit web component. It handles:

- Session management and token refresh
- Persona-aware conversations
- Theme switching (light/dark mode)
- File uploads
- Error handling with retry logic
- Client-side tool/action handling
- CSP compliance (no inline code)

## Architecture

### State Management

The client maintains session state including:
- `clientSecret` - Current ChatKit session token
- `expiresAfter` - Session expiration time
- `currentPersona` - Active persona ID
- `currentTheme` - Current theme ('light' or 'dark')
- `chatkitInstance` - Reference to ChatKit web component

### Session Flow

```
1. User loads page
   ↓
2. chatkit_client.js bootstraps
   ↓
3. fetchSessionToken() called
   ↓
4. POST to /api/v1/chatbot/chatkit/create-session
   ↓
5. Backend creates ChatKit session with OpenAI
   ↓
6. Returns { client_secret, expires_after }
   ↓
7. ChatKit initializes with client_secret
   ↓
8. Session auto-refreshes before expiry
```

## Backend Requirements

### API Endpoint

The backend must provide a session creation endpoint:

**Endpoint:** `POST /api/v1/chatbot/chatkit/create-session`

**Request Headers:**
```
Content-Type: application/json
X-CSRFToken: <csrf_token>
```

**Request Body:**
```json
{
  "workflow": {
    "id": "wf_xxxxxxxxxxxxx"
  },
  "chatkit_configuration": {
    "file_upload": {
      "enabled": true
    }
  },
  "persona": "executive_chef"  // Optional, current persona
}
```

**Response (Success):**
```json
{
  "client_secret": "cs_xxxxxxxxxxxxx",
  "expires_after": 3600
}
```

**Response (Error):**
```json
{
  "error": "Error message",
  "details": { ... }
}
```

### Backend Implementation Example (Python/Flask)

```python
from flask import Blueprint, request, jsonify
from openai import OpenAI
import os

chatkit_bp = Blueprint('chatkit', __name__)
openai_client = OpenAI(api_key=os.environ['OPENAI_API_KEY'])

@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
def create_chatkit_session():
    """Create a new ChatKit session with OpenAI"""
    try:
        data = request.get_json() or {}

        # Get workflow ID from config
        workflow_id = os.environ.get('CHATKIT_WORKFLOW_ID')
        if not workflow_id:
            return jsonify({'error': 'ChatKit workflow not configured'}), 500

        # Create session with OpenAI
        session = openai_client.chatkit.sessions.create(
            workflow={'id': workflow_id},
            user=request.user_id,  # Your user identification
            chatkit_configuration={
                'file_upload': {
                    'enabled': data.get('chatkit_configuration', {})
                              .get('file_upload', {})
                              .get('enabled', True)
                }
            }
        )

        return jsonify({
            'client_secret': session.client_secret,
            'expires_after': session.expires_after
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500
```

## Frontend Integration

### 1. Add ChatKit Script to HTML

Add the ChatKit web component script to your page `<head>`:

```html
<!-- In templates/chatbot/maestro.html -->
{% block extra_head %}
  <!-- Existing styles... -->

  <!-- ChatKit Web Component -->
  <script
    src="https://cdn.platform.openai.com/deployments/chatkit/chatkit.js"
    async
  ></script>

  <!-- ChatKit Styles -->
  <link rel="stylesheet" href="{{ url_for('static', filename='css/chatkit.css') }}">
{% endblock %}
```

### 2. Add Meta Tag for Auto-Initialization

```html
<!-- Enable auto-init (optional) -->
<meta name="chatkit-auto-init" content="true">
```

### 3. Load ChatKit Client Script

```html
{% block extra_scripts %}
  <!-- Existing scripts... -->

  <!-- ChatKit Client -->
  <script
    src="{{ url_for('static', filename='js/chatbot/maestro/chatkit_client.js') }}"
    nonce="{{ csp_nonce() }}"
    defer
  ></script>
{% endblock %}
```

### 4. Manual Initialization (Alternative)

If auto-init is disabled, trigger initialization manually:

```javascript
// Option 1: Direct call
window.ChatKitClient.initialize();

// Option 2: Event dispatch
document.dispatchEvent(new CustomEvent('chatkit:initialize'));
```

## Configuration

### Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-xxxxxxxxxxxxx
CHATKIT_WORKFLOW_ID=wf_xxxxxxxxxxxxx

# Optional
CHATKIT_API_BASE=https://api.openai.com  # Default
```

### Client Configuration

Edit constants at the top of `chatkit_client.js`:

```javascript
const SESSION_ENDPOINT = '/api/v1/chatbot/chatkit/create-session';
const WORKFLOW_ID = null; // Set via backend or config
const SESSION_REFRESH_THRESHOLD = 60 * 5; // Refresh 5 min before expiry
const MAX_RETRY_ATTEMPTS = 3;
const RETRY_DELAY_MS = 1000;
```

## Features

### 1. Persona Integration

The client automatically includes the current persona in session requests:

```javascript
// Persona changes are detected via event
document.addEventListener('maestro:persona-changed', (e) => {
  const personaId = e.detail.id;
  // Stored in localStorage and included in next session refresh
});
```

### 2. Theme Switching

Automatic theme detection and application:

```javascript
// Theme changes are detected from DOM
const observer = new MutationObserver(() => {
  const theme = document.documentElement.classList.contains('dark')
    ? 'dark'
    : 'light';
  ChatKitClient.applyTheme(theme);
});
```

Manual theme switching via client tool:

```javascript
// Backend can invoke theme switch
{
  "name": "switch_theme",
  "params": {
    "theme": "dark"  // or "light"
  }
}
```

### 3. File Uploads

File uploads are enabled by default in the ChatKit configuration:

```javascript
chatkit_configuration: {
  file_upload: {
    enabled: true
  }
}
```

### 4. Error Handling

Multiple layers of error handling:

1. **Network errors** - Automatic retry with exponential backoff
2. **Session errors** - User-friendly error overlay with retry button
3. **ChatKit errors** - Logged and handled gracefully

Error overlay example:
```
⚠️
Failed to connect to ChatKit.
Please check your connection and try again.

[Retry Connection]
```

### 5. Session Refresh

Automatic session refresh before expiration:

```javascript
// Refreshes 5 minutes before session expires
if (remaining <= SESSION_REFRESH_THRESHOLD) {
  return await fetchSessionToken(true);
}
```

## Client-Side Tools

The client supports custom tool handlers:

### Built-in Tools

1. **Theme Switch**
   ```json
   {
     "name": "switch_theme",
     "params": {
       "theme": "dark"
     }
   }
   ```

2. **Persona Switch**
   ```json
   {
     "name": "switch_persona",
     "params": {
       "persona_id": "executive_chef"
     }
   }
   ```

### Adding Custom Tools

Add tool handlers in `handleClientTool()`:

```javascript
async function handleClientTool(invocation) {
  const { name, params } = invocation;

  if (name === 'my_custom_tool') {
    try {
      // Your tool logic here
      const result = await processCustomTool(params);
      return { success: true, result };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  // ... existing tools
}
```

## API Reference

### Window API

The client exposes a global API on `window.ChatKitClient`:

```javascript
// Initialize ChatKit
window.ChatKitClient.initialize()

// Get current state
const state = window.ChatKitClient.getState()
// Returns: { clientSecret, expiresAfter, currentPersona, currentTheme, ... }

// Get current theme
const theme = window.ChatKitClient.getCurrentTheme()
// Returns: 'light' | 'dark'

// Get current persona
const persona = window.ChatKitClient.getCurrentPersona()
// Returns: string | null

// Apply theme
window.ChatKitClient.applyTheme('dark')
```

### Events

#### Dispatched Events

- `maestro:persona-changed` - When persona changes
  ```javascript
  document.dispatchEvent(new CustomEvent('maestro:persona-changed', {
    detail: { id: 'executive_chef' }
  }));
  ```

#### Listened Events

- `chatkit:initialize` - Trigger initialization
- `chatkit-script-loaded` - ChatKit script loaded successfully
- `chatkit-script-error` - ChatKit script failed to load

## Troubleshooting

### ChatKit Not Loading

1. Check browser console for errors
2. Verify ChatKit script is accessible:
   ```
   https://cdn.platform.openai.com/deployments/chatkit/chatkit.js
   ```
3. Check CSP headers allow external scripts
4. Ensure `nonce` attributes match CSP policy

### Session Creation Fails

1. Check backend endpoint is accessible:
   ```bash
   curl -X POST http://localhost:5000/api/v1/chatbot/chatkit/create-session \
     -H "Content-Type: application/json"
   ```
2. Verify `OPENAI_API_KEY` is set in environment
3. Check `CHATKIT_WORKFLOW_ID` is configured
4. Review backend logs for OpenAI API errors

### Theme Not Switching

1. Verify `localStorage.theme` is being set
2. Check `document.documentElement` has `dark` class
3. Ensure `theme_pref.js` is loaded
4. Check ChatKit instance supports theme changes

### Persona Not Persisting

1. Check localStorage is accessible
2. Verify `maestro_persona` key in localStorage
3. Ensure persona change events are firing
4. Check `persona-select` or `persona-dropdown` element exists

## Performance Considerations

### Session Caching

- Sessions are cached in memory
- Tokens refreshed automatically before expiry
- Reduces API calls and improves responsiveness

### Retry Logic

- Exponential backoff: 1s, 2s, 4s
- Maximum 3 retry attempts
- Prevents hammering backend on failures

### Lazy Loading

- ChatKit script loaded asynchronously
- Initialization deferred until script ready
- Doesn't block page rendering

## Security

### CSRF Protection

All API requests include CSRF token:
```javascript
headers: {
  'X-CSRFToken': CSRF_TOKEN
}
```

### CSP Compliance

- No inline JavaScript
- Uses nonce attributes for allowed scripts
- External scripts from trusted CDN only

### Session Security

- Client secrets never stored permanently
- Automatic token refresh
- Sessions tied to user identity (backend)

## Browser Support

Tested and supported:
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

Required browser features:
- Web Components (Custom Elements)
- ES6+ JavaScript
- localStorage
- MutationObserver
- fetch API

## Migration from Maestro.js

To use ChatKit instead of the existing maestro.js chat:

1. Keep maestro.js for fallback
2. Load chatkit_client.js after maestro.js
3. Add conditional logic to hide/show based on availability:

```javascript
if (window.ChatKitClient && window.customElements.get('openai-chatkit')) {
  // Use ChatKit
  document.getElementById('maestro-app').classList.add('chatkit-active');
  window.ChatKitClient.initialize();
} else {
  // Use fallback maestro.js
  console.log('ChatKit unavailable, using maestro.js');
}
```

## Testing

### Manual Testing Checklist

- [ ] ChatKit initializes successfully
- [ ] Session token retrieved from backend
- [ ] Messages sent and received
- [ ] File uploads work
- [ ] Theme switching (light/dark)
- [ ] Persona changes reflected
- [ ] Error overlay shows on failures
- [ ] Retry button works
- [ ] Session refreshes before expiry
- [ ] Works on mobile devices
- [ ] Accessible via keyboard
- [ ] Screen reader announcements

### Unit Testing (Future)

```javascript
// Example test structure
describe('ChatKitClient', () => {
  it('fetches session token on init', async () => {
    // Mock fetch
    // Call initialize
    // Assert token fetched
  });

  it('refreshes session before expiry', async () => {
    // Set state with near-expiry session
    // Call getClientSecret
    // Assert refresh called
  });
});
```

## Support

For issues or questions:
1. Check browser console for errors
2. Review backend logs
3. Check OpenAI ChatKit documentation
4. Contact development team

## License

Internal use only - MyLocalFoodie project
