# Main Routes Module

**Location**: `app/routes/main/`
**Blueprint Name**: `main`
**URL Prefix**: None (root level)
**Auto-Discovery**: ✅ Enabled

---

## Overview

The main routes module provides core application functionality including the landing page, authentication entry point, and system health checks.

## Routes

### 🏠 Landing Page

**Endpoint**: `GET /`
**Function**: `index()`
**Template**: `templates/index.html`
**Authentication**: Not required

**Description**:
Serves the login/authentication landing page. If the user is already authenticated (has an active session), redirects to the dashboard. Otherwise, displays the beautiful "Le Repertoire" login page.

**Features**:
- Payroll ID & password authentication
- Google OAuth integration
- Automatic redirect for authenticated users
- Responsive design with background image
- Form validation and error handling

**Example**:
```bash
# Visit landing page
curl http://localhost:5000/

# If authenticated, redirects to /auth/dashboard
# If not authenticated, renders login page
```

---

### ❤️ Health Check

**Endpoint**: `GET /health`
**Function**: `health()`
**Authentication**: Not required
**Content-Type**: `application/json`

**Description**:
Health check endpoint for monitoring, load balancers, and orchestration systems.

**Response**:
```json
{
  "status": "healthy",
  "service": "MyLocalFoodie",
  "version": "1.0.0"
}
```

**Use Cases**:
- Docker health checks: `HEALTHCHECK CMD curl -f http://localhost:5000/health || exit 1`
- Kubernetes liveness probes
- AWS Application Load Balancer health checks
- Uptime monitoring services (UptimeRobot, Pingdom, etc.)

**Example**:
```bash
curl http://localhost:5000/health
```

---

### 🏓 Ping

**Endpoint**: `GET /ping`
**Function**: `ping()`
**Authentication**: Not required
**Content-Type**: `text/plain`

**Description**:
Minimal overhead ping endpoint for quick availability checks.

**Response**:
```
pong
```

**Use Cases**:
- Quick status verification
- Monitoring scripts
- Network connectivity tests
- Minimal response time checks

**Example**:
```bash
curl http://localhost:5000/ping
# Output: pong
```

---

## Blueprint Registration

This module is **auto-discovered and registered** by `app.registries.routes.routes_registry`.

### Auto-Discovery Pattern

The routes registry scans `app.routes` for modules ending with `_routes.py` and automatically registers them.

**Module**: `app.routes.main.main_routes`
**Pattern**: `*_routes.py` ✅
**Export Method**: `get_blueprint()` function

### Blueprint Metadata

```python
__bpname__ = "main"
__bpprefix__ = None  # Root level routes
__bptag__ = "core"
__bpdescription__ = "Main application routes - landing page and health checks"
__version__ = "1.0.0"
```

---

## File Structure

```
app/routes/main/
├── __init__.py          # Package initialization
├── main_routes.py       # Route definitions (auto-discovered)
└── README.md            # This file
```

---

## Authentication Flow

### Unauthenticated User
```
User visits /
  → Check session
  → No session found
  → Render templates/index.html (login page)
  → User enters credentials
  → POST to /auth/login
  → Session created
  → Redirect to /auth/dashboard
```

### Authenticated User
```
User visits /
  → Check session
  → Session found
  → Redirect to /auth/dashboard (bypass login)
```

---

## Dependencies

- **Flask**: Blueprint and routing
- **Templates**: `templates/index.html`
- **Auth Blueprint**: `/auth/dashboard` (for redirects)
- **Session Management**: Flask session for authentication state

---

## Testing

### Manual Testing

```bash
# Test landing page
curl http://localhost:5000/

# Test health check
curl http://localhost:5000/health

# Test ping
curl http://localhost:5000/ping

# Test authenticated redirect (requires session cookie)
curl -H "Cookie: session=..." http://localhost:5000/
```

### Automated Testing

```python
def test_landing_page_unauthenticated(client):
    """Test landing page for unauthenticated users."""
    response = client.get('/')
    assert response.status_code == 200
    assert b'Le Repertoire' in response.data

def test_landing_page_authenticated(client, auth_session):
    """Test landing page redirects authenticated users."""
    response = client.get('/', follow_redirects=False)
    assert response.status_code == 302
    assert '/auth/dashboard' in response.location

def test_health_check(client):
    """Test health check endpoint."""
    response = client.get('/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'

def test_ping(client):
    """Test ping endpoint."""
    response = client.get('/ping')
    assert response.status_code == 200
    assert response.data == b'pong'
```

---

## Changelog

### Version 1.0.0 (2025-10-29)
- ✅ Initial creation
- ✅ Landing page route with authentication check
- ✅ Health check endpoint
- ✅ Ping endpoint
- ✅ Auto-discovery integration
- ✅ Comprehensive documentation

---

## Related Documentation

- [Routes Registry](../../registries/routes/routes_registry.py) - Auto-discovery system
- [Auth Blueprint](../../api/v1/feature/auth/) - Authentication routes
- [Templates](../../../templates/index.html) - Login page template

---

**Last Updated**: 2025-10-29
**Maintainer**: Development Team
**Status**: ✅ Active - Auto-Discovered & Registered
