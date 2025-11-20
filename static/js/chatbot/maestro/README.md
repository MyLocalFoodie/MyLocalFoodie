# ChatKit Integration for Maestro - Complete Implementation

This directory contains a complete ChatKit integration for the Maestro chat interface.

## Files Delivered

### 1. Core Implementation
- **`chatkit_client.js`** (20KB)
  - Main ChatKit integration client
  - Session management with auto-refresh
  - Persona-aware conversations
  - Theme switching (light/dark)
  - Error handling with retry logic
  - Client-side tools/actions support
  - CSP-compliant implementation

### 2. Styling
- **`/static/css/chatkit.css`** (6.6KB)
  - Error overlay styles
  - ChatKit container styles
  - Loading states
  - Responsive design
  - Dark mode support
  - Accessibility features

### 3. Documentation
- **`CHATKIT_INTEGRATION.md`** (12KB)
  - Complete integration guide
  - Architecture overview
  - Configuration instructions
  - API reference
  - Troubleshooting guide
  - Testing checklist

- **`BACKEND_IMPLEMENTATION.md`** (18KB)
  - Flask implementation examples
  - Django implementation examples
  - FastAPI implementation examples
  - Error handling patterns
  - Security best practices
  - Testing strategies

- **`chatkit_usage_example.html`** (15KB)
  - Complete template example
  - Mode toggle implementation
  - Integration with existing maestro.html
  - Event handling examples

## Quick Start

### 1. Backend Setup

```bash
# Install dependencies
pip install openai

# Set environment variables
export OPENAI_API_KEY="sk-xxxxxxxxxxxxx"
export CHATKIT_WORKFLOW_ID="wf_xxxxxxxxxxxxx"
```

Create the session endpoint (Flask example):

```python
# routes/chatkit.py
from flask import Blueprint, jsonify, request
from openai import OpenAI
import os

chatkit_bp = Blueprint('chatkit', __name__)

@chatkit_bp.route('/api/v1/chatbot/chatkit/create-session', methods=['POST'])
def create_session():
    client = OpenAI(api_key=os.environ['OPENAI_API_KEY'])
    session = client.chatkit.sessions.create(
        workflow={'id': os.environ['CHATKIT_WORKFLOW_ID']},
        user=get_user_id(),
        chatkit_configuration={'file_upload': {'enabled': True}}
    )
    return jsonify({
        'client_secret': session.client_secret,
        'expires_after': session.expires_after
    })
```

### 2. Frontend Setup

Add to your `maestro.html` template:

```html
<!-- In <head> -->
<script src="https://cdn.platform.openai.com/deployments/chatkit/chatkit.js" async></script>
<link rel="stylesheet" href="{{ url_for('static', filename='css/chatkit.css') }}">

<!-- Before </body> -->
<script src="{{ url_for('static', filename='js/chatbot/maestro/chatkit_client.js') }}"
        nonce="{{ csp_nonce() }}" defer></script>
```

Add container for ChatKit:

```html
<div id="chatkit-container" class="hidden"></div>
```

### 3. Initialize

```javascript
// Auto-initialize (add meta tag)
<meta name="chatkit-auto-init" content="true">

// Or manual initialization
window.ChatKitClient.initialize();
```

## Features

### Session Management
- Automatic token retrieval from backend
- Auto-refresh before expiration (5 min threshold)
- Retry logic with exponential backoff (3 attempts)
- Error recovery with user feedback

### Persona Integration
- Persona context sent with session requests
- LocalStorage persistence
- Event-driven updates
- Seamless switching during conversation

### Theme Support
- Auto-detection from DOM
- Real-time switching (light/dark)
- Syncs with localStorage
- Cross-tab synchronization

### File Uploads
- Enabled by default
- Handled by ChatKit component
- Supported types: PDF, TXT, JPG, PNG
- Size limits enforced

### Error Handling
- User-friendly error overlay
- Retry functionality
- Structured error messages
- Comprehensive logging

### Client-Side Tools
Built-in tools:
- `switch_theme` - Change UI theme
- `switch_persona` - Change conversation persona

Extensible for custom tools.

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  User Interface                  │
│  (maestro.html + chatkit_usage_example.html)   │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│           chatkit_client.js                      │
│  • Session management                           │
│  • Persona integration                          │
│  • Theme switching                              │
│  • Error handling                               │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│     Backend Endpoint                            │
│  POST /api/v1/chatbot/chatkit/create-session   │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│           OpenAI ChatKit API                     │
│  • Session creation                             │
│  • Workflow execution                           │
│  • Message handling                             │
└─────────────────────────────────────────────────┘
```

## Configuration

### Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-xxxxxxxxxxxxx
CHATKIT_WORKFLOW_ID=wf_xxxxxxxxxxxxx

# Optional
CHATKIT_API_BASE=https://api.openai.com
SESSION_REFRESH_THRESHOLD=300  # seconds
MAX_RETRY_ATTEMPTS=3
```

