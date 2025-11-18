### `app/config/auth/__init__.py`

```python
# -*- coding: utf-8 -*-
"""
Auth Config package

Exports:
- GoogleOAuthConfig (re-export)
- get_registry_exports() for the config registry
"""

from __future__ import annotations

from .google_oauth_config import GoogleOAuthConfig  # re-export


# ---- Registry exports (for auto-discovery / auto-registration) ----
REGISTRY_NAMESPACE = "config.auth"

__registry_exports__ = {
    "GoogleOAuthConfig": GoogleOAuthConfig,
}


def get_registry_exports():
    """
    Return a stable mapping the registry can import without side effects.
    """
    return dict(__registry_exports__)


__all__ = [
    "GoogleOAuthConfig",
    "get_registry_exports",
    "REGISTRY_NAMESPACE",
]
```

---

### `app/config/auth/README.md`

````markdown
# Auth Config (Google OAuth)

This package centralizes all **Google OAuth** configuration used by the app.  
The configuration is environment-driven, typed, and safe to import at module load time.

- Main module: `app/config/auth/google_oauth_config.py`
- Public class: `GoogleOAuthConfig`
- Registry exports: `get_registry_exports()` from `app/config/auth/__init__.py`

The defaults and behavior are documented inline in the source and are designed
to be production-safe (no network or I/O at import time). :contentReference[oaicite:0]{index=0}

---

## Quick Use

```python
from config.auth import GoogleOAuthConfig  # re-exported for convenience

CLIENT_ID = GoogleOAuthConfig.GOOGLE_CLIENT_ID
SCOPES = GoogleOAuthConfig.GOOGLE_SCOPES
REDIRECT_URI = GoogleOAuthConfig.GOOGLE_REDIRECT_URI
TOKEN_TTL = GoogleOAuthConfig.TOKEN_EXPIRY_SECONDS
````

> Tip: Because we re-export the class in `__init__.py`, you can import it as
> `from config.auth import GoogleOAuthConfig` (clean, stable path).

---

## Environment Variables

Set these in your runtime environment (e.g., `.env`, secrets manager):

| Variable                      | Required | Default / Example                            | Notes                                           |
| ----------------------------- | -------- | -------------------------------------------- | ----------------------------------------------- |
| `GOOGLE_CLIENT_ID`            | Yes      | —                                            | OAuth client ID                                 |
| `GOOGLE_CLIENT_SECRET`        | Yes      | —                                            | OAuth client secret                             |
| `GOOGLE_REDIRECT_URI`         | No       | `http://localhost:5000/auth/google/callback` | Override per environment                        |
| `GOOGLE_TOKEN_EXPIRY_SECONDS` | No       | `28800` (8 hours)                            | Session/JWT TTL hint read by auth utils         |
| `GOOGLE_SCOPES`               | No       | (internal default list)                      | Prefer code defaults; only override if you must |

The code reads these values safely at import time and exposes them via class attributes. 

---

## Scope Defaults

We ship with sensible defaults covering **OpenID**, **email/profile**, and app features (Calendar, Gmail readonly, Tasks). If you must customize scopes, prefer doing so in code where you initialize your OAuth client, or supply an env override that your app interprets into a list at runtime. The class keeps a default list for convenience. 

---

## Registry Integration

This package supports your auto-registration system:

```python
from config.auth import get_registry_exports

exports = get_registry_exports()
# => {"GoogleOAuthConfig": <class GoogleOAuthConfig>, ...}
```

`REGISTRY_NAMESPACE = "config.auth"` provides a stable namespace for discovery.

---

## Security Notes

* **Never** commit real secrets. Use environment variables / secrets manager.
* Rotate the client secret if you suspect exposure.
* Keep redirect URIs exact and HTTPS in production.
* Pair with your CSP and session hardening for defense-in-depth.

---

## Related

* `utils/auth/auth_utils.py` reads `TOKEN_EXPIRY_SECONDS` and session key names if present.
* Frontend login flows use the client ID surfaced via an API endpoint or injected meta tag.

```
