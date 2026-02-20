# Navigation Endpoints Test Strategy

**Date:** 2026-02-20
**Test file:** `tests/test_nav_endpoints.py`

---

## Overview

A deterministic, parametric test suite that validates **every endpoint accessible from the navigation menu** renders without server errors. Tests run with the Flask test client (no external services, no network calls).

---

## Test Architecture

### Fixtures

| Fixture | Scope | Purpose |
|---------|-------|---------|
| `app` | module | Creates Flask app via `create_app("testing")` |
| `client` | module | Flask test client (unauthenticated) |

Module scope is used to avoid recreating the app for each test (expensive due to registry auto-discovery).

### Endpoint Categories

| Category | Count | Expected Behavior |
|----------|-------|-------------------|
| Render endpoints | 24 | Return 200 (or 302 redirect to login for auth-gated) |
| Redirect endpoints | 2 | Return 301/302/307/308 to another nav page |
| Root endpoint | 1 | Return 200 or 302 (may be shadowed by another blueprint) |
| Auth endpoints | 2 | Return 302 to login (unauthenticated) or 200 |

### Test Classes

#### `TestNavEndpointsNoServerError`
- **Purpose:** Core regression gate — ensures no nav endpoint returns HTTP 500
- **Method:** `GET` each endpoint with `follow_redirects=False`
- **Assertion:** `status_code != 500` AND `status_code in {200, 301, 302, 401, 403}`
- **Parametric:** Each endpoint is a separate test case for clear failure identification

#### `TestNavEndpointRegistration`
- **Purpose:** Verify all endpoints are registered in Flask's `url_map`
- **Method:** Compare endpoint paths against `app.url_map.iter_rules()`
- **Catches:** Missing blueprint registration, typos in route paths

#### `TestNavEndpointTemplateRendering`
- **Purpose:** Follow redirect chains and verify the final page doesn't 500
- **Method:** `GET` with `follow_redirects=True`
- **Catches:** Redirect targets that themselves fail (e.g., redirect to a page with missing template)

---

## What These Tests Catch

| Failure Class | Detection Method |
|---------------|-----------------|
| `TemplateNotFound` | 500 status code (Flask converts to 500 if no error handler catches it) |
| Missing blueprint registration | Endpoint not in url_map |
| Import errors in route modules | App creation failure |
| Broken redirect chains | Follow-redirect returns 500 |
| Missing static assets in templates | Partial — only if it causes a render error |

---

## Running Tests

```bash
# Run nav endpoint tests only
.venv/bin/python -m pytest tests/test_nav_endpoints.py -v

# Run with detailed output on failures
.venv/bin/python -m pytest tests/test_nav_endpoints.py -v --tb=long

# Run as part of full suite
.venv/bin/python -m pytest tests/ -v
```

---

## Adding New Nav Endpoints

When a new navigation endpoint is added:

1. Add it to the appropriate list in `tests/test_nav_endpoints.py`:
   - `RENDER_ENDPOINTS` for pages that render content
   - `REDIRECT_ENDPOINTS` for pages that redirect
   - `AUTH_ENDPOINTS` for auth-gated endpoints
2. Run the test suite to verify it passes
3. The parametric test will automatically include it in all test classes

---

## CI Integration

The test file is compatible with standard pytest CI pipelines:
- No external service dependencies
- No network calls
- No database fixtures required (nav endpoints don't query DB in unauthenticated state)
- Runs in ~2 seconds
