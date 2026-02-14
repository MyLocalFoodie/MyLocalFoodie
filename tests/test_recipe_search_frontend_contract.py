from pathlib import Path


def test_recipe_search_frontend_has_v1_and_legacy_fallback_endpoints():
    js = Path("static/js/recipe_search/index.js").read_text(encoding="utf-8")

    assert '/api/v1/recipes/search/global' in js
    assert '/api/v1/recipes/search/mine' in js
    assert '/api/v1/recipes/search/venue' in js

    assert '/api/global_recipes' in js
    assert '/api/user_recipes' in js
