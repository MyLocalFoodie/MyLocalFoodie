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
    assert {"side", "main", "scrim", "avatar"} <= names
    assert not [name for name in names if f'id="maestro-{name}"' not in page]


def test_every_agent_has_an_icon_and_example_questions():
    page = (ROOT / "templates/chatbot/maestro.html").read_text(encoding="utf-8")
    script = (ROOT / "static/js/chatbot/maestro/maestro.js").read_text(encoding="utf-8")
    agents = [path.stem.replace("_", "-") for path in (ROOT / "app/services/maestro/agents").glob("*.md")]
    assert len(agents) >= 10
    for agent in agents:
        assert f"'{agent}': 'fa-" in page, agent
        assert re.search(rf"^    '?{agent}'?: \[", script, re.M), agent


def test_agents_are_picked_from_one_search_box():
    page = (ROOT / "templates/chatbot/maestro.html").read_text(encoding="utf-8")
    box = re.search(r'<input[^>]*id="maestro-find"[^>]*>', page).group(0)
    assert 'role="combobox"' in box and 'aria-controls="maestro-options"' in box
    assert 'id="maestro-options" class="maestro-options" role="listbox"' in page
    assert "maestro-agents" not in (ROOT / "static/js/chatbot/maestro/maestro.js").read_text(encoding="utf-8")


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
