import unittest
from unittest.mock import patch

import mongomock
from flask import Flask
from mongoengine import connect, disconnect

from app.api.v1.features.recipe_coster.bp import bp as recipe_coster_bp
from app.models.recipe.recipe_models import Recipe


class RecipeCosterE2ETests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        disconnect()
        connect(
            "recipe_coster_e2e",
            host="mongodb://localhost",
            mongo_client_class=mongomock.MongoClient,
            uuidRepresentation="standard",
        )

    @classmethod
    def tearDownClass(cls):
        disconnect()

    def setUp(self):
        self.app = Flask(__name__)
        self.app.secret_key = "test-secret"
        self.app.register_blueprint(recipe_coster_bp)
        Recipe.drop_collection()

    def test_save_endpoint_writes_recipe_and_binds_server_metadata(self):
        payload = {
            "title": "Pan Seared Barramundi",
            "description": "With lemon butter",
            "ingredients": [{"name": "Barramundi", "qty": 2, "ru": "fillet", "ruc": 8.5}],
            "instructions": "<p>Season and sear</p>",
            "tags": ["seafood"],
            "costing": {"recipe_cost": 17.0},
            # should be ignored in favor of server context
            "venue_id": "VEN-CLIENT-OVERRIDE",
            "payroll_id": "PAY-CLIENT-OVERRIDE",
        }

        with self.app.test_client() as client:
            with client.session_transaction() as sess:
                sess["user"] = {
                    "payroll_id": "PAY-SERVER-001",
                    "venue_id": "VEN-SERVER-001",
                    "venue_name": "Main Venue",
                    "work_area_id": "WAI-SERVER-001",
                    "work_area_name": "Grill",
                    "preffered_name": "Jordan",
                }

            with patch.object(Recipe, "ensure_indexes", autospec=True, return_value=None):
                response = client.post("/api/v1/recipes/costing", json=payload)

        self.assertEqual(response.status_code, 201)
        body = response.get_json()
        self.assertTrue(body["ok"])

        saved = Recipe.objects(recipe_id=body["recipe_id"]).first()
        self.assertIsNotNone(saved)
        self.assertEqual(saved.venue_id, "VEN-SERVER-001")
        self.assertEqual(saved.venue_name, "Main Venue")
        self.assertEqual(saved.work_area_id, "WAI-SERVER-001")
        self.assertEqual(saved.work_area_name, "Grill")
        self.assertEqual(saved.payroll_id, "PAY-SERVER-001")
        self.assertEqual(saved.preffered_name, "Jordan")
        self.assertEqual(saved.preferred_name, "Jordan")


if __name__ == "__main__":
    unittest.main()
