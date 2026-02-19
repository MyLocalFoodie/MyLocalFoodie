# Auth Google Sign-In Work Plan
**Project:** MyLocalFoodie (Le Repertoire)
**Date:** 2026-02-19
**Addresses:** Findings F01-F16 from PRODUCTION_READINESS_AUTH_REPORT.md

---

## Workstream 1: Google Token Validation (Backend) — F01

### Goal
Create the missing `validate_google_token()` utility so the `/auth/login/google` endpoint can verify Google ID tokens server-side.

### Files Touched
- **NEW:** `app/utils/google_utils.py`

### Approach
1. Create `app/utils/google_utils.py` with `validate_google_token(id_token: str) -> Optional[dict]`
2. Use `google.oauth2.id_token.verify_oauth2_token()` from the already-installed `google-auth` library
3. Verify against Google's public JWKS certificates (cached via `cachetools`)
4. Validate `iss` (accounts.google.com), `aud` (GOOGLE_CLIENT_ID), and `exp`
5. Return user info dict `{email, sub, name, picture, email_verified}` or `None`

### Acceptance Criteria
- `validate_google_token` is importable from `app.utils.google_utils`
- `HAS_GOOGLE_OAUTH` becomes `True` in `bp.py` when Google libs are installed
- `/auth/login/google` returns 200 with valid token (mocked in tests)
- `/auth/login/google` returns 401 with invalid token
- No network calls required for unit tests (mock `verify_oauth2_token`)

### Compatibility Strategy
- New file; no existing code modified
- Graceful import pattern already exists in `bp.py:81-85`

---

## Workstream 2: Frontend Google Sign-In (GIS Migration) — F02, F06

### Goal
Fix the `index.html` template and `google_auth.js` to use Google Identity Services (GIS), replacing the deprecated `gapi.auth2` flow.

### Files Touched
- **EDIT:** `templates/index.html` — add GIS script, update button markup
- **EDIT:** `static/js/auth/google_auth.js` — rewrite for GIS `google.accounts.id` API

### Approach
1. Replace `https://apis.google.com/js/platform.js` with `https://accounts.google.com/gsi/client`
2. Update `google_auth.js` to use `google.accounts.id.initialize()` + `google.accounts.id.prompt()` or render button
3. Handle credential response callback (receives JWT `credential` directly)
4. POST the credential to `/auth/login/google` as `id_token`
5. Keep the existing form-based Google button as a visible trigger
6. Load `google_auth.js` in `index.html` (currently missing)

### Acceptance Criteria
- Google Sign-In button triggers GIS popup/One Tap flow
- ID token is sent to `/auth/login/google` via fetch (JSON)
- Successful auth redirects to dashboard
- Error states show modal
- No deprecated `gapi.auth2` references remain
- Button styling preserved (existing `.google-btn` class)
- CSP nonces applied to loaded scripts

### Compatibility Strategy
- Button appearance and position unchanged
- Backend endpoint contract unchanged
- `onSignIn`/`onSignInError` callbacks removed (GIS uses different pattern)
- Meta tag `google-signin-client_id` kept for any external integrations

---

## Workstream 3: Auth Blueprint Hardening — F03, F04, F07, F10, F13

### Goal
Fix session fixation, remove token-in-URL, use dedicated JWT key, add OAuth state validation.

### Files Touched
- **EDIT:** `app/api/v1/features/auth/bp.py` — session regeneration, state param
- **EDIT:** `app/utils/auth/decorators.py` — remove query param token extraction
- **EDIT:** `app/utils/auth/auth_utils.py` — use JWT_SECRET_KEY, session regeneration

### Approach

**F03 (Session fixation):**
1. In `AuthUtils.initialize_session()`, call `session.clear()` then repopulate
2. This regenerates the session cookie implicitly in Flask

**F04 (Token in URL — with backward-compatible toggle):**
1. Default: query-param token extraction is **disabled** (secure).
2. Add `ALLOW_TOKEN_QUERY_PARAM` config toggle (env var or Flask config).
3. When toggle is `true`, query-param tokens are accepted but emit a `DeprecationWarning` and a `logger.warning`.
4. Document in `SECURITY_COMPAT_DECISIONS.md` and `AUTH_MIGRATION_NOTES.md`.
5. Tests cover both legacy (toggle on) and default (toggle off) behavior.

**F07 (JWT secret key):**
1. In `generate_token()` and `verify_token()`, prefer `JWT_SECRET_KEY` config if present, fall back to `SECRET_KEY`

**F10 (OAuth state):**
1. In `/auth/login/authorized`, generate a `state` token before redirect and validate on callback

**F13 (Unused import):**
1. Remove `from werkzeug.utils import secure_filename` from bp.py

