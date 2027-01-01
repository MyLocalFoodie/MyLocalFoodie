"""Every menu link, script and stylesheet a page uses has to exist and work."""
import re
from pathlib import Path

import pytest

from app import create_app

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
# Old templates no route renders.
UNUSED = (
    "staff_management/components/_directory.html",
    "staff_management/components/employment_components/",
    "staff_management/components/personal_components/",
    "staff_management/partials/",
    "common/change_password.html",
)


def _sources():
    for path in sorted(TEMPLATES.rglob("*.html")):
        name = path.relative_to(TEMPLATES).as_posix()
        if not name.startswith(UNUSED):
            yield name, path.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def client():
    return create_app("testing").test_client()


def test_static_files_exist():
    pattern = re.compile(r"url_for\(\s*['\"]static['\"]\s*,\s*filename\s*=\s*['\"]([^'\"]+)")
    missing = [
        f"{name}: {asset}"
        for name, source in _sources()
        for asset in pattern.findall(source)
        if not (ROOT / "static" / asset).is_file()
    ]
    assert missing == []


def test_no_inline_event_handlers():
    """The security policy blocks onclick="..." and friends, so they do nothing."""
    pattern = re.compile(r"\son[a-z]+=\"", re.IGNORECASE)
    assert [name for name, source in _sources() if pattern.search(source)] == []


def test_home_menu_links_work(client):
    # The menu leads straight to most pages; the generator and suppliers are one step further in
    html = "".join(client.get(page).get_data(as_text=True) for page in ("/home", "/recipes", "/resources"))
    assert 'href="#"' not in html
    links = set(re.findall(r'<a\s[^>]*?href="(/[^"#]*)"', html))
    assert {"/allergen-database", "/staff/directory", "/menu-dev/recipe-generator",
            "/resources/suppliers/"} <= links
    broken = {u: client.get(u).status_code for u in links if "logout" not in u}
    assert {u: code for u, code in broken.items() if code >= 400} == {}


def test_menu_planner_is_reachable_and_says_it_is_not_ready(client):
    assert 'href="/menu-dev/menu-planner"' in client.get("/menu-dev/").get_data(as_text=True)
    # Old links to its tabs still work
    page = client.get("/menu-dev/menu-planner?tab=canapes")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert "The planner isn't ready yet" in html and 'href="/menu-dev/recipe-coster"' in html


def test_severity_filter_accepts_both_names_for_the_middle_level():
    from app.api.v1.features.allergen_search.bp import _build_filters

    app = create_app("testing")
    for value in ("Medium", "moderate"):
        with app.test_request_context(f"/?severity={value}&search_query=nut"):
            filters = _build_filters()
        assert re.match(filters["severity"]["$regex"], "MODERATE", re.I)
        assert re.match(filters["severity"]["$regex"], "Medium", re.I)
        assert "$text" not in str(filters)


@pytest.mark.parametrize("path, heading, invented", [
    ("/staff", "Staff", "Timesheet"), ("/settings/preferences", "Preferences", "Email notifications"),
])
def test_pages_show_nothing_made_up(client, path, heading, invented):
    page = client.get(path, follow_redirects=True).get_data(as_text=True)
    assert f'<h1 class="page-title">{heading}</h1>' in page and invented not in page


def test_allergen_names_are_never_added_as_html():
    script = (Path(__file__).parents[1] / "static/js/allergens/allergen_search.js").read_text(encoding="utf-8")
    assert "innerHTML" not in script
