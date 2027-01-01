"""The Maestro page's controls, and the Resource Centre's navigation, search and carousel."""
import re
from pathlib import Path

import pytest

from app import create_app

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def app():
    return create_app("testing")


@pytest.fixture
def client(app):
    return app.test_client()


def _page(client, path):
    response = client.get(path)
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_every_maestro_control_the_script_uses_is_on_the_page():
    page = (ROOT / "templates/chatbot/maestro.html").read_text(encoding="utf-8")
    script = (ROOT / "static/js/chatbot/maestro/maestro.js").read_text(encoding="utf-8")
    names = set(re.findall(r"\$\('([\w-]+)'\)", script))
    names |= set(re.findall(r"'(\w+)'", re.search(r"= (\[[^\]]+\])\.map\(\$\)", script).group(1)))
    names |= set(re.findall(r"'(\w+)'", re.search(r"VIEWS = (\[[^\]]+\])", script).group(1)))
    assert {"side", "main", "scrim", "start", "agents", "agent", "messages"} <= names
    assert not [name for name in names if f'id="maestro-{name}"' not in page]
    assert 'id="drawer-open"' in (ROOT / "templates/components/_app_menu.html").read_text(encoding="utf-8")


def test_every_agent_has_example_questions():
    script = (ROOT / "static/js/chatbot/maestro/maestro.js").read_text(encoding="utf-8")
    agents = [path.stem for path in (ROOT / "app/services/maestro/agents").glob("*.md")]
    assert len(agents) >= 10
    for agent in agents:
        assert re.search(rf"^    '?{agent}'?: \[", script, re.M), agent


@pytest.mark.parametrize("path, back", [
    ("/resources/restaurant/", "/resources"), ("/resources/restaurant/wines/", "/resources/restaurant/"),
])
def test_resource_pages_lead_back_up(client, path, back):
    assert re.search(rf'<a class="page-link" href="{back}/?">Back to ', _page(client, path))


def test_pages_nobody_has_written_are_marked_and_not_linked(client):
    from app.routes.resources.resources_routes import resource_written

    with client.application.app_context():
        pages = {rule.rule: resource_written(rule.endpoint) for rule in client.application.url_map.iter_rules()
                 if rule.endpoint.startswith("resources.") and "GET" in rule.methods
                 and not rule.arguments and not rule.build_only}
    # What is promised has to match what each page really shows
    shown = {path: "Nobody has written this page yet" not in client.get(path, follow_redirects=True).get_data(as_text=True)
             for path in pages}
    assert pages == shown
    assert set(pages.values()) == {True, False}

    wines = _page(client, "/resources/restaurant/wines/")
    assert "Red Wines" in wines and "Not written yet" in wines
    assert 'href="/resources/restaurant/wines/red"' not in wines


def test_bar_resources_open_the_restaurant_ones(client):
    answer = client.get("/resources/bar")
    assert (answer.status_code, answer.location) == (302, "/resources/restaurant/")


@pytest.mark.parametrize("query, title, link", [
    ("wine", "Wines", "/resources/restaurant/wines/"),
    ("WINES", "Wines", "/resources/restaurant/wines/"),
    ("cooking", "Cooking Methods", "/resources/kitchen/cooking_methods"),
])
def test_resource_search_finds_pages(client, query, title, link):
    page = _page(client, f"/resources/search?q={query}")
    assert title in page and f'href="{link}"' in page


def test_resource_search_shows_unwritten_pages_without_a_link(client):
    page = _page(client, "/resources/search?q=PINOT noir")
    assert "Red Wines" in page and "Not written yet" in page
    assert 'href="/resources/restaurant/wines/red"' not in page


def test_resource_search_without_results_or_a_query(client):
    assert "No results for" in _page(client, "/resources/search?q=zzzz")
    assert "What are you looking for?" in _page(client, "/resources/search?q=%20")
    assert "<script>x" not in _page(client, "/resources/search?q=<script>x")
