# Navigation Endpoint Remediation Plan

**Date:** 2026-02-20
**Scope:** Fix all 15 P0 TemplateNotFound failures across navigation endpoints

---

## Executive Summary

All 15 failures share a single root cause class: **TemplateNotFound** — `sidebar_routes.py` references template paths that do not exist on disk. The fix for each is to create the expected template file. No route changes are needed.

---

## Workstream 1: Wrapper Templates (Existing Templates at Wrong Path)

### Task 1.1: Allergen Search (`F04`)
- **Goal:** Fix `common/allergen_search/a_search.html` → template exists at `resources/allergen_search/a_search.html`
- **Files to touch:** Create `templates/common/allergen_search/a_search.html`
- **Changes:** Single-line Jinja2 `{% extends %}` wrapper delegating to the real template
- **Acceptance:** `GET /allergen-database` returns 200
- **Compatibility:** Additive file; no existing path changed

### Task 1.2: Staff Dashboard (`F01`)
- **Goal:** Fix `staff_dashboard/dashboard.html` → template exists at `staff_management/dashboard.html`
- **Files to touch:** Create `templates/staff_dashboard/dashboard.html`
- **Changes:** Single-line Jinja2 `{% extends %}` wrapper
- **Acceptance:** `GET /staff` returns 200
- **Compatibility:** Additive file

---

## Workstream 2: New Standalone Templates (No Existing Template)

All new templates extend `base/dashboard_base.html` (the standard dashboard layout with drawer navigation).

### Task 2.1: Staff Directory (`F02`)
- **Goal:** Create staff directory page at `staff_dashboard/partials/staff_directory.html`
- **Note:** Cannot wrap legacy `_directory.html` (extends non-existent `directory_base.html`)
- **Acceptance:** `GET /staff/directory` returns 200

### Task 2.2: Rosters (`F03`)
- **Goal:** Create rostering page at `staff_dashboard/roster/rostering.html`
- **Changes:** Extends dashboard_base, includes `staff_management/components/_roster.html` partial
- **Acceptance:** `GET /rosters` returns 200

### Task 2.3: Ordering (`F05`)
- **Goal:** Create ordering page at `templates/ordering.html`
- **Acceptance:** `GET /ordering` returns 200

### Task 2.4: Reporting (`F06`)
- **Goal:** Create reporting dashboard at `templates/reporting/reporting_dashboard.html`
- **Acceptance:** `GET /reporting` returns 200

### Task 2.5: Venue Resources (`F07–F10`)
- **Goal:** Create venue resource templates:
  - `resources/venue/venue_dashboard.html`
  - `resources/venue/emergency.html`
  - `resources/venue/history.html`
  - `resources/venue/sequence.html`
- **Acceptance:** All 4 venue resource endpoints return 200

### Task 2.6: Kitchen Resources (`F11`)
- **Goal:** Create `resources/kitchen/kitchen_dashboard.html`
- **Acceptance:** `GET /resources/kitchen` returns 200

### Task 2.7: Bar Resources (`F12`)
- **Goal:** Create `resources/bar/bar_dashboard.html`
- **Acceptance:** `GET /resources/bar` returns 200

### Task 2.8: Settings Templates (`F13–F15`)
- **Goal:** Create settings templates:
  - `settings/user/user_profile.html`
  - `settings/system/system_settings.html`
  - `settings/account_settings.html`
- **Note:** `common/account_settings.html` exists but extends non-existent `base.html`; new template uses `dashboard_base.html`
- **Acceptance:** All 3 settings endpoints return 200

---

## Workstream 3: Regression Test Suite

### Task 3.1: Nav Endpoint Tests
- **Goal:** Create `tests/test_nav_endpoints.py` with parametric tests covering all 29 nav endpoints
- **Test classes:**
  - `TestNavEndpointsNoServerError` — every endpoint must not return 500
  - `TestNavEndpointRegistration` — verify all endpoints exist in Flask url_map
  - `TestNavEndpointTemplateRendering` — follow redirects, verify no 500 at final destination
- **Acceptance:** All tests pass; `pytest tests/test_nav_endpoints.py` exits 0

---

## Compatibility Strategy

All changes follow the **additive-only** pattern:
- **New files only** — no existing files modified, renamed, or deleted
- **No route changes** — `sidebar_routes.py` unchanged; same URLs, methods, endpoint names
- **No registry changes** — auto-discover/auto-registry mechanisms untouched
- **No template renames** — existing templates stay at their current paths

See `COMPATIBILITY_DECISIONS.md` for specific wrapper template decisions.
