# ============================================================================
#                    tests/test_nav_endpoints.py
#     Navigation Endpoint Regression Tests — TemplateNotFound Prevention
# ============================================================================
"""
Parametric test suite that hits every navigation endpoint reachable from
the sidebar, drawer, or settings menus and asserts:

  1) No HTTP 500 responses
  2) No TemplateNotFound exceptions
  3) No unhandled import/registry failures

Endpoints are categorised:
  - PUBLIC_REDIRECTS:  expected to redirect (302) even for anonymous clients
  - RENDER_ENDPOINTS:  expected to render (200) or redirect to login (302)
  - REDIRECT_ENDPOINTS: routes that intentionally redirect to another page

Each endpoint is tested with an anonymous (unauthenticated) Flask test client.
The key assertion is that **no endpoint returns 500** — which is the symptom
of TemplateNotFound, missing blueprints, or unhandled exceptions.
"""
from __future__ import annotations

import pytest
from flask import Flask

# ---------------------------------------------------------------------------
# App factory helper (creates a testing-mode app)
# ---------------------------------------------------------------------------

_app_singleton = None


def _get_test_app() -> Flask:
    """Return a shared Flask app configured for testing."""
    global _app_singleton
    if _app_singleton is None:
        from app import create_app
        _app_singleton = create_app("testing")
    return _app_singleton


@pytest.fixture(scope="module")
def app():
    """Module-scoped Flask app for nav endpoint tests."""
    application = _get_test_app()
    yield application


@pytest.fixture(scope="module")
def client(app):
    """Module-scoped test client — no auth session."""
    return app.test_client()


# ---------------------------------------------------------------------------
# Navigation endpoint inventory (ground truth)
# ---------------------------------------------------------------------------

# Endpoints that render a page (200) when accessible.
# Anonymous clients may get 200 (no auth required) or 302 (redirect to login).
# The key assertion: NEVER 500.
RENDER_ENDPOINTS = [
    # --- Sidebar / Drawer main links ---
    ("/home", "navigation.home"),
    ("/menu-development", "navigation.menu_development"),
    ("/recipes", "navigation.recipes"),
    ("/allergen-database", "navigation.allergen_database"),
    ("/rosters", "navigation.rosters"),
    ("/notes", "navigation.notes"),
    ("/payslips", "navigation.payslips"),
    ("/timesheets", "navigation.timesheets"),
    ("/takings", "navigation.takings"),
    ("/costs", "navigation.costs"),
    ("/job-descriptions", "navigation.job_descriptions"),
    ("/ordering", "navigation.ordering"),
    ("/reporting", "navigation.reporting"),
    ("/staff", "navigation.staff"),
    ("/staff/directory", "navigation.staff_directory"),
    ("/resources", "navigation.resources"),
    ("/resources/venue", "navigation.resources_venue"),
    ("/resources/venue/emergency", "navigation.resources_venue_emergency"),
    ("/resources/venue/history", "navigation.resources_venue_history"),
    ("/resources/venue/sequence", "navigation.resources_venue_sequence"),
    ("/resources/kitchen", "navigation.resources_kitchen"),
    ("/resources/bar", "navigation.resources_bar"),
    ("/onboarding", "navigation.onboarding"),
    ("/onboarding/company", "navigation.onboarding_company"),
    ("/onboarding/venue", "navigation.onboarding_venue"),
    ("/onboarding/employee", "navigation.onboarding_employee"),
    ("/google", "navigation.google"),
    # --- Settings sub-menu ---
    ("/settings/profile", "navigation.settings_profile"),
    ("/settings/preferences", "navigation.settings_preferences"),
    ("/settings/security", "navigation.settings_security"),
    # --- Maestro Chat ---
    ("/maestro-chat", "navigation.maestro_chat"),
]

# Endpoints that intentionally redirect (302/301) to another page
REDIRECT_ENDPOINTS = [
    ("/onboarding/menu", "navigation.onboarding_menu"),
    ("/onboarding/settings", "navigation.onboarding_settings"),
]

# Root "/" may redirect or render depending on blueprint priority
ROOT_ENDPOINT = [
    ("/", "navigation.root_redirect"),
]

