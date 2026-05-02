import unittest

import mongomock
from flask import Flask
from mongoengine import connect, disconnect
from mongoengine.context_managers import switch_collection

from app.api.v1.features.product_search.bp import Product, bp as product_search_bp


class ProductSearchApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        connect(
            db="test_product_search",
            host="mongodb://localhost",
            mongo_client_class=mongomock.MongoClient,
            alias="default",
        )

    @classmethod
    def tearDownClass(cls):
        disconnect(alias="default")

    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.config["PRODUCT_LIST_COLLECTION"] = "products_list_unittest"
        self.app.register_blueprint(product_search_bp)
        self.client = self.app.test_client()

        with self.app.app_context():
            with switch_collection(Product, "products_list_unittest"):
                Product.drop_collection()

    def _seed_product(self, **kwargs):
        base = {
            "name": kwargs.get("name", "Tomato 1kg"),
            "INGREDIENT": kwargs.get("INGREDIENT", "Tomato"),
            "SUPPLIER": kwargs.get("SUPPLIER", "Fresh Farms"),
            "PU": "1kg",
            "SU": "kg",
            "SUC": 4.5,
            "RU": "g",
            "RUC": 0.0045,
        }
        base.update(kwargs)

        with self.app.app_context():
            with switch_collection(Product, "products_list_unittest"):
                Product(**base).save()

    def test_route_registration_includes_search_and_suppliers(self):
        rules = {rule.rule for rule in self.app.url_map.iter_rules()}
        self.assertIn("/api/v1/product-search/search", rules)
        self.assertIn("/api/v1/product-search/suppliers", rules)

    def test_search_supplier_filter_narrows_results_for_name_and_id(self):
        self._seed_product(
            name="Tomato Roma",
            INGREDIENT="Tomato Roma",
            SUPPLIER="FreshCo",
            supplier_id="SUP-001",
        )
        self._seed_product(
            name="Tomato Truss",
            INGREDIENT="Tomato Truss",
            SUPPLIER="BigFoods",
            supplier_id="SUP-002",
        )

        broad = self.client.get("/api/v1/product-search/search?q=tomato")
        by_name = self.client.get("/api/v1/product-search/search?q=tomato&supplier=FreshCo")
        by_id = self.client.get("/api/v1/product-search/search?q=tomato&supplier=SUP-001")

        self.assertEqual(broad.status_code, 200)
        self.assertEqual(by_name.status_code, 200)
        self.assertEqual(by_id.status_code, 200)

        broad_suppliers = {item["SUPPLIER"] for item in broad.get_json()["items"]}
        self.assertSetEqual(broad_suppliers, {"FreshCo", "BigFoods"})

        by_name_items = by_name.get_json()["items"]
        by_id_items = by_id.get_json()["items"]

        self.assertEqual(len(by_name_items), 1)
        self.assertEqual(by_name_items[0]["SUPPLIER"], "FreshCo")

        self.assertEqual(len(by_id_items), 1)
        self.assertEqual(by_id_items[0]["SUPPLIER"], "FreshCo")

    def test_search_limit_cap_and_validation(self):
        for i in range(60):
            self._seed_product(INGREDIENT=f"Apple {i}", SUPPLIER="Orchard One")

        capped = self.client.get("/api/v1/product-search/search?q=ap&limit=500")
        empty = self.client.get("/api/v1/product-search/search")
        too_short = self.client.get("/api/v1/product-search/search?q=a")
        supplier_only = self.client.get("/api/v1/product-search/search?supplier=Orchard%20One")

        self.assertEqual(capped.status_code, 200)
        capped_payload = capped.get_json()
        self.assertEqual(capped_payload["limit"], 50)
        self.assertLessEqual(len(capped_payload["items"]), 50)

        self.assertEqual(empty.status_code, 400)
        self.assertIn("required", empty.get_json()["error"])

        self.assertEqual(too_short.status_code, 400)
        self.assertIn("at least 2", too_short.get_json()["error"])

        self.assertEqual(supplier_only.status_code, 200)
        self.assertGreaterEqual(supplier_only.get_json()["total"], 1)


if __name__ == "__main__":
    unittest.main()
