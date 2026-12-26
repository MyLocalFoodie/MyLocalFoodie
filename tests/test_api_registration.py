"""A module that fails to import used to stop every later API feature from loading."""
import pytest

from app import create_app


@pytest.fixture(scope="module")
def rules():
    return {rule.rule for rule in create_app("testing").url_map.iter_rules()}


@pytest.mark.parametrize("path", [
    "/api/v1/calendar/events",
    "/api/v1/onboarding/employee",
    "/api/v1/product-search/search",
    "/api/v1/recipes/search/global",
    "/api/v1/tags_search/suggest",
])
def test_api_feature_is_registered(rules, path):
    assert path in rules
