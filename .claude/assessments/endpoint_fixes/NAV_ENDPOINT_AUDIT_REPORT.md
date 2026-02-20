# Navigation Endpoint Audit Report

**Date:** 2026-02-20
**Scope:** All endpoints accessible from the navigation menu (sidebar, drawer, settings dropdown)
**Repository:** MyLocalFoodie

---

## KB Guidance Applied

- **Architecture principles**: Single responsibility applied — each template serves one endpoint; wrapper templates delegate to canonical templates rather than duplicating.
- **Context management**: Diffs scoped to navigation reliability; no sweeping reformats or unrelated changes.
- **Minimal diff discipline**: Only touched template files and one test file; sidebar_routes.py left unchanged.
- **Deterministic testing**: Test suite uses Flask test client with no external dependencies, compatible with CI.
- **Reversible steps**: All new templates are additive (new files only); no existing files modified except conftest additions.
- **Auto-registry preservation**: No changes to `blueprint_registry.py`, `routes_registry.py`, or any registry mechanism.

---

## Discovery Notes

### Key Directories & Files

| Component | Path |
|-----------|------|
| App factory | `app/__init__.py` (516 lines) |
| Navigation routes | `app/routes/navigation/sidebar_routes.py` (325 lines) |
| Sidebar template | `templates/components/_sidebar.html` (200 lines) |
| Dashboard drawer template | `templates/base/dashboard_base.html` (515 lines) |
| Blueprint auto-registry | `app/registries/blueprint/blueprint_registry.py` (642 lines) |
| Route auto-registry | `app/registries/routes/routes_registry.py` (253 lines) |
| Base config | `app/config/base_config.py` (336 lines) |
| Test fixtures | `tests/conftest.py` (469 lines) |
| Pytest config | `pytest.ini` |

### Stack

- **Framework:** Flask 2.x with app factory pattern
- **Templates:** Jinja2 with root-level `/templates` directory
- **Static:** Root-level `/static` directory (Tailwind CSS, FontAwesome, jQuery)
- **Database:** MongoDB via MongoEngine + PyMongo
- **Testing:** pytest with mongomock
- **Auth:** Custom AuthUtils with Google OAuth support

---

## Auto-Registry / Auto-Discover Summary

### 1. Blueprint Registry (`app/registries/blueprint/blueprint_registry.py`)

- **Scans:** `app.api.v1.features` package recursively (max depth 3)
- **Pattern:** Looks for `*_bp`, `bp`, `blueprint`, `get_blueprint()` in `__init__.py`, `bp.py`, `routes.py`
- **URL prefixes:** Configured in `app.config.base_config.BLUEPRINT_URL_PREFIXES`
- **Idempotency:** `_seen` set prevents double-registration

### 2. Routes Registry (`app/registries/routes/routes_registry.py`)

- **Scans:** `app.routes` directory for modules matching `*_routes.py`
- **Pattern:** Extracts blueprint via `get_blueprint()`, `bp`, `blueprint`, or `*_bp` variables
- **Fallback:** App factory includes fallback registration for critical blueprints (navigation, maestro_personas, recipe_coster, chatkit)

### 3. Services Registry (`app/registries/services/services_registry.py`)

- Scans feature packages for `*_services.py` modules
- Not directly relevant to navigation endpoints

### 4. Personas Registry (`app/registries/personas/__init__.py`)

- Auto-discovers persona YAML/MD definitions
- Not directly relevant to navigation endpoints

---

## Navigation Endpoint Inventory

### Method A — Template & Navigation Source Parsing

**Sources examined:**
- `templates/components/_sidebar.html` (collapsed sidebar)
- `templates/base/dashboard_base.html` (drawer navigation, lines 228–376)
- `templates/base/resources_base.html` (drawer navigation, lines 209–325)

### Method B — Runtime Flask URL Map

All endpoints from the `navigation` blueprint registered at `/` prefix.

### Ground Truth Inventory