# Auth endpoints referenced from the sidebar/drawer (url_for('auth_bp.*'))
AUTH_ENDPOINTS = [
    ("/auth/dashboard", "auth_bp.dashboard"),
    ("/auth/logout", "auth_bp.logout"),
]


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestNavEndpointsNoServerError:
    """Every navigation endpoint must be reachable without 500 errors."""

    @pytest.mark.parametrize(
        "path, endpoint_name",
        RENDER_ENDPOINTS,
        ids=[ep[1] for ep in RENDER_ENDPOINTS],
    )
    def test_render_endpoint_no_500(self, client, path, endpoint_name):
        """Nav render endpoint {endpoint_name} must not return 500."""
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code != 500, (
            f"Endpoint {endpoint_name} ({path}) returned 500. "
            f"Likely TemplateNotFound or unhandled exception."
        )
        # Accept 200 (rendered) or 302 (redirect to login / other)
        assert resp.status_code in (200, 301, 302, 401, 403), (
            f"Unexpected status {resp.status_code} for {endpoint_name} ({path})"
        )

    @pytest.mark.parametrize(
        "path, endpoint_name",
        REDIRECT_ENDPOINTS,
        ids=[ep[1] for ep in REDIRECT_ENDPOINTS],
    )
    def test_redirect_endpoint_no_500(self, client, path, endpoint_name):
        """Nav redirect endpoint {endpoint_name} must redirect, not 500."""
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code != 500, (
            f"Endpoint {endpoint_name} ({path}) returned 500."
        )
        assert resp.status_code in (301, 302, 307, 308), (
            f"Expected redirect for {endpoint_name} ({path}), got {resp.status_code}"
        )

    @pytest.mark.parametrize(
        "path, endpoint_name",
        ROOT_ENDPOINT,
        ids=[ep[1] for ep in ROOT_ENDPOINT],
    )
    def test_root_endpoint_no_500(self, client, path, endpoint_name):
        """Root endpoint must either render or redirect, never 500."""
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code != 500, (
            f"Root endpoint {endpoint_name} ({path}) returned 500."
        )
        assert resp.status_code in (200, 301, 302, 307, 308), (
            f"Unexpected status {resp.status_code} for {endpoint_name} ({path})"
        )

    @pytest.mark.parametrize(
        "path, endpoint_name",
        AUTH_ENDPOINTS,
        ids=[ep[1] for ep in AUTH_ENDPOINTS],
    )
    def test_auth_endpoint_no_500(self, client, path, endpoint_name):
        """Auth endpoint {endpoint_name} must not return 500."""
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code != 500, (
            f"Auth endpoint {endpoint_name} ({path}) returned 500."
        )
        # Auth endpoints typically redirect unauthenticated users
        assert resp.status_code in (200, 301, 302, 401, 403), (
            f"Unexpected status {resp.status_code} for {endpoint_name} ({path})"
        )


class TestNavEndpointRegistration:
    """Verify all navigation endpoints are registered in the Flask url_map."""

    def test_all_render_endpoints_registered(self, app):
        """All render endpoints must exist in the url map."""
        rules = {rule.rule for rule in app.url_map.iter_rules()}
        for path, endpoint_name in RENDER_ENDPOINTS:
            assert path in rules, (
                f"Endpoint {endpoint_name} ({path}) not found in url_map. "
                f"Blueprint may not be registered."
            )

    def test_all_redirect_endpoints_registered(self, app):
        """All redirect endpoints must exist in the url map."""
        rules = {rule.rule for rule in app.url_map.iter_rules()}
        for path, endpoint_name in REDIRECT_ENDPOINTS:
            assert path in rules, (
                f"Endpoint {endpoint_name} ({path}) not found in url_map."
            )


class TestNavEndpointTemplateRendering:
    """Follow redirects and verify final page renders without error."""

    @pytest.mark.parametrize(
        "path, endpoint_name",
        RENDER_ENDPOINTS,
        ids=[ep[1] for ep in RENDER_ENDPOINTS],
    )
    def test_endpoint_renders_with_follow_redirects(self, client, path, endpoint_name):
        """After following redirects, endpoint should not 500."""
        resp = client.get(path, follow_redirects=True)
        assert resp.status_code != 500, (
            f"Endpoint {endpoint_name} ({path}) resulted in 500 after following redirects."
        )

    @pytest.mark.parametrize(
        "path, endpoint_name",
        REDIRECT_ENDPOINTS,
        ids=[ep[1] for ep in REDIRECT_ENDPOINTS],
    )
    def test_redirect_target_renders(self, client, path, endpoint_name):
        """Redirect targets should not 500."""
        resp = client.get(path, follow_redirects=True)
        assert resp.status_code != 500, (
            f"Redirect chain from {endpoint_name} ({path}) ended in 500."
        )
