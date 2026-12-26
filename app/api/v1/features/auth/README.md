```markdown
# 🧩 Authentication Feature Module (`app/api/v1/feature/auth`)

This module implements **secure authentication and authorization** for the Le Repertoire / MyCookBook platform.  
It unifies **local login**, **Google OAuth**, and **session management** into a single, production-grade Flask blueprint.

---

## 📂 Directory Structure

```

app/
└── api/
    └── v1/
       └── feature/
             └── auth/
                 ├── bp.py                   # Core authentication blueprint (primary routes)
                 ├── **init**.py             # Exports get_blueprint() for registry auto-discovery
                 └── README.md               # Module overview and usage documentation

````

---

## ⚙️ Blueprint Overview

| Route | Method(s) | Description |
|-------|------------|-------------|
| `/auth/` | `GET` | Renders the login page (`index.html`) |
| `/auth/login` | `GET, POST` | Handles standard username/password authentication |
| `/auth/login/google` | `POST` | Accepts **Google ID Tokens** from `google_auth.js` for OAuth login |
| `/auth/google-config` | `GET` | Returns `client_id` + `scopes` for dynamic Google Sign-In configuration |
| `/auth/login/authorized` | `GET` | (Optional) Server-side OAuth redirect callback |
| `/auth/dashboard` | `GET` | Post-login landing page |
| `/auth/logout` | `GET` | Ends session and safely redirects to `/auth/` |
| `/auth/token/refresh` | `POST` | Issues new JWT session tokens |

> ✅ All routes automatically register through the **Blueprint Registry** via `get_blueprint()`.

---

## 🔐 Authentication Flow

### **Local Login**
1. User submits login form → `/auth/login` (`POST`)
2. `AuthUtils.authenticate_user()` verifies credentials
3. Session initialized (`session['user']`)
4. JWT created via `AuthUtils.create_session_token()`
5. Redirects to `/auth/dashboard`

### **Google OAuth (Client-side)**
1. Frontend loads **Google Identity Services (GIS)** via `static/js/auth/google_auth.js`
2. Retrieves config from `/auth/google-config`
3. Initializes `google.accounts.id` and prompts user for sign-in
4. Obtains `credential` (ID token) and sends it to `/auth/login/google`
5. Backend validates token via `app.utils.google_utils.validate_google_token()`
6. Session initialized and user redirected to `/auth/dashboard`

> ✅ **Production Ready**: Uses modern GIS library and secure server-side token validation.

---

## 🛡️ CSRF Protection (Updated 2025-10-29)

All authentication POST routes are now protected against Cross-Site Request Forgery (CSRF) attacks using **Flask-WTF**.

### Implementation Details

**Backend Configuration:**
- `CSRFProtect` initialized in `app/__init__.py` (line 110-120)
- Enabled globally via `base_config.py`: `WTF_CSRF_ENABLED = True`
- Configuration settings:
  ```python
  WTF_CSRF_ENABLED = True
  WTF_CSRF_TIME_LIMIT = None  # Session-based
  WTF_CSRF_SSL_STRICT = True  # HTTPS enforcement (production)
  WTF_CSRF_CHECK_DEFAULT = True  # Auto-check all POST/PUT/DELETE
  ```

**Frontend Integration:**
- Meta tag added to `templates/index.html` (line 20):
  ```html
  <meta name="csrf-token" content="{{ csrf_token() }}" />
  ```
- CSRF tokens included in all forms:
  ```html
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}" />
  ```
- JavaScript (`static/js/auth/auth.js`) automatically reads token from meta tag
- Token sent in `X-CSRFToken` header for AJAX requests

**Protected Routes:**
- `/auth/login` (POST)
- `/auth/login/google` (POST)
- `/auth/token/refresh` (POST)
- All other POST/PUT/DELETE routes (automatic)

**Development vs Production:**
- **Development**: `WTF_CSRF_SSL_STRICT = False` (allows HTTP testing)
- **Production**: `WTF_CSRF_SSL_STRICT = True` (enforces HTTPS)

### Testing CSRF Protection

```bash
# Valid request with CSRF token
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -H "X-CSRFToken: your-token-here" \
  -d "user_id=DK-308020&password=test&csrf_token=your-token-here"

# Invalid request (should return 400 Bad Request)
curl -X POST http://localhost:5000/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "user_id=DK-308020&password=test"
```

### Error Handling

If CSRF validation fails:
- **Browser**: Returns 400 Bad Request with error message
- **JSON API**: Returns `{"error": "CSRF token missing or invalid"}`
- Logged to application error logs

---

## 🧠 Supporting Configuration

### `app/config/auth/google_oauth_config.py`

Centralized configuration for Google OAuth:
```python
GOOGLE_CLIENT_ID       = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET    = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI     = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:5000/auth/google/callback")
GOOGLE_SCOPES           = ["openid", "email", "profile", "https://www.googleapis.com/auth/calendar"]
````

> This file is imported by the blueprint for consistent OAuth settings.

### `.env` (Example)

```env
# Google OAuth
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:5000/auth/google/callback
GOOGLE_TOKEN_EXPIRY_SECONDS=28800
```

---

## 🧩 Integration Points

* **Frontend JS:** `static/js/auth/google_auth.js` handles Google Sign-In flow and error states.
* **CSP & Security:** CSP nonce injection is handled via `templates/macros/csp.html`.
* **Session Persistence:** All sessions are backed by `AuthUtils` (JWT + server session hybrid).
* **Auto-registration:** `get_blueprint()` ensures discovery by `app/registries/blueprint/blueprint_registry.py`.

---

## 🧰 Developer Notes

* Avoid route duplication with other blueprints (`g_auth` is now deprecated).
* All redirects are validated via `safe_redirect()` to prevent open redirect exploits.
* Flash messages use Tailwind-based alert blocks within `base.html`.
* All responses support both **HTML** (form) and **JSON** (fetch/AJAX).

---

## 🧱 Dependencies

* `Flask`
* `google-auth` / `google-auth-oauthlib`
* `PyJWT`
* `bcrypt`
* `redis` (optional, via Flask-Caching)
* `mongoengine` / `pymongo`

---

## 🧾 Example Response

### `GET /auth/google-config`

```json
{
  "client_id": "304033199308-gqb5i7n6k0h8knabfaue855940s80bpr.apps.googleusercontent.com",
  "scopes": [
    "openid",
    "email",
    "profile",
    "https://www.googleapis.com/auth/calendar"
  ]
}
```

### `POST /auth/login/google`

```json
{
  "success": true,
  "token": "eyJhbGciOiJIUzI1NiIs...",
  "redirect_url": "/auth/dashboard"
}
```

---

## 📄 License

© 2025 TechCorp / Le Repertoire Project
All rights reserved. Unauthorized use or redistribution is prohibited.

```
