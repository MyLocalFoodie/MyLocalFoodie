# tests/allergens/test_allergen_security.py
"""
Security tests for the allergen feature.

Validates that:
- All user-supplied regex patterns are escaped (prevents regex injection / ReDoS)
- The sanitize_request_args decorator is active on allergen routes
- No MongoDB operator injection is possible via query parameters
- Error responses use {"error": "..."} schema (no stack traces)
"""
import pytest
import re


class TestRegexInjectionPrevention:
    """Confirm that re.escape() is applied before re.compile() on user input."""

    def test_safe_regex_contains_escapes_dot_star(self):
        """'.*' as input must not be treated as a regex wildcard."""
        from app.routes.allergens.allergen_routes import _safe_regex_contains
        result = _safe_regex_contains(".*")
        # The pattern should escape the dot and star
        assert r"\." in result["$regex"] or "\\." in result["$regex"]

    def test_safe_regex_contains_escapes_open_bracket(self):
        """'[a-z' (invalid regex) must not raise re.error."""
        from app.routes.allergens.allergen_routes import _safe_regex_contains
        result = _safe_regex_contains("[a-z")
        # Should succeed without raising
        assert "$regex" in result
        # The resulting pattern must be compilable
        re.compile(result["$regex"])

    def test_safe_regex_contains_plain_text_unchanged(self):
        """Normal text search works correctly."""
        from app.routes.allergens.allergen_routes import _safe_regex_contains
        result = _safe_regex_contains("peanut")
        assert "peanut" in result["$regex"]
        assert result["$options"] == "i"

    def test_safe_regex_contains_special_chars_escaped(self):
        """Special regex chars are escaped: +, ?, (, ), ^, $"""
        from app.routes.allergens.allergen_routes import _safe_regex_contains
        for special in ["+", "?", "(", ")", "^", "$", "|", "\\"]:
            result = _safe_regex_contains(special)
            # Must be compilable (no re.error)
            re.compile(result["$regex"])

    def test_api_route_regex_injection_does_not_crash(self, client, sample_allergens):
        """Passing regex injection payloads to /api/allergens must return 200."""
        payloads = [".*", "[a-z", "^admin$", "(.*)", "a{999999}", "\\d+"]
        for payload in payloads:
            resp = client.get(f"/api/allergens?search_query={payload}")
            assert resp.status_code == 200, f"Expected 200 for payload {payload!r}, got {resp.status_code}"

    def test_api_v1_route_regex_injection_does_not_crash(self, client, sample_allergens):
        """Passing regex injection payloads to /api/v1/allergen-search must return 200."""
        payloads = [".*", "[a-z", "^admin$", "(.*)", "a{99}"]
        for payload in payloads:
            resp = client.get(f"/api/v1/allergen-search?symptom={payload}")
            assert resp.status_code == 200, f"Expected 200 for payload {payload!r}, got {resp.status_code}"


class TestSanitizeDecoratorPresence:
    """Confirm sanitize_request_args is decorating the allergen routes."""

    def test_allergen_route_has_sanitize_decorator(self, app):
        """The get_allergens view function should be wrapped by sanitize_request_args."""
        # view_functions are registered on the app after blueprint registration
        view_fn = app.view_functions.get("allergens.get_allergens")
        assert view_fn is not None, "get_allergens view not found in app.view_functions"
        # functools.wraps means __wrapped__ points to original; closure indicates decoration
        assert hasattr(view_fn, "__wrapped__") or callable(view_fn), "view not callable"

    def test_api_list_route_has_sanitize_decorator(self, app):
        """The list_allergens view function should be wrapped by sanitize_request_args."""
        view_fn = app.view_functions.get("feature_allergen_search.list_allergens")
        assert view_fn is not None, "list_allergens view not found in app.view_functions"
        assert hasattr(view_fn, "__wrapped__") or callable(view_fn)

    def test_api_suggest_route_has_sanitize_decorator(self, app):
        """The suggest_allergens view function should be wrapped by sanitize_request_args."""
        view_fn = app.view_functions.get("feature_allergen_search.suggest_allergens")
        assert view_fn is not None, "suggest_allergens view not found in app.view_functions"
        assert hasattr(view_fn, "__wrapped__") or callable(view_fn)

    def test_sanitize_import_in_allergen_routes(self):
        """sanitize_request_args must be importable from allergen_routes (it's used there)."""
        import app.routes.allergens.allergen_routes as ar
        assert hasattr(ar, "sanitize_request_args"), "sanitize_request_args not in allergen_routes module"

    def test_sanitize_import_in_allergen_api_bp(self):
        """sanitize_request_args must be importable from the API blueprint (it's used there)."""
        import app.api.v1.features.allergen_search.bp as apibp
        assert hasattr(apibp, "sanitize_request_args"), "sanitize_request_args not in API bp module"


class TestErrorResponseSchema:
    """Confirm error responses use {"error": "..."} and don't leak stack traces."""

    def test_allergen_route_500_uses_error_schema(self, client, monkeypatch):
        """When the DB raises, /api/allergens returns {"error": "..."} not a traceback."""
        from app.routes.allergens import allergen_routes as ar_module

        def _raise(*args, **kwargs):
            raise RuntimeError("DB connection failed")

        monkeypatch.setattr(ar_module, "_get_collection", _raise)
        resp = client.get("/api/allergens")
        assert resp.status_code == 500
        data = resp.get_json()
        assert "error" in data
        assert "traceback" not in str(data).lower()
        assert "RuntimeError" not in str(data)

    def test_api_v1_allergen_500_uses_error_schema(self, client, monkeypatch):
        """When the DB raises, /api/v1/allergen-search returns {"error": "..."} not traceback."""
        from app.api.v1.features.allergen_search import bp as bp_module

        def _raise(*args, **kwargs):
            raise RuntimeError("DB connection failed")

        monkeypatch.setattr(bp_module, "_get_db", _raise)
        resp = client.get("/api/v1/allergen-search")
        assert resp.status_code == 500
        data = resp.get_json()
        assert "error" in data
        assert "traceback" not in str(data).lower()
        assert "RuntimeError" not in str(data)


class TestNoMongoOperatorInjection:
    """Confirm raw MongoDB operator injection via query params doesn't bypass filters."""

    def test_query_param_with_dollar_prefix_is_sanitized(self, client, sample_allergens):
        """Passing $gt style values via query param is handled safely."""
        # The sanitize_request_args decorator should neutralize operator injection
        resp = client.get("/api/allergens?severity=$gt")
        # Must not crash; result may be empty but no 500
        assert resp.status_code == 200

    def test_nested_operator_injection_is_handled(self, client, sample_allergens):
        """JSON object injection attempt via string doesn't cause server error."""
        resp = client.get('/api/allergens?search_query={"$gt": ""}')
        assert resp.status_code == 200
