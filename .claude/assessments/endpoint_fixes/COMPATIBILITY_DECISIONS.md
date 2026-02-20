# Compatibility Decisions

**Date:** 2026-02-20
**Scope:** Decisions made to preserve backwards compatibility while fixing nav endpoint failures

---

## Decision 1: Wrapper Templates (Not Route Changes)

**Context:** Several navigation endpoints reference templates at paths that don't match the actual template location on disk:
- `staff_dashboard/dashboard.html` → actual: `staff_management/dashboard.html`
- `common/allergen_search/a_search.html` → actual: `resources/allergen_search/a_search.html`

**Options considered:**
1. Change the `render_template()` calls in `sidebar_routes.py` to use the correct path
2. Create wrapper templates at the expected paths that delegate to the real templates

**Decision:** Option 2 — create wrapper templates.

**Rationale:**
- Preserves `sidebar_routes.py` unchanged — zero risk to existing route behavior
- If any other code references these template paths (e.g., other routes, tests, documentation), they continue to work
- Wrapper templates are trivial (single `{% extends %}` line) and carry no maintenance burden
- Follows the task requirement: "add a thin wrapper template at the expected path"

**Implementation:**
- `templates/staff_dashboard/dashboard.html` → `{% extends "staff_management/dashboard.html" %}`
- `templates/common/allergen_search/a_search.html` → `{% extends "resources/allergen_search/a_search.html" %}`

---

## Decision 2: Standalone Staff Directory (Not Wrapping Legacy Partial)

**Context:** The route `navigation.staff_directory` references `staff_dashboard/partials/staff_directory.html`. The closest existing template is `staff_management/components/_directory.html`, but it:
- Extends `directory_base.html` (which does not exist)
- References `url_for('common.*')` endpoints (which do not exist)
- Includes `modals/onboarding_modal.html` (which does not exist)

**Decision:** Create a new standalone `staff_directory.html` extending `base/dashboard_base.html` rather than wrapping the broken partial.

**Rationale:**
- Wrapping or including `_directory.html` would cascade into multiple additional failures
- The new template provides the same functional purpose (staff directory view) with a working base template
- The legacy `_directory.html` is preserved at its original path — no breaking change

---

## Decision 3: New Settings Templates (Not Wrapping Legacy `account_settings.html`)

**Context:** `common/account_settings.html` exists but extends `base.html` (a legacy base template that does not exist in the current codebase).

**Decision:** Create new settings templates (`settings/user/user_profile.html`, `settings/system/system_settings.html`, `settings/account_settings.html`) extending `base/dashboard_base.html`.

**Rationale:**
- The legacy `common/account_settings.html` cannot render due to missing base template
- New templates use the current standard base template (`dashboard_base.html`) with drawer navigation
- Legacy template preserved unchanged at its original path

---

## Decision 4: Additive-Only Changes

**Decision:** All fixes are new files. No existing files were modified, renamed, or deleted.

**Files unchanged:**
- `app/routes/navigation/sidebar_routes.py` — route handlers, URLs, endpoint names all preserved
- `app/__init__.py` — app factory, fallback registrations, all registry code preserved
- `app/registries/*` — all auto-discovery/auto-registry mechanisms preserved
- `templates/components/_sidebar.html` — sidebar navigation template preserved
- `templates/base/dashboard_base.html` — base template preserved
- All existing templates — no moves, renames, or content changes
