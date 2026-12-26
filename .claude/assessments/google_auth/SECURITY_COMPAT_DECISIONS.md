# Security Compatibility Decisions Log
**Project:** MyLocalFoodie
**Date:** 2026-02-19
**Scope:** Authentication gate production readiness changes

---

## Decision 1: Query-Parameter JWT Token Deprecation

### Decision
Disable JWT token acceptance via URL query parameters (`?token=...`) by default, with an opt-in backward-compatible toggle for legacy clients.

### Finding Reference
F04 in `PRODUCTION_READINESS_AUTH_REPORT.md`

### Security Risk
Tokens passed in URLs leak via:
- HTTP `Referer` headers sent to third-party resources
- Browser history (persisted on disk, synced across devices)
- Server access logs (including reverse proxies, CDNs, load balancers)
- Proxy logs and network monitoring tools
- Browser extensions with URL access

**OWASP Classification:** Sensitive Data Exposure (A02:2021)

### Impacted Clients
Any client or integration that authenticates API calls by appending `?token=<jwt>` to request URLs instead of using the `Authorization: Bearer <token>` header or `X-API-Key` header.

### Default Behavior
**Secure (new default):** Query-parameter tokens are **rejected**. Only `Authorization: Bearer` and `X-API-Key` headers are accepted.

### Toggle

| Setting | Value | Effect |
|---------|-------|--------|
| `ALLOW_TOKEN_QUERY_PARAM` | `false` (default) | Query-param tokens rejected; only headers accepted |
| `ALLOW_TOKEN_QUERY_PARAM` | `true` | Query-param tokens accepted with deprecation warning |

**Configuration methods (resolution order):**
1. Flask app config: `app.config["ALLOW_TOKEN_QUERY_PARAM"] = True`
2. Environment variable: `ALLOW_TOKEN_QUERY_PARAM=true`
3. Module default: `False`

### Behavior When Toggle is Enabled
- Token is extracted from `?token=` query parameter
- A `DeprecationWarning` is emitted via Python's `warnings` module
- A `logger.warning` is logged with the request path (no token value)
- Authentication proceeds normally

### Implementation

| File | Lines | Change |
|------|-------|--------|
| `app/utils/auth/decorators.py` | 57-70 | Added `_ALLOW_TOKEN_QUERY_PARAM_DEFAULT` constant and docstring |
| `app/utils/auth/decorators.py` | 100-120 | Added `_is_query_param_token_allowed()` function |
| `app/utils/auth/decorators.py` | 140-165 | Updated `_get_token_from_request()` with conditional legacy path |

### Tests

| Test | File | Behavior Verified |
|------|------|-------------------|
| `test_query_param_token_not_accepted_by_default` | `tests/test_auth_decorators.py` | Default: query tokens rejected (401) |
| `test_query_param_token_accepted_when_toggle_enabled` | `tests/test_auth_decorators.py` | Toggle=true: tokens accepted + DeprecationWarning emitted |
| `test_query_param_token_rejected_when_toggle_disabled` | `tests/test_auth_decorators.py` | Toggle=false: tokens rejected (401) |

### Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Clients break when upgrading | Toggle allows immediate re-enablement (`ALLOW_TOKEN_QUERY_PARAM=true`) |
| Toggle left enabled permanently | Deprecation warnings in logs; toggle will be removed in future release |
| Token leakage while toggle is enabled | Warning logged for every query-param token use; monitoring can alert |

### Deprecation Timeline

| Phase | Action | Target |
|-------|--------|--------|
| **Now** | Toggle available; default is secure (off) | Deployed |
| **+30 days** | Notify all known API consumers to migrate to Authorization header | Manual |
| **+90 days** | Change toggle to emit ERROR-level log (not just WARNING) | Code change |
| **+180 days** | Remove toggle entirely; query-param tokens permanently rejected | Code change |

### Migration Path
See `AUTH_MIGRATION_NOTES.md` for client migration instructions.

---

## Decision 2: JWT Signing Key Separation

### Decision
Prefer `JWT_SECRET_KEY` for JWT signing/verification, falling back to `SECRET_KEY` if `JWT_SECRET_KEY` is not configured.

### Security Risk
Using the same key for Flask session signing and JWT signing means compromise of either exposes both. Defense in depth recommends separate keys.

### Default Behavior
**Backward compatible:** If `JWT_SECRET_KEY` is not set, behavior is identical to before (uses `SECRET_KEY`). No client impact.

### Toggle
No toggle needed — this is purely additive. Set `JWT_SECRET_KEY` in environment to activate.

### Impacted Clients
None. Existing JWTs signed with `SECRET_KEY` remain valid as long as `JWT_SECRET_KEY` is not set.

**Note:** If you set `JWT_SECRET_KEY`, all previously issued JWTs (signed with `SECRET_KEY`) become invalid. Coordinate token rotation with deployment.

---

## Decision 3: Session Clear on Login (Fixation Prevention)

### Decision
Call `session.clear()` before repopulating session data in `AuthUtils.initialize_session()`.

### Security Risk
Without session clearing, a pre-authentication session ID persists after login, enabling session fixation attacks.

### Default Behavior
Session is always cleared before repopulating. No toggle.

### Impacted Clients
Any client that stores custom data in the Flask session **before** authentication and expects it to survive login. This is uncommon and generally an anti-pattern.

### Toggle
None. This is a security-critical fix with no safe legacy mode.
