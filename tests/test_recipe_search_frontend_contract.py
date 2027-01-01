import re
from pathlib import Path

SCRIPT = Path("static/js/recipe_search/index.js").read_text(encoding="utf-8")
PAGE = Path("templates/recipe/recipe_search/search.html").read_text(encoding="utf-8")


def test_everything_the_script_looks_up_is_on_the_page():
    ids = set(re.findall(r"\$\('([\w-]+)'\)", SCRIPT))
    assert len(ids) > 10
    assert {i for i in ids if f'id="{i}"' not in PAGE} == set()


def test_recipe_text_is_never_added_as_html():
    assert "innerHTML" not in SCRIPT and "insertAdjacentHTML" not in SCRIPT
