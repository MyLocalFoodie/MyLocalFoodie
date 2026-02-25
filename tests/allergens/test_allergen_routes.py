# tests/allergens/test_allergen_routes.py
"""
Tests for the UI allergen route blueprint (GET /api/allergens).
"""
import pytest
import json


class TestAllergenRouteEndpoint:
    """Tests for GET /api/allergens (legacy UI route)."""

    def test_get_allergens_returns_200(self, client):
        resp = client.get("/api/allergens")
        assert resp.status_code == 200

    def test_get_allergens_returns_json_schema(self, client):
        resp = client.get("/api/allergens")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "items" in data
        assert "page" in data
        assert "per_page" in data
        assert "pages" in data
        assert "total" in data

    def test_get_allergens_empty_collection_returns_zero_total(self, client):
        resp = client.get("/api/allergens")
        data = resp.get_json()
        assert data["total"] == 0
        assert data["items"] == []

    def test_get_allergens_returns_items_from_collection(self, client, sample_allergens):
        resp = client.get("/api/allergens")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1
        assert len(data["items"]) >= 1

    def test_get_allergens_severity_filter(self, client, sample_allergens):
        resp = client.get("/api/allergens?severity=HIGH")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1
        for item in data["items"]:
            assert item["severity"] == "HIGH"

    def test_get_allergens_search_query_filter(self, client, sample_allergens):
        resp = client.get("/api/allergens?search_query=peanut")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1
        names = [i.get("ingredient", "").lower() for i in data["items"]]
        assert any("peanut" in n for n in names)

    def test_get_allergens_symptom_filter(self, client, sample_allergens):
        resp = client.get("/api/allergens?symptom=Hives")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["total"] >= 1

    def test_get_allergens_id_is_string(self, client, sample_allergens):
        resp = client.get("/api/allergens")
        data = resp.get_json()
        for item in data["items"]:
            assert isinstance(item["_id"], str)

    def test_get_allergens_img_url_fallback(self, client, sample_allergens):
        resp = client.get("/api/allergens")
        data = resp.get_json()
        for item in data["items"]:
            assert item.get("img_url") is not None
            assert item.get("img_url") != ""

    def test_get_allergens_pagination(self, client, sample_allergens):
        resp = client.get("/api/allergens?page=1&per_page=2")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["page"] == 1
        assert data["per_page"] == 2
        assert len(data["items"]) <= 2