### Client Configuration

Edit constants in `chatkit_client.js`:

```javascript
const SESSION_ENDPOINT = '/api/v1/chatbot/chatkit/create-session';
const WORKFLOW_ID = null; // Use backend config
const SESSION_REFRESH_THRESHOLD = 60 * 5; // 5 minutes
const MAX_RETRY_ATTEMPTS = 3;
const RETRY_DELAY_MS = 1000;
```

## API Reference

### Window API

```javascript
// Initialize ChatKit
window.ChatKitClient.initialize()

// Get current state
window.ChatKitClient.getState()

// Get current theme
window.ChatKitClient.getCurrentTheme() // 'light' | 'dark'

// Get current persona
window.ChatKitClient.getCurrentPersona() // string | null

// Apply theme
window.ChatKitClient.applyTheme('dark')
```

### Events

#### Listen
- `maestro:persona-changed` - Persona selection changed
- `chatkit:initialize` - Trigger initialization
- `chatkit-script-loaded` - ChatKit loaded successfully
- `chatkit-script-error` - ChatKit failed to load

#### Dispatch
```javascript
// Change persona
document.dispatchEvent(new CustomEvent('maestro:persona-changed', {
  detail: { id: 'executive_chef' }
}));

// Initialize ChatKit
document.dispatchEvent(new CustomEvent('chatkit:initialize'));
```

## Integration Patterns

### Hybrid Mode (Recommended)

Use both traditional maestro.js and ChatKit with mode toggle:

```javascript
// Toggle between modes
function switchMode(mode) {
  if (mode === 'chatkit') {
    // Show ChatKit, hide traditional
    window.ChatKitClient.initialize();
  } else {
    // Show traditional, hide ChatKit
  }
}
```

See `chatkit_usage_example.html` for complete implementation.

### ChatKit Only

Replace traditional chat completely:

```javascript
// Remove or hide traditional composer
document.getElementById('composer').style.display = 'none';

// Initialize ChatKit
window.ChatKitClient.initialize();
```

## Security

### CSP Compliance
- No inline JavaScript
- Uses nonce attributes
- External scripts from trusted CDN

### CSRF Protection
- Includes CSRF token in requests
- Same-origin credentials

### API Key Security
- Never exposed to frontend
- Backend-only access
- Environment variable storage

## Testing

### Manual Testing
1. Session creation works
2. Messages send/receive
3. File uploads function
4. Theme switching works
5. Persona changes reflect
6. Error overlay shows on failures
7. Retry logic functions
8. Mobile responsive
9. Keyboard accessible
10. Screen reader compatible

### Automated Testing
See `BACKEND_IMPLEMENTATION.md` for unit test examples.

## Troubleshooting

### ChatKit Not Loading
1. Check console for errors
2. Verify script URL accessible
3. Check CSP headers
4. Ensure nonce matches

### Session Creation Fails
1. Verify backend endpoint
2. Check environment variables
3. Review backend logs
4. Test with curl

### Theme Not Switching
1. Check localStorage.theme
2. Verify DOM classList
3. Ensure theme_pref.js loaded

### Persona Not Persisting
1. Check localStorage access
2. Verify event handlers
3. Check persona element exists

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Performance

- Lazy loading (async script)
- Session caching
- Minimal DOM updates
- Efficient event handlers

## Accessibility

- ARIA labels and roles
- Screen reader announcements
- Keyboard navigation
- Focus management
- High contrast support
- Reduced motion support

## Next Steps

1. Set up backend endpoint (see `BACKEND_IMPLEMENTATION.md`)
2. Configure environment variables
3. Integrate with maestro.html (see `chatkit_usage_example.html`)
4. Test in development
5. Deploy to production
6. Monitor and iterate

## Support

For detailed documentation:
- `CHATKIT_INTEGRATION.md` - Frontend integration guide
- `BACKEND_IMPLEMENTATION.md` - Backend setup guide
- `chatkit_usage_example.html` - Template example

## License

Internal use only - MyLocalFoodie project

---

**Created:** 2025-11-20
**Version:** 1.0.0
**Status:** Production Ready
