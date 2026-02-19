# PR Summary: Auth Gate Production Readiness + Google Sign-In Hardening

---

## Summary
- Fix non-functional Google Sign-In by creating server-side token validation and migrating frontend to Google Identity Services (GIS)
- Harden authentication security: session fixation prevention, JWT key separation, query-param token deprecation with backward-compatible toggle
- Add 36 deterministic auth tests covering all auth endpoints, decorators, and Google token validation

## Why
The authentication gate had critical issues blocking production deployment:
1. Google Sign-In was **completely broken** — the backend token validation module did not exist (`app/utils/google_utils.py` was missing), and the frontend never loaded the Google Sign-In JavaScript
2. The frontend used the **deprecated `gapi.auth2`** library (shut down by Google in March 2023)
3. Session fixation vulnerability allowed potential session hijacking
4. JWT tokens were accepted via URL query parameters, leaking through Referer headers and server logs

## What Changed

### Backend
| File | Change |
|------|--------|
| `app/utils/google_utils.py` **(NEW)** | Google ID token validation using `google.oauth2.id_token.verify_oauth2_token` with issuer/audience/email verification |
| `app/utils/auth/auth_utils.py` | Added `_jwt_signing_key()` (prefers `JWT_SECRET_KEY`, falls back to `SECRET_KEY`); `session.clear()` before repopulate in `initialize_session()` |
| `app/utils/auth/decorators.py` | Query-param token disabled by default with `ALLOW_TOKEN_QUERY_PARAM` toggle; deprecation warnings when enabled |
| `app/api/v1/features/auth/bp.py` | Removed unused `secure_filename` import; `/auth/google-config` returns auth-only scopes |
| `app/config/auth/google_oauth_config.py` | Split scopes into `GOOGLE_AUTH_SCOPES` (sign-in) and `GOOGLE_API_SCOPES` (calendar/gmail); `GOOGLE_SCOPES` preserved as combined |

### Frontend
| File | Change |
|------|--------|
| `static/js/auth/google_auth.js` | Complete rewrite: migrated from deprecated `gapi.auth2` to Google Identity Services (`google.accounts.id`) |
| `templates/index.html` | Google button changed from form POST to JS-driven button; GIS library loaded; `google_auth.js` included; error modal added |

### Security
| Fix | Impact |
|-----|--------|
| Session fixation prevention | `session.clear()` before repopulate on login |
| Query-param token deprecation | Disabled by default with opt-in toggle (`ALLOW_TOKEN_QUERY_PARAM`) |
| JWT key separation | Prefers `JWT_SECRET_KEY` when configured (defense in depth) |
| Scope minimization | Sign-in only requests `openid`, `email`, `profile` |

### Tests
| File | Tests | Coverage |
|------|-------|----------|
| `tests/test_auth_google.py` **(NEW)** | 10 | Google login, config, logout, token refresh |
| `tests/test_auth_decorators.py` **(NEW)** | 15 | All decorators, query-param toggle (both modes) |
| `tests/test_google_utils.py` **(NEW)** | 7 | Token validation (valid, invalid, wrong issuer, unverified email) |
| `tests/test_auth_login.py` | 4 | Existing password login tests (unchanged, still pass) |

### Documentation
| File | Purpose |
|------|---------|
| `PRODUCTION_READINESS_AUTH_REPORT.md` | 16-finding assessment with severity, evidence, and recommendations |
| `AUTH_GOOGLE_SIGNIN_WORK_PLAN.md` | 5-workstream implementation plan |
| `AUTH_VERIFICATION_REPORT.md` | Test results and rollback instructions |
| `SECURITY_COMPAT_DECISIONS.md` | Decision log for security/compatibility trade-offs |
| `AUTH_MIGRATION_NOTES.md` | Client migration guide for deprecated behaviors |
| `PR_SUMMARY.md` | This file |

---

## Backwards Compatibility

