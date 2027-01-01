---

### `app/routes/navigation/README.md`

```markdown
# Navigation Routes (Sidebar)

Production-grade blueprint providing all sidebar endpoints.

- **Blueprint name:** `navigation`
- **Variable exported:** `sidebar_bp`
- **Auto-discovery:** file ends with `_routes.py`
- **Package path:** `app/routes/navigation/`

---

## Endpoints → Templates

| Route                    | Purpose                  | Template Path                                        |
|--------------------------|--------------------------|------------------------------------------------------|
| `/` → redirects to `/home` | Landing → Dashboard    | —                                                    |
| `/home`                  | Dashboard                | `templates/home.html`                                |
| `/menu-development`      | Menu Development         | `templates/menu_development/menu_dev_dashboard.html` |
| `/rosters`               | Rosters                  | `templates/rosters/rosters_dashboard.html`           |
| `/ordering`              | Ordering                 | `templates/ordering.html`                            |
| `/reporting`             | Reporting                | `templates/reporting/reporting_dashboard.html`       |
| `/staff`                 | Staff                    | `templates/staff_dashboard/dashboard.html`           |
| `/resources`             | Resources                | `templates/resources/resources_dashboard.html`       |
| `/onboarding`            | Onboarding Dashboard     | `templates/onboarding/dashboard.html`                |
| `/onboarding/company`    | Company Onboarding       | `templates/onboarding/company_onboarding.html`       |
| `/onboarding/venue`      | Venue Onboarding         | `templates/onboarding/venue_onboarding.html`         |
| `/onboarding/employee`   | Employee Onboarding      | `templates/onboarding/employee_onboarding.html`      |
| `/onboarding/menu`       | Menu Onboarding → 302    | — (redirects to `/menu-development`)                 |
| `/onboarding/settings`   | Settings Onboarding → 302| — (redirects to `/settings/preferences`)             |
| `/settings/profile`      | Settings → Profile       | `templates/settings/user/user_profile.html`          |
| `/settings/preferences`  | Settings → System        | `templates/settings/system/system_settings.html`     |
| `/settings/security`     | Settings → Security      | `templates/settings/account_settings.html`           |
| `/settings/prefrences`   | Legacy alias → 302       | — (redirects to `/settings/preferences`)             |

> **Note:** The “Preferences” page intentionally renders `system_settings.html` as specified.

---

## Files

```

app/
└─ routes/
└─ navigation/
├─ **init**.py
└─ sidebar_routes.py    # auto-discovered; exports `sidebar_bp`

````

---

## Auto-Discovery / Registry Notes

- Your registry should scan for files matching `*_routes.py` and import a `*-bp` variable (here: `sidebar_bp`).
- This package provides `BLUEPRINT_METADATA` for registries that consume blueprint metadata:
  ```python
  BLUEPRINT_METADATA = {
      "group": "navigation",
      "label": "Sidebar Navigation",
      "description": "Top-level navigation endpoints for sidebar links."
  }
````

---

## Manual Registration (if not using the registry)

```python
from flask import Flask
from app.routes.navigation import register as register_navigation

def create_app() -> Flask:
    app = Flask(__name__)
    register_navigation(app)  # idempotent; safe to call once
    return app
```

Or, if you prefer direct import:

```python
from app.routes.navigation import sidebar_bp

app.register_blueprint(sidebar_bp)
```

---

## Context Provided to `home.html`

`/home` injects minimal context expected by your template:

* `current_time` – current local time (formatted)
* `time_based_greeting` – “Good Morning/Afternoon/Evening”, mirroring client logic

If you already inject these via a context processor, the route-level values remain harmless.

---

## Testing Quickstart

```python
# tests/routes/test_navigation.py
import pytest

def test_dashboard_ok(client):
    resp = client.get("/home")
    assert resp.status_code == 200
    assert b"Dashboard" in resp.data

@pytest.mark.parametrize("path", [
    "/menu-development", "/rosters", "/ordering", "/reporting",
    "/staff", "/resources", "/onboarding",
    "/onboarding/company", "/onboarding/venue", "/onboarding/employee",
    "/settings/profile", "/settings/preferences", "/settings/security",
])
def test_all_pages_render(client, path):
    resp = client.get(path)
    assert resp.status_code == 200

@pytest.mark.parametrize("path,redirect_to", [
    ("/onboarding/menu", "/menu-development"),
    ("/onboarding/settings", "/settings/preferences"),
])
def test_onboarding_redirects(client, path, redirect_to):
    resp = client.get(path, follow_redirects=False)
    assert resp.status_code in (301, 302)
    assert redirect_to in resp.headers.get("Location", "")

def test_root_redirects(client):
    resp = client.get("/", follow_redirects=False)
    assert resp.status_code in (301, 302)
```

> Ensure your test app factory registers or auto-registers the blueprint.

---

## Troubleshooting

* **404 Not Found:** Verify the blueprint registered (via registry or `register(app)`), and that your app factory runs after the registry initialization.
* **Template Not Found:** Confirm each template path exists as listed above.
* **Hover drawer not opening:** Ensure there’s only one `id="sidebar"` (the `<aside>`). Do **not** wrap it in another element with the same ID.

---