### Acceptance Criteria
- Session ID changes after login (session fixation mitigated)
- Tokens in query strings are rejected
- JWT uses `JWT_SECRET_KEY` when configured
- All existing tests still pass
- No breaking changes to any endpoint

### Compatibility Strategy
- `session["user"]` structure unchanged
- `JWT_SECRET_KEY` is optional (falls back to `SECRET_KEY`)
- Query-param token change is **backward-compatible**: disabled by default for security, but existing clients can set `ALLOW_TOKEN_QUERY_PARAM=true` to re-enable with deprecation warnings
- See `SECURITY_COMPAT_DECISIONS.md` for full decision log

---

## Workstream 4: Test Coverage — F11

### Goal
Add comprehensive tests for Google Sign-In, token refresh, logout, and auth decorators.

### Files Touched
- **EDIT:** `tests/test_auth_login.py` — add Google auth tests
- **NEW:** `tests/test_auth_google.py` — dedicated Google Sign-In tests
- **NEW:** `tests/test_auth_decorators.py` — decorator tests

### Approach
1. Test `/auth/login/google` with mocked `validate_google_token`:
   - Valid token -> 200 + session token
   - Invalid token -> 401
   - Missing token -> 400
   - Google OAuth unavailable -> 503
2. Test `/auth/token/refresh` with and without session
3. Test `/auth/logout` clears session
4. Test `/auth/google-config` returns config
5. Test `require_auth`, `optional_auth`, `require_permission`, `require_role` decorators
6. All tests use mocks/stubs — no external network calls

### Acceptance Criteria
- All new tests pass deterministically
- Tests cover happy path and error paths
- No flaky tests (no timing dependencies, no network)
- `pytest` marker `auth` applied

### Test Plan
- Run: `.venv/bin/python -m pytest tests/test_auth_*.py -v`
- All tests pass with 0 failures

---

## Workstream 5: Dependency & Scope Review — F09

### Goal
Ensure Google OAuth scopes are minimal for authentication. Separate API scopes.

### Files Touched
- **EDIT:** `app/config/auth/google_oauth_config.py` — split scopes
- **EDIT:** `.env.example` — document scope separation

### Approach
1. Define `AUTH_SCOPES = ["openid", "email", "profile"]` (for login)
2. Keep `API_SCOPES` (calendar, gmail, tasks) as separate config for when API access is needed
3. `/auth/google-config` endpoint returns only `AUTH_SCOPES`
4. Document in `.env.example`

### Acceptance Criteria
- Google Sign-In only requests openid/email/profile
- API scopes available separately when needed
- No breaking change (API scopes still accessible for Google API features)

---

## User Action Checklist (Google Console)

The following steps require manual action in the Google Cloud Console and cannot be automated:

- [ ] **Verify OAuth Consent Screen** — Ensure the consent screen is configured with correct app name, support email, and authorized domains
- [ ] **Verify Client ID** — Ensure `GOOGLE_CLIENT_ID` in `.env` matches the OAuth 2.0 Client ID in Google Console
- [ ] **Authorized JavaScript Origins** — Add all domains where the app will run:
  - `http://localhost:5000` (development)
  - `https://your-production-domain.com` (production)
- [ ] **Authorized Redirect URIs** — Add:
  - `http://localhost:5000/auth/google/callback` (development)
  - `https://your-production-domain.com/auth/google/callback` (production)
- [ ] **Verify Client Secret** — Ensure `GOOGLE_CLIENT_SECRET` in `.env` matches the secret in Google Console
- [ ] **Scope Verification** — If using sensitive scopes (calendar, gmail), submit for Google verification
- [ ] **Secret Rotation Policy** — Rotate `GOOGLE_CLIENT_SECRET` every 90 days (recommended)
- [ ] **Environment Variable Mapping:**
  - `GOOGLE_CLIENT_ID` — same across environments (or use separate projects per env)
  - `GOOGLE_CLIENT_SECRET` — unique per environment
  - `GOOGLE_REDIRECT_URI` — must match the environment's domain

---

## Implementation Order

1. Workstream 1 (Backend `google_utils.py`) — unblocks everything
2. Workstream 3 (Auth hardening) — security fixes
3. Workstream 2 (Frontend GIS migration) — makes Google Sign-In functional
4. Workstream 5 (Scope review) — reduces attack surface
5. Workstream 4 (Tests) — verifies everything works

---

## Rollback Strategy

Each change is isolated and can be reverted independently:
- `google_utils.py` — delete file; existing try/except in `bp.py` handles absence
- `google_auth.js` changes — revert file; Google button falls back to form POST (broken but safe)
- `bp.py` hardening — revert individual hunks; each fix is independent
- `decorators.py` token removal — revert to re-add query param support
- Tests — delete test files; no impact on production code