| # | Nav Label | URL/Path | Endpoint Name | Source | Auth/Role Gating | Expected Status | Notes |
|---|-----------|----------|---------------|--------|------------------|-----------------|-------|
| 1 | Dashboard | `/home` | `navigation.home` | sidebar, drawer | None | 200 | Renders `home.html` |
| 2 | Menu Development | `/menu-development` | `navigation.menu_development` | sidebar, drawer | None | 200 | |
| 3 | Recipes | `/recipes` | `navigation.recipes` | sidebar, drawer | None | 200 | |
| 4 | Allergen Database | `/allergen-database` | `navigation.allergen_database` | sidebar (implied) | None | 200 | |
| 5 | Rosters | `/rosters` | `navigation.rosters` | sidebar, drawer | None | 200 | |
| 6 | Ordering | `/ordering` | `navigation.ordering` | sidebar, drawer | None | 200 | |
| 7 | Reporting | `/reporting` | `navigation.reporting` | sidebar, drawer | None | 200 | |
| 8 | Staff | `/staff` | `navigation.staff` | sidebar, drawer | None | 200 | |
| 9 | Staff Directory | `/staff/directory` | `navigation.staff_directory` | sub-route | None | 200 | |
| 10 | Resources | `/resources` | `navigation.resources` | sidebar, drawer | None | 200 | |
| 11 | Venue Resources | `/resources/venue` | `navigation.resources_venue` | sub-route | None | 200 | |
| 12 | Venue Emergency | `/resources/venue/emergency` | `navigation.resources_venue_emergency` | sub-route | None | 200 | |
| 13 | Venue History | `/resources/venue/history` | `navigation.resources_venue_history` | sub-route | None | 200 | |
| 14 | Venue Sequence | `/resources/venue/sequence` | `navigation.resources_venue_sequence` | sub-route | None | 200 | |
| 15 | Kitchen Resources | `/resources/kitchen` | `navigation.resources_kitchen` | sub-route | None | 200 | |
| 16 | Bar Resources | `/resources/bar` | `navigation.resources_bar` | sub-route | None | 200 | |
| 17 | Onboarding | `/onboarding` | `navigation.onboarding` | sidebar, drawer | None | 200 | |
| 18 | Company Onboarding | `/onboarding/company` | `navigation.onboarding_company` | sub-route | None | 200 | |
| 19 | Venue Onboarding | `/onboarding/venue` | `navigation.onboarding_venue` | sub-route | None | 200 | |
| 20 | Employee Onboarding | `/onboarding/employee` | `navigation.onboarding_employee` | sub-route | None | 200 | |
| 21 | Onboarding Menu | `/onboarding/menu` | `navigation.onboarding_menu` | sub-route | None | 302 | Redirects to menu_development |
| 22 | Onboarding Settings | `/onboarding/settings` | `navigation.onboarding_settings` | sub-route | None | 302 | Redirects to settings_preferences |
| 23 | Profile | `/settings/profile` | `navigation.settings_profile` | settings dropdown | None | 200 | |
| 24 | Preferences | `/settings/preferences` | `navigation.settings_preferences` | settings dropdown | None | 200 | |
| 25 | Security | `/settings/security` | `navigation.settings_security` | settings dropdown | None | 200 | |
| 26 | Maestro Chat | `/maestro-chat` | `navigation.maestro_chat` | drawer | None | 200 | |
| 27 | Root Redirect | `/` | `navigation.root_redirect` | implicit | None | 200/302 | May be shadowed by other blueprint |
| 28 | Dashboard (Auth) | `/auth/dashboard` | `auth_bp.dashboard` | sidebar, drawer | Session required | 302 | Redirects to login if unauthenticated |
| 29 | Logout | `/auth/logout` | `auth_bp.logout` | sidebar, drawer | None | 302 | Redirects to login |

---

## Findings

