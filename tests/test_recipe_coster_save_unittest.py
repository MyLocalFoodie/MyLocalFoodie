import unittest
from unittest.mock import patch

from flask import Flask

from app.api.v1.features.recipe_coster.bp import bp as recipe_coster_bp


class DummyRecipe:
    def __init__(self, data):
        self._data = data

    def save(self):
        return "RCP-TEST-001"

    def to_dict(self):
        return self._data


class RecipeCosterSaveTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.secret_key = "test-secret"
        self.app.register_blueprint(recipe_coster_bp)
        self.client = self.app.test_client()

    def test_save_costed_recipe_attaches_required_metadata(self):
        payload = {
            "title": "Roast Pumpkin Soup",
            "description": "Seasonal special",
            "ingredients": [{"name": "Pumpkin", "qty": 1, "ru": "kg", "ruc": 3.5}],
            "instructions": "<p>Roast and blend</p>",
            "tags": ["vegan"],
            "costing": {"recipe_cost": 3.5, "portion_cost": 0.7},
        }

        captured = {}

        def fake_from_dict(data):
            captured.update(data)
            return DummyRecipe(data)

        with self.client.session_transaction() as sess:
            sess["user"] = {
                "payroll_id": "PAY-001",
                "venue_id": "VEN-001",
                "venue_name": "City Venue",
                "work_area_id": "WA-001",
                "work_area_name": "Hot Kitchen",
                "preferred_name": "Alex",
            }

        with patch("app.api.v1.features.recipe_coster.bp.Recipe.from_dict", side_effect=fake_from_dict),              patch("app.api.v1.features.recipe_coster.bp.Recipe.find_by_id", return_value=DummyRecipe(captured)),              patch("app.api.v1.features.recipe_coster.bp.Recipe._get_collection") as mock_collection:
            mock_collection.return_value.name = "recipes"
            response = self.client.post("/api/v1/recipes/costing", json=payload)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(captured["venue_id"], "VEN-001")
        self.assertEqual(captured["venue_name"], "City Venue")
        self.assertEqual(captured["work_area_id"], "WA-001")
        self.assertEqual(captured["work_area_name"], "Hot Kitchen")
        self.assertEqual(captured["payroll_id"], "PAY-001")
        self.assertEqual(captured["preffered_name"], "Alex")
        self.assertEqual(captured["preferred_name"], "Alex")
        self.assertEqual(captured["instructions"], [{"content": "<p>Roast and blend</p>"}])

    def test_save_costed_recipe_missing_profile_metadata_returns_400(self):
        with self.client.session_transaction() as sess:
            sess["user"] = {
                "payroll_id": "PAY-001",
                "venue_id": "VEN-001",
            }

        response = self.client.post(
            "/api/v1/recipes/costing",
            json={"title": "T", "description": "D", "ingredients": [{"name": "x"}]},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("missing profile metadata", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
