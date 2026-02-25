# tests/allergens/test_allergen_api.py
"""
Tests for the Allergen Search API blueprint (GET /api/v1/allergen-search, /suggest, /health).
"""
import pytest
import json


class TestAllergenListEndpoint:
    """Tests for GET /api/v1/allergen-search."""

    def test_list_returns_200_with_empty_collection(self, client):
        resp = client.get("/api/v1/allergen-search")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "items" in data
        assert "page" in data
        assert "per_page" in data
        assert "pages" in data
        assert "total" in data

    def test_list_returns_items_from_collection(self, client, sample_allergens):
        resp = client.get("/api/v1/allergen-search")
        assert resp.status_code == 200
        data = resp.get_json()
        # 3 active allergens (Wheat is is_active=False)
        assert data["total"] == 3
        assert len(data["items"]) == 3

    def test_list_pagination_metadata_present_on_empty(self, client):
        resp = client.get("/api/v1/allergen-search")
        data = resp.get_json()
        assert data["page"] == 1
        assert data["per_page"] == 20
        assert "pages" in data  # pages = 0 when total = 0
        assert data["total"] == 0

    def test_list_filter_by_severity(self, client, sample_allergens):
        resp = client.get("/api/v1/allergen-search?severity=HIGH")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] == 2  # Peanuts + Shellfish are HIGH
        for item in data["items"]:
            assert item["severity"] == "HIGH"

    def test_list_filter_by_search_query(self, client, sample_allergens):
        # The API includes a $text operator in the $or clause which is not
        # supported by mongomock. We mock the $text filter away for this test.
        from unittest.mock import patch
        from app.api.v1.features.allergen_search import bp as allergen_bp_module

        original_build = allergen_bp_module._build_filters

        def _no_text_build():
            filters = original_build()
            if "$or" in filters:
                filters["$or"] = [
                    clause for clause in filters["$or"]
                    if "$text" not in clause
                ]
                if not filters["$or"]:
                    del filters["$or"]
            return filters

        with patch.object(allergen_bp_module, "_build_filters", side_effect=_no_text_build):
            resp = client.get("/api/v1/allergen-search?search_query=peanut")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1
        names = [i.get("ingredient", "").lower() for i in data["items"]]
        assert any("peanut" in n for n in names)

    def test_list_filter_by_symptom(self, client, sample_allergens):
        resp = client.get("/api/v1/allergen-search?symptom=Hives")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1

    def test_list_pagination(self, client, sample_allergens):
        resp = client.get("/api/v1/allergen-search?page=1&per_page=2")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["page"] == 1
        assert data["per_page"] == 2
        assert len(data["items"]) <= 2

    def test_list_id_serialized_as_string(self, client, sample_allergens):
        resp = client.get("/api/v1/allergen-search")
        data = resp.get_json()
        for item in data["items"]:
            assert isinstance(item["_id"], str)

    def test_list_img_url_fallback_when_null(self, client, sample_allergens):
        # Fetch all items (no search_query to avoid $text mongomock issue)
        resp = client.get("/api/v1/allergen-search")
        assert resp.status_code == 200
        data = resp.get_json()
        # Milk has img_url=None; the API should replace it with placeholder
        for item in data["items"]:
            assert item.get("img_url") is not None
            assert item.get("img_url") != ""


class TestAllergenSuggestEndpoint:
    """Tests for GET /api/v1/allergen-search/suggest."""

    def test_suggest_empty_query_returns_empty(self, client, sample_allergens):
        resp = client.get("/api/v1/allergen-search/suggest?query=")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["items"] == []

    def test_suggest_short_query_returns_empty(self, client, sample_allergens):
        resp = client.get("/api/v1/allergen-search/suggest?query=p")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["items"] == []

    def test_suggest_returns_allergen_name_field(self, client, sample_allergens):
        resp = client.get("/api/v1/allergen-search/suggest?query=pe")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "items" in data
        for item in data["items"]:
            assert "allergen_name" in item

    def test_suggest_no_query_param_returns_empty(self, client):
        resp = client.get("/api/v1/allergen-search/suggest")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["items"] == []


class TestAllergenHealthEndpoint:
    """Tests for GET /api/v1/allergen-search/health."""

    def test_health_returns_200(self, client):
        resp = client.get("/api/v1/allergen-search/health")
        assert resp.status_code == 200

    def test_health_returns_feature_and_status(self, client):
        resp = client.get("/api/v1/allergen-search/health")
        data = resp.get_json()
        assert "feature" in data
        assert "status" in data

    def test_health_status_ok_or_degraded(self, client):
        resp = client.get("/api/v1/allergen-search/health")
        data = resp.get_json()
        assert data["status"] in ("ok", "degraded")
