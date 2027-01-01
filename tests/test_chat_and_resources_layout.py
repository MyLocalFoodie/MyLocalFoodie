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


@pytest.mark.parametrize("path, current", [("/resources/", "Home"), ("/resources/restaurant/wines/", "Restaurant")])
def test_resource_bar_marks_where_you_are(client, path, current):
    tabs = re.findall(r'<a class="resource-tab"[^>]*?( aria-current="\w+")?>.*?<span>(\w+)</span>', _page(client, path), re.S)
    assert len(tabs) == 8
    assert [label for marked, label in tabs if marked] == [current]


@pytest.mark.parametrize("query, title, link", [
    ("wine", "Red Wines", "/resources/restaurant/wines/red"),
    ("PINOT noir", "Red Wines", "/resources/restaurant/wines/red"),
    ("cooking", "Cooking Methods", "/resources/kitchen/cooking_methods"),
])
def test_resource_search_finds_pages(client, query, title, link):
    page = _page(client, f"/resources/search?q={query}")
    assert title in page and f'href="{link}"' in page


def test_resource_search_without_results_or_a_query(client):
    assert "No results for" in _page(client, "/resources/search?q=zzzz")
    assert "What are you looking for?" in _page(client, "/resources/search?q=%20")
    assert "<script>x" not in _page(client, "/resources/search?q=<script>x")
