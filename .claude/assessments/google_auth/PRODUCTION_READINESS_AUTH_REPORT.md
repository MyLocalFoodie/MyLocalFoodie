# Production Readiness Assessment: Authentication Gate
**Project:** MyLocalFoodie (Le Repertoire)
**Date:** 2026-02-19
**Version:** 1.2
**Scope:** All authentication gate code, Google Sign-In, session management, JWT, RBAC

---

## Discovery Notes

### Stack
- **Backend:** Flask (Python 3.11), Flask-WTF (CSRF), PyJWT (HS256 JWTs), bcrypt (password hashing)
- **Auth libraries:** `google-auth`, `google-auth-oauthlib`, `google-auth-httplib2` (server-side Google token validation)
- **Frontend:** Vanilla JS, Tailwind CSS, Font Awesome, Jinja2 templates
- **Database:** MongoDB (PyMongo + MongoEngine), Redis (caching/sessions)
- **Test framework:** pytest with pytest-flask, mongomock
- **Deployment model:** Flask app factory pattern, env-driven config, CSP nonce-based security headers

### Key Auth Files
| File | Role |
|------|------|
| `app/api/v1/features/auth/bp.py` | Auth blueprint (login, Google login, logout, token refresh, OAuth callback) |
| `app/utils/auth/auth_utils.py` | Core auth utilities (JWT generate/verify, session init, password check, user lookup) |
| `app/utils/auth/decorators.py` | Route protection decorators (require_auth, require_role, etc.) |
| `app/utils/google_utils.py` | Google ID token server-side validation |
| `app/config/auth/google_oauth_config.py` | Google OAuth config (client ID, scopes, endpoints) |
| `app/config/base_config.py` | Session/cookie config, CSRF, env-specific settings |
| `static/js/auth/auth.js` | Frontend login form handler |
| `static/js/auth/google_auth.js` | Frontend Google Sign-In (GIS) integration |
| `templates/index.html` | Login page template |
| `app/utils/security/csp_utils.py` | CSP manager with nonce injection and Google auth sources |

---

## KB Guidance Applied

- **Context discipline** — All changes scoped to auth/Google files only; no sweeping reformats. Diffs kept minimal and reversible per `context-manager.md` principles.
- **Single responsibility / composability** — `google_utils.py` created as a standalone utility with no coupling to the auth blueprint, per `architecture.md` SRP patterns.
- **Security-first defaults with opt-in legacy** — Query-param token removal implemented with a backward-compatible toggle (`ALLOW_TOKEN_QUERY_PARAM`) and deprecation warnings, per `prompt-engineer.md` safety guardrail patterns.
- **Deterministic tests, no network** — All Google Sign-In tests mock `verify_oauth2_token`; no external calls, per testing best practices in `plugins.md`.
- **Sensitive file exclusion** — `.env`, credentials, and token files excluded from any operations, per `claude-code-setings.md` guidance.
- **Reviewer-friendly artifacts** — All reports use evidence-based findings with file:line citations, per `docs-architect.md` formatting standards.

---

## Executive Summary

The MyLocalFoodie authentication gate has a solid foundation: bcrypt password hashing, JWT session tokens, CSRF protection (Flask-WTF), RBAC with permission decorators, and environment-driven secrets. However, **Google Sign-In is non-functional** due to a missing `validate_google_token` utility, and the login template does not load the required JavaScript for client-side Google auth. Several medium-severity security gaps (session fixation, bypassable rate limiting, token in query params) must be addressed before production deployment.

**Production readiness: NOT READY** until P0/P1 items are resolved.

---

## Findings Table

