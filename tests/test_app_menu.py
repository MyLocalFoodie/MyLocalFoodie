"""Every page shares one menu: beside the page on wide screens, and a bottom bar with a slide-in menu on phones."""
import re
from pathlib import Path

import pytest

from app import create_app

ROOT = Path(__file__).parents[1]
LAYOUTS = ["base/main.html", "base/dashboard_base.html", "base/resources_base.html"]
LABELS = ["Dashboard", "Maestro", "Recipes", "Menu development", "Ordering", "Allergens", "Rosters", "Staff",
          "Staff directory", "Payslips", "Job descriptions", "Takings", "Costs", "Reporting", "Resources", "Onboarding", "Notes", "Google"]


@pytest.fixture(scope="module")
def app():
    return create_app("testing")


@pytest.fixture
def client(app):
    return app.test_client()


def menus(client, path):
    response = client.get(path)
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    found = {}
    for name in ("side", "drawer", "bar"):
        block = re.search(rf'<nav class="app-menu-{name}".*?</nav>', page, re.S)[0]
        found[name] = [(bool(current), label.strip()) for current, label in
                       re.findall(r'<a href="[^"]+" class="app-menu-link"( aria-current="page")?>.*?</svg>([^<]+)</a>', block, re.S)]
    return found


@pytest.mark.parametrize("path, current", [
    ("/home", "Dashboard"), ("/maestro-chat", "Maestro"), ("/recipes", "Recipes"), ("/menu-development", "Menu development"),
    ("/menu-dev/recipe-generator", "Recipes"), ("/menu-dev/menu-planner", "Menu development"), ("/rosters", "Rosters"), ("/timesheets", "Rosters"), ("/staff", "Staff"), ("/payslips", "Payslips"), ("/takings", "Takings"), ("/costs", "Costs"),
    ("/resources", "Resources"), ("/allergen-database", "Allergens"), ("/settings/preferences", None),
])
def test_every_page_has_the_whole_menu_and_marks_where_you_are(client, path, current):
    found = menus(client, path)
    for name in ("side", "drawer"):
        assert [label for _, label in found[name]] == LABELS
        assert [label for marked, label in found[name] if marked] == ([current] if current else [])
    assert [label for _, label in found["bar"]] == ["Home", "Recipes", "Rosters", "Maestro"]


@pytest.mark.parametrize("path", ["/home", "/recipes", "/resources"])
def test_settings_and_logout_are_in_the_menu(client, path):
    page = client.get(path).get_data(as_text=True)
    for link in ("/settings/profile", "/settings/preferences", "/settings/security", "/auth/logout"):
        assert page.count(f'href="{link}"') >= 2, link


@pytest.mark.parametrize("name", LAYOUTS)
def test_layouts_share_the_menu_instead_of_copying_it(name):
    page = (ROOT / "templates" / name).read_text(encoding="utf-8")
    assert page.count('components/_app_menu.html') == page.count('components/_app_header.html') == 1
    assert "nav-link-hover" not in page and "<dialog" not in page


def test_a_name_with_quotes_cannot_break_the_page(client):
    with client.session_transaction() as session:
        session["user"] = {"preferred_name": "O'Neil\"</script><b>", "venue_name": "The <i>Anchor</i>"}
    for path in ("/home", "/rosters", "/resources"):
        page = client.get(path).get_data(as_text=True)
        assert "</script><b>" not in page and "<i>Anchor" not in page
        assert "The &lt;i&gt;Anchor" in page


def test_fonts_come_from_the_app():
    css = (ROOT / "static/css/fonts.css").read_text(encoding="utf-8")
    for file in re.findall(r"url\('/static/([^']+)'\)", css.split("/* If you serve")[0]):
        assert (ROOT / "static" / file).is_file(), file
    for path in [*(ROOT / "templates").rglob("*.html"), *(ROOT / "static/css").glob("*.css")]:
        text = path.read_text(encoding="utf-8")
        assert "Playfair" not in text and "family=Roboto" not in text and "'Roboto'" not in text, path