### Preserved (No Changes)
- All `/auth/*` route URLs, methods, and status codes
- JSON response format: `{"success": bool, "message": str, "token": str, "redirect_url": str}`
- `session["user"]` dict keys: `payroll_id`, `email_work`, `role`, `business_id`, `venue_id`, `work_area_id`, `venue_name`, `first_name`, `preferred_name`, `permissions`
- JWT payload claims: `payroll_id`, `email`, `role`, `business_id`, `venue_id`, `work_area_id`, `iat`, `exp`
- All existing environment variables (no new required vars; new vars have safe defaults)
- Import paths: `from app.utils.auth.auth_utils import AuthUtils, AuthError`
- Decorator behavior: `@require_auth`, `@optional_auth`, `@require_permission`, `@require_role`, `@require_any_role`
- CSRF token availability in templates

### Toggles / Deprecations
| Toggle | Default | Legacy | Docs |
|--------|---------|--------|------|
| `ALLOW_TOKEN_QUERY_PARAM` | `false` (secure) | `true` (re-enables `?token=` with warnings) | `SECURITY_COMPAT_DECISIONS.md`, `AUTH_MIGRATION_NOTES.md` |

### Security Exceptions
None. All security changes either have backward-compatible toggles or are purely additive.

---

## Security Notes

### Improved
- Google Sign-In now validates tokens server-side (issuer, audience, expiry, email_verified)
- Session fixation mitigated (session cleared before repopulate on login)
- Query-param tokens disabled by default (leak prevention)
- JWT signing key can be separated from Flask session key
- OAuth scopes minimized for sign-in flow

### Remaining Risks (Documented, Not Addressed)
- **F05:** Rate limiting stored in client-side session (bypassable). Requires Redis/MongoDB integration.
- **F10:** Server-side OAuth callback missing `state` parameter validation. Secondary flow; primary Google Sign-In uses client-side GIS.
- **F15:** No server-side account lockout after repeated failed attempts. Requires database schema changes.

---

## How Tested

```bash
# All auth tests (36 tests)
.venv/bin/python -m pytest tests/test_auth_login.py tests/test_auth_google.py \
  tests/test_auth_decorators.py tests/test_google_utils.py -v --tb=short

# Result: 36 passed in <1s
```

All tests are deterministic with no external network calls. Google token validation is mocked.

---

## Deployment / Rollout Notes

### Environment Variables
No new **required** environment variables. Optional additions:

| Variable | Default | Purpose |
|----------|---------|---------|
| `ALLOW_TOKEN_QUERY_PARAM` | `false` | Re-enable deprecated query-param token support |
| `JWT_SECRET_KEY` | (uses `SECRET_KEY`) | Separate JWT signing key for defense in depth |

### Google Cloud Console Checklist
- [ ] Verify `GOOGLE_CLIENT_ID` matches OAuth 2.0 Client ID
- [ ] Add authorized JavaScript origins for all environments
- [ ] Verify OAuth consent screen configuration
- [ ] If using sensitive scopes (calendar, gmail), submit for Google verification

### Rollback
Each change can be independently reverted. See `AUTH_VERIFICATION_REPORT.md` for specific rollback commands.

---

## Migration Notes
A backward-compatible toggle exists for query-param token deprecation. See `AUTH_MIGRATION_NOTES.md` for client migration instructions.

---

## Reviewer Checklist

- [ ] `app/utils/google_utils.py` — Verify token validation checks issuer, audience, email_verified
- [ ] `app/utils/auth/decorators.py` — Verify `ALLOW_TOKEN_QUERY_PARAM` toggle works correctly (default off, opt-in on with warnings)
- [ ] `app/utils/auth/auth_utils.py` — Verify `session.clear()` is called before repopulate; verify `_jwt_signing_key()` prefers `JWT_SECRET_KEY`
- [ ] `templates/index.html` — Verify Google button is JS-driven (not form POST); GIS library loaded with CSP nonce
- [ ] `static/js/auth/google_auth.js` — Verify no `gapi.auth2` references remain; uses `google.accounts.id`
- [ ] `tests/test_auth_decorators.py` — Verify both toggle-on and toggle-off tests pass
- [ ] `tests/test_google_utils.py` — Verify all mock paths (valid, invalid, wrong issuer, unverified email, missing email)
- [ ] `SECURITY_COMPAT_DECISIONS.md` — Verify deprecation timeline and toggle documentation
- [ ] No secrets in code or logs (no tokens, client secrets, `.env` contents printed)
- [ ] All 36 tests pass: `.venv/bin/python -m pytest tests/test_auth_*.py tests/test_google_utils.py -v`
