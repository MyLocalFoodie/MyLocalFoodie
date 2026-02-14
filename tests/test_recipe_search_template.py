from pathlib import Path


def test_recipe_search_template_uses_existing_controller_module():
    template = Path("templates/recipe/recipe_search/search.html").read_text(encoding="utf-8")

    assert "js/recipe_search/index.js" in template
    assert "js/recipe_search/search.js" not in template
