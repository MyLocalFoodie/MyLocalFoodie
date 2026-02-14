import unittest
from pathlib import Path


class RecipeCosterFrontendContractTests(unittest.TestCase):
    def test_recipe_coster_frontend_posts_to_costing_api(self):
        js = Path("static/js/recipe_coster/recipe_coster.js").read_text(encoding="utf-8")
        self.assertIn("fetch('/api/v1/recipes/costing'", js)


if __name__ == "__main__":
    unittest.main()