| ID | Severity | Area | Evidence | Risk | Recommendation | Effort |
|----|----------|------|----------|------|----------------|--------|
| F01 | **P0** | Google Auth | `app/utils/google_utils.py` does not exist; `bp.py:81-85` catches ImportError and sets `HAS_GOOGLE_OAUTH=False` | Google Sign-In always returns 503. Feature is completely broken. | Create `app/utils/google_utils.py` with `validate_google_token()` using `google.oauth2.id_token.verify_oauth2_token` | Medium |
| F02 | **P0** | Frontend | `templates/index.html:270-282` — Google button is a `<form method="post">` but `bp.py:329` expects JSON `id_token`. No JS loaded to intercept. `google_auth.js` is not included in `index.html`. | Google Sign-In button submits a form POST without an ID token, always returns 400. | Either load `google_auth.js` + Google Identity Services JS, or use server-side redirect flow. | Medium |
| F03 | **P1** | Security | `bp.py:164` — `AuthUtils.initialize_session()` does not regenerate the session ID after login. `auth_utils.py:346-381` | Session fixation attack: pre-auth session ID persists post-auth, allowing session hijacking. | Call `session.regenerate()` or `session.clear()` + re-populate after successful authentication. | Small |
| F04 | **P1** | Security | `decorators.py:107` — `token = request.args.get('token', '')` allows JWT in URL query string. | Tokens in URLs leak via Referer headers, browser history, server logs, and proxies. | Disable by default; add `ALLOW_TOKEN_QUERY_PARAM` toggle for legacy compat with deprecation warnings. See `SECURITY_COMPAT_DECISIONS.md`. | Small |
| F05 | **P1** | Security | `auth_utils.py:396-427` — Rate limiting stored in Flask session (client-side cookie). | Attacker can bypass rate limiting by clearing cookies or using incognito. | Move rate limiting to server-side storage (Redis or MongoDB) keyed by IP + user_id. | Medium |
| F06 | **P1** | Security | `google_auth.js:1-283` — Uses deprecated `gapi.auth2` library. Google shut down the legacy Sign-In platform (platform.js) in March 2023. | Google Sign-In may fail silently or be blocked by Google. Modern browsers may not load the deprecated library. | Migrate to Google Identity Services (GIS) `accounts.google.com/gsi/client`. | Medium |
| F07 | **P2** | Security | `auth_utils.py:255` — JWT signed with `SECRET_KEY` (Flask session secret). `.env.example:66` defines separate `JWT_SECRET_KEY` but it is never used. | Compromise of Flask session secret also compromises JWT signing. Separate keys provide defense in depth. | Use `JWT_SECRET_KEY` if configured, falling back to `SECRET_KEY`. | Small |
| F08 | **P2** | Security | `base_config.py:145-147` — Production config sets `SESSION_COOKIE_SECURE=True`, `HTTPONLY=True`, `SAMESITE=Lax`. Dev config overrides `SECURE=False`. `.env.example:144` shows `SESSION_COOKIE_SECURE=False`. | Correct for production, but `.env.example` should document production values prominently. | Ensure `.env.example` has clear production vs dev comments for cookie security. | Small |
| F09 | **P2** | OAuth | `google_oauth_config.py:38-45` — Scopes include `calendar`, `gmail.readonly`, `tasks`. These are broad for authentication purposes. | Requesting excessive OAuth scopes may cause Google to display a more intimidating consent screen and may trigger additional review requirements. | Separate auth scopes (openid, email, profile) from API scopes. Request API scopes only when needed. | Small |
| F10 | **P2** | Security | `bp.py:289-320` — Server-side OAuth callback (`/auth/login/authorized`) does not validate `state` parameter for CSRF protection. | OAuth CSRF: an attacker could initiate an OAuth flow and trick a victim into completing it, linking the attacker's Google account to the victim's session. | Generate and validate a cryptographic `state` parameter in the OAuth flow. | Medium |
| F11 | **P2** | Testing | `tests/test_auth_login.py` — Only 4 tests covering username/password login. No tests for Google Sign-In, token refresh, logout, decorators, or RBAC. | Insufficient test coverage for critical auth paths. Regressions may go undetected. | Add tests for: Google login (mock), token refresh, logout, decorators, error paths. | Medium |
| F12 | **P2** | Reliability | `auth_utils.py:54` — Google OAuth import path uses `config.google_oauth_config` (no `app.` prefix), differs from `bp.py:89` which uses `app.config.auth.google_oauth_config`. | Import may fail depending on Python path configuration, causing `HAS_GOOGLE_OAUTH=False` silently. | Normalize all import paths to use the `app.config.auth.google_oauth_config` form. | Small |
| F13 | **P2** | Maintainability | `bp.py:44` — `from werkzeug.utils import secure_filename` imported but never used. | Dead import; minor lint issue. | Remove unused import. | Trivial |
| F14 | **P3** | Observability | Auth blueprint has `logger.error/warning` calls but no structured logging format. No correlation IDs. | Harder to trace auth issues in production log aggregation systems. | Consider structured JSON logging with request correlation IDs. | Medium |
| F15 | **P3** | Security | No account lockout after repeated failed attempts (only session-scoped rate limiting). `auth_utils.py:396-427` | Persistent brute-force attacks across sessions are not mitigated. | Implement server-side account lockout (e.g., lock after N failures within window, stored in MongoDB). | Medium |
| F16 | **P3** | DX | `google_auth.js` has duplicate `closeModal` function also defined in `auth.js:21`. | Potential conflicts if both scripts loaded on same page. | Deduplicate or namespace the utility functions. | Trivial |

---

## Must-Fix Before Production (P0/P1)

1. **F01** — Create `app/utils/google_utils.py` with `validate_google_token()` function
2. **F02** — Fix `index.html` to properly integrate Google Sign-In (load JS, handle token exchange)
3. **F03** — Add session regeneration after successful login to prevent session fixation
4. **F04** — Remove JWT token acceptance from URL query parameters
5. **F05** — Move rate limiting to server-side storage (or at minimum, document the limitation)
6. **F06** — Migrate frontend from deprecated `gapi.auth2` to Google Identity Services

---

## Should-Fix (P2)

7. **F07** — Use dedicated `JWT_SECRET_KEY` for JWT signing
8. **F09** — Separate auth scopes from API scopes in Google OAuth
9. **F10** — Add `state` parameter validation to server-side OAuth callback
10. **F11** — Expand test coverage for all auth endpoints and decorators
11. **F12** — Normalize Google OAuth config import paths
12. **F13** — Remove unused `secure_filename` import

---

## Nice-to-Have (P3)

13. **F14** — Structured logging for auth events
14. **F15** — Server-side account lockout mechanism
15. **F16** — Deduplicate utility functions across JS files

---

## Backwards Compatibility Section

The following must NOT change to preserve backwards compatibility:

1. **Route URLs** — All `/auth/*` routes must remain at the same paths
2. **JSON response format** — `{"success": bool, "message": str, "token": str, "redirect_url": str}` contract must be preserved
3. **Session structure** — `session["user"]` dict keys must remain identical
4. **JWT payload claims** — `payroll_id`, `email`, `role`, `business_id`, `venue_id`, `work_area_id`, `iat`, `exp` must remain
5. **Template variables** — `index.html` must still render with the same Jinja2 context
6. **Environment variables** — All existing env vars must continue to work; new ones must be optional with defaults
7. **Import paths** — `from app.utils.auth.auth_utils import AuthUtils, AuthError` must continue to work
8. **Decorator behavior** — `@require_auth`, `@optional_auth`, `@require_permission`, `@require_role`, `@require_any_role` must maintain existing behavior
9. **Registry exports** — `get_registry_exports()` must return the same keys
10. **CSRF token** — `csrf_token()` must remain available in templates
