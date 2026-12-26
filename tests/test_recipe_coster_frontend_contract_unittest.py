import unittest
from pathlib import Path


class RecipeCosterFrontendContractTests(unittest.TestCase):
    def test_recipe_coster_frontend_posts_to_costing_api(self):
        js = Path("static/js/recipe_coster/recipe_coster.js").read_text(encoding="utf-8")
        self.assertIn("fetch('/api/v1/recipes/costing'", js)
        self.assertIn("'X-CSRFToken'", js)

    def test_ingredients_modal_search_sends_supplier_param(self):
        js = Path("static/js/recipe_coster/ingredients_modal.js").read_text(encoding="utf-8")
        html = Path("templates/recipe/recipe_coster/modals/ingredients_modal.html").read_text(encoding="utf-8")

        self.assertIn("id=\"supplierFilter\"", html)
        self.assertIn("<select id=\"supplierFilter\"", html)
        self.assertIn("sessionStorage.setItem(SUPPLIER_STORAGE_KEY", js)
        self.assertIn("&supplier=${encodeURIComponent(normalizedSupplier)}", js)


if __name__ == "__main__":
    unittest.main()
