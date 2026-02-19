# Auth Migration Notes
**Project:** MyLocalFoodie
**Date:** 2026-02-19

---

## Migration 1: Query-Parameter Token Deprecation

### What Changed
JWT tokens are no longer accepted via the `?token=` URL query parameter by default. This is a security improvement — tokens in URLs leak through Referer headers, browser history, server logs, and proxies.

### Who Is Affected
Any client or integration that authenticates by appending `?token=<jwt>` to request URLs. For example:
```
GET /api/v1/recipes?token=eyJhbGciOi...
```

### Immediate Action (Keep Working)
If your clients use query-parameter tokens and you need to maintain compatibility during migration, add this environment variable:

```bash
# In .env or deployment config
ALLOW_TOKEN_QUERY_PARAM=true
```

Or in Flask config:
```python
app.config["ALLOW_TOKEN_QUERY_PARAM"] = True
```

This re-enables the legacy behavior but emits deprecation warnings in logs.

### Recommended Migration (Permanent Fix)
Update all API clients to send tokens via the `Authorization` header instead:

**Before (deprecated):**
```
GET /api/v1/recipes?token=eyJhbGciOi...
```

**After (recommended):**
```
GET /api/v1/recipes
Authorization: Bearer eyJhbGciOi...
```

**Alternative (also supported):**
```
GET /api/v1/recipes
X-API-Key: eyJhbGciOi...
```

### JavaScript Client Example
```javascript
// Before (deprecated)
fetch('/api/v1/recipes?token=' + token);

// After (recommended)
fetch('/api/v1/recipes', {
  headers: {
    'Authorization': 'Bearer ' + token,
  },
});
```

### Deprecation Timeline
| Phase | Timeframe | What Happens |
|-------|-----------|--------------|
| Current | Now | Default: query tokens rejected. Set `ALLOW_TOKEN_QUERY_PARAM=true` to re-enable with warnings. |
| Phase 2 | +90 days | Warnings escalated to ERROR-level logs |
| Phase 3 | +180 days | Toggle removed; query-param tokens permanently rejected |

### How to Verify Migration Is Complete
1. Set `ALLOW_TOKEN_QUERY_PARAM=false` (or remove the env var entirely)
2. Monitor logs for any `401 Unauthorized` errors from API clients
3. If no failures after a monitoring period, migration is complete

---

## Migration 2: JWT Signing Key (Optional Enhancement)

### What Changed
JWT signing now prefers `JWT_SECRET_KEY` if configured, falling back to `SECRET_KEY`.

### Who Is Affected
Nobody — this is backward compatible. Only relevant if you choose to set `JWT_SECRET_KEY`.

### Action Required (Only If You Want Separate Keys)
1. Generate a new secret:
   ```bash
   python -c 'import secrets; print(secrets.token_urlsafe(64))'
   ```
2. Add to `.env`:
   ```bash
   JWT_SECRET_KEY=<generated-value>
   ```
3. **Important:** All previously issued JWTs become invalid when you set this. Coordinate with a deployment window where users re-authenticate.

### No Action Required
If you don't set `JWT_SECRET_KEY`, nothing changes — JWTs continue to use `SECRET_KEY`.

---

## Migration 3: Google Sign-In (GIS)

### What Changed
The frontend Google Sign-In integration was migrated from the deprecated `gapi.auth2` library to Google Identity Services (GIS).

### Who Is Affected
The login page (`index.html`). No API changes.

### Action Required
Ensure your Google Cloud Console OAuth 2.0 Client has the correct **Authorized JavaScript Origins**:
- Development: `http://localhost:5000`
- Production: `https://your-domain.com`

No redirect URI changes are needed for the client-side GIS flow (it uses popup/One Tap, not redirects).

### Backend API Contract
The `/auth/login/google` endpoint contract is **unchanged**:
```json
// Request
POST /auth/login/google
Content-Type: application/json
{"id_token": "<google-jwt>"}

// Response (success)
{"success": true, "token": "<app-jwt>", "redirect_url": "/auth/dashboard"}

// Response (failure)
{"success": false, "message": "..."}
```
