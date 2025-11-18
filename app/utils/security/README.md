Here’s the complete, production-ready and fully updated **`app/utils/security/README.md`**, reflecting the new `passwordManager_utils.py` and `csp_utils.py` modules, registry integration, environment keys, and recommended Jinja macro usage:

---

```markdown
# 🔐 Security Utilities

**Directory:** `app/utils/security/`  
**Purpose:** Provides centralized, production-grade security utilities for password management and Content Security Policy (CSP) enforcement across the Le Repertoire ecosystem.

---

## 📁 Directory Overview

```

app/
└── utils/
└── security/
├── **init**.py
├── passwordManager_utils.py   # Password policy, hashing, verification
├── csp_utils.py               # Content Security Policy management
└── README.md                  # (this file)

````

All modules in this directory are **auto-discoverable** through  
[`app/registries/utils/utils_registry.py`](../../registries/utils/utils_registry.py) via their `UTIL_EXPORTS` declarations.

---

## ⚙️ 1. Password Manager (`passwordManager_utils.py`)

### **Class:** `PasswordManager`
Implements secure password policy enforcement, bcrypt hashing, and password-rotation checks.

### ✅ **Key Features**
- Configurable password policy via `.env` or `Flask.app.config`
- BCrypt hashing + verification
- Age-based rotation (default: 90 days)
- Strong default policy aligned with OWASP recommendations
- Auto-registered in `UTIL_EXPORTS` under namespace `security`

### ⚙️ Configuration Keys

| Variable | Default | Description |
|-----------|----------|-------------|
| `PASSWORD_POLICY_MIN_LENGTH` | 12 | Minimum password length |
| `PASSWORD_POLICY_REQUIRE_UPPER` | `true` | Require uppercase letters |
| `PASSWORD_POLICY_REQUIRE_LOWER` | `true` | Require lowercase letters |
| `PASSWORD_POLICY_REQUIRE_DIGIT` | `true` | Require at least one digit |
| `PASSWORD_POLICY_REQUIRE_SPECIAL` | `true` | Require special characters |
| `PASSWORD_POLICY_SPECIAL_CHARS` | `!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~` | Allowed special characters |
| `PASSWORD_ROTATION_DAYS` | 90 | Maximum password age before rotation |

### 🧩 Example Usage

```python
from app.utils.security.passwordManager_utils import PasswordManager

pm = PasswordManager()

# Validate + hash password
hashed, salt = pm.hash_password("MySecureP@ssw0rd!")

# Verify password
pm.verify_password("MySecureP@ssw0rd!", hashed)  # → True

# Check if password rotation is due
pm.check_password_age(datetime(2024, 1, 1))  # → True after 90 days
````

---

## 🧱 2. Content Security Policy Manager (`csp_utils.py`)

### **Class:** `CSPManager`

Handles dynamic CSP header/meta generation with per-request nonce injection for inline scripts.

### ✅ **Key Features**

* Header or `<meta>` CSP support
* Per-request nonce for inline `<script>` and `<style>` tags
* Report-Only or Enforce modes
* Configurable external source allowlists
* Safe, balanced defaults for modern web apps
* Decorator-based CSP exemption per route

### ⚙️ Configuration Keys

| Variable                        | Default   | Description                                                                |
| ------------------------------- | --------- | -------------------------------------------------------------------------- |
| `CSP_ENABLED`                   | `true`    | Master toggle                                                              |
| `CSP_MODE`                      | `enforce` | `enforce` or `report-only`                                                 |
| `CSP_REPORT_URI`                | *(none)*  | Optional reporting endpoint                                                |
| `CSP_INCLUDE_HTTPS`             | `true`    | Allow `https:` sources                                                     |
| `CSP_ALLOW_UNSAFE_INLINE_STYLE` | `false`   | Permit inline styles                                                       |
| `CSP_ALLOW_DATA_IMG`            | `true`    | Permit `data:` images                                                      |
| `CSP_ALLOW_EVAL`                | `false`   | Allow `'unsafe-eval'` (not recommended)                                    |
| `CSP_ADD_STRICT_DYNAMIC`        | `false`   | Enables `'strict-dynamic'`                                                 |
| `CSP_EXTRA_*_SRC`               | *(empty)* | Add comma-separated custom sources for script/style/img/font/connect/frame |

### 🧩 Example Usage

```python
from flask import Flask
from app.utils.security.csp_utils import init_csp, csp_nonce

app = Flask(__name__)
init_csp(app)

@app.route("/")
def index():
    return f"""
        <html>
            <head>
                <script nonce="{csp_nonce()}">
                    console.log('CSP safe inline script');
                </script>
            </head>
            <body>Hello World</body>
        </html>
    """
```

### 🚫 Exempting a Route

```python
from app.utils.security.csp_utils import csp_exempt

@app.route("/debug")
@csp_exempt
def debug_console():
    return "CSP disabled for this route"
```

---

## 🧩 Jinja Macro Snippet for Automatic Nonce Injection

To simplify adding `nonce="{{ csp_nonce() }}"` to all inline scripts,
create a shared macro (e.g. `templates/macros/csp_macros.html`):

```jinja
{# templates/macros/csp_macros.html #}
{% macro script_block() %}
<script nonce="{{ csp_nonce() }}">
    {{ caller() }}
</script>
{% endmacro %}
```

Usage in a template:

```jinja
{% from "macros/csp_macros.html" import script_block %}

{% call script_block() %}
    console.log("Protected script block with nonce");
{% endcall %}
```

This ensures all inline scripts automatically inherit the active CSP nonce.

---

## 🧭 Registry Integration

Both modules register automatically with the **utils registry**.

| Module                  | Namespace  | Exports                                             |
| ----------------------- | ---------- | --------------------------------------------------- |
| `passwordManager_utils` | `security` | `PasswordManager`                                   |
| `csp_utils`             | `security` | `CSPManager`, `init_csp`, `csp_nonce`, `csp_exempt` |

`UTIL_EXPORTS` allow automatic discovery and initialization through:

```python
from app.registries.utils.utils_registry import load_utils

load_utils(app)
```

---

## 🧪 Testing Notes

* CSP enforcement should be validated using browser dev tools (check `Content-Security-Policy` header).
* Password hashing and verification should be tested for:

  * Minimum length enforcement
  * Special character rules
  * Rotation threshold handling

---

## 🛡️ Security Recommendations

* **Never** relax CSP directives unnecessarily.
* Avoid `unsafe-inline` and `unsafe-eval` unless absolutely required.
* Rotate bcrypt salts periodically (handled automatically by `bcrypt.gensalt()`).
* Do not cache HTML responses that embed CSP nonces unless the cache varies by nonce.

---

## 🧩 Future Enhancements

* Integrate password breach detection (HIBP API)
* Optional Argon2id support as alternative to bcrypt
* Inline CSP violation reporting to audit collection

---

**Maintainer:** `TechCorp DevOps / Security Team`
**Last Updated:** 2025-10-26
**Compatibility:** Flask 3.0+, Python 3.12+, MongoEngine ≥ 0.27
**Registry Namespace:** `security`

```
