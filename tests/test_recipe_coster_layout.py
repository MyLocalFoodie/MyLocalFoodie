"""The Recipe Coster fits a phone, and doesn't repeat the logo that's already in the header."""
import re
from pathlib import Path

import pytest

from app import create_app

ROOT = Path(__file__).parents[1]
CSS = ROOT / "static/css/recipe_coster.css"


@pytest.fixture(scope="module")
def page():
    return create_app("testing").test_client().get("/menu-dev/recipe-coster").get_data(as_text=True)


def test_the_logo_is_only_in_the_header(page):
    assert page.count('class="app-logo"') == page.split('<main')[0].count('class="app-logo"')
    assert "Recipe Coster</h1>" in page.split("<main")[1]


def test_column_widths_are_not_set_in_ways_the_page_blocks(page):
    # The security policy ignores style="", so widths set that way never applied
    assert 'style="' not in page.split("<main")[1].split("<!-- Include Modal")[0]
    css = CSS.read_text(encoding="utf-8")
    assert len(re.findall(r"#recipeTable th:nth-child\(\d\)", css)) == 4


def test_the_form_is_not_a_scrolling_box_inside_a_scrolling_page(page):
    assert "left-panel-scroll" not in page and "sticky top-24" not in page
    assert ".panel { max-height: none; }" in (ROOT / "static/css/app_shell.css").read_text(encoding="utf-8")


def test_cost_summary_uses_the_whole_width_on_phones(page):
    assert "w-[45%]" not in page and "w-[90%]" not in page


def test_add_buttons_look_like_buttons(page):
    for name in ("openIngredientsModal", "openInstructionsModal"):
        assert "button-plain" in re.search(rf'<button[^>]*id="{name}"[^>]*>', page)[0]


def test_example_text_is_not_shown_as_if_it_were_the_recipe(page):
    assert "placeholder title" not in page.lower() and "placeholder description" not in page.lower()


def test_what_is_left_after_costs_is_called_profit(page):
    # The script works out menu value x yield - recipe cost
    row = re.search(r'<tr[^>]*>(?:(?!</tr>).)*id="revenue-display"', page, re.S)[0]
    assert "Gross profit" in row and "Generated revenue" not in page