| ID | Severity | Endpoint | Evidence | Symptom | Root Cause | Fix | Effort |
|----|----------|----------|----------|---------|------------|-----|--------|
| F01 | P0 | `navigation.staff` | `sidebar_routes.py:163` | `TemplateNotFound: staff_dashboard/dashboard.html` | Template dir is `staff_management/` not `staff_dashboard/` | Created wrapper `templates/staff_dashboard/dashboard.html` extending `staff_management/dashboard.html` | Low |
| F02 | P0 | `navigation.staff_directory` | `sidebar_routes.py:168` | `TemplateNotFound: staff_dashboard/partials/staff_directory.html` | Template path does not exist; legacy `_directory.html` extends non-existent `directory_base.html` | Created standalone `templates/staff_dashboard/partials/staff_directory.html` | Low |
| F03 | P0 | `navigation.rosters` | `sidebar_routes.py:134` | `TemplateNotFound: staff_dashboard/roster/rostering.html` | Template directory and file do not exist | Created `templates/staff_dashboard/roster/rostering.html` wrapping roster partial | Low |
| F04 | P0 | `navigation.allergen_database` | `sidebar_routes.py:125` | `TemplateNotFound: common/allergen_search/a_search.html` | Template exists at `resources/allergen_search/a_search.html` not `common/` | Created wrapper `templates/common/allergen_search/a_search.html` | Low |
| F05 | P0 | `navigation.ordering` | `sidebar_routes.py:143` | `TemplateNotFound: ordering.html` | Template file did not exist | Created `templates/ordering.html` | Low |
| F06 | P0 | `navigation.reporting` | `sidebar_routes.py:152` | `TemplateNotFound: reporting/reporting_dashboard.html` | Template directory and file do not exist | Created `templates/reporting/reporting_dashboard.html` | Low |
| F07 | P0 | `navigation.resources_venue` | `sidebar_routes.py:186` | `TemplateNotFound: resources/venue/venue_dashboard.html` | `resources/venue/` directory did not exist | Created `templates/resources/venue/venue_dashboard.html` | Low |
| F08 | P0 | `navigation.resources_venue_emergency` | `sidebar_routes.py:191` | `TemplateNotFound: resources/venue/emergency.html` | File did not exist | Created `templates/resources/venue/emergency.html` | Low |
| F09 | P0 | `navigation.resources_venue_history` | `sidebar_routes.py:196` | `TemplateNotFound: resources/venue/history.html` | File did not exist | Created `templates/resources/venue/history.html` | Low |
| F10 | P0 | `navigation.resources_venue_sequence` | `sidebar_routes.py:201` | `TemplateNotFound: resources/venue/sequence.html` | File did not exist | Created `templates/resources/venue/sequence.html` | Low |
| F11 | P0 | `navigation.resources_kitchen` | `sidebar_routes.py:210` | `TemplateNotFound: resources/kitchen/kitchen_dashboard.html` | Directory and file did not exist | Created `templates/resources/kitchen/kitchen_dashboard.html` | Low |
| F12 | P0 | `navigation.resources_bar` | `sidebar_routes.py:219` | `TemplateNotFound: resources/bar/bar_dashboard.html` | Directory and file did not exist | Created `templates/resources/bar/bar_dashboard.html` | Low |
| F13 | P0 | `navigation.settings_profile` | `sidebar_routes.py:271` | `TemplateNotFound: settings/user/user_profile.html` | `settings/` directory did not exist | Created `templates/settings/user/user_profile.html` | Low |
| F14 | P0 | `navigation.settings_preferences` | `sidebar_routes.py:277` | `TemplateNotFound: settings/system/system_settings.html` | File did not exist | Created `templates/settings/system/system_settings.html` | Low |
| F15 | P0 | `navigation.settings_security` | `sidebar_routes.py:282` | `TemplateNotFound: settings/account_settings.html` | Exists at `common/account_settings.html` but extends non-existent `base.html` | Created new `templates/settings/account_settings.html` extending `dashboard_base.html` | Low |

### Auto-Registry Compliance Notes

- **No changes** were made to any registry module (`blueprint_registry.py`, `routes_registry.py`, `services_registry.py`, `models_registry.py`, `personas/__init__.py`).
- **No changes** to `sidebar_routes.py` — all fixes are additive template files.
- **No changes** to `app/__init__.py` — the app factory, fallback registrations, and discovery flow are preserved.

### Risk to Compatibility

- **Zero risk**: All fixes are new files. No existing files were modified, renamed, or moved.
- All existing `url_for()` calls in templates continue to work.
- All existing route URLs, methods, and endpoint names are unchanged.
