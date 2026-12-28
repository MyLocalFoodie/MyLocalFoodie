"""The saved recipe page shows recipes from the Recipe Coster and the generator."""
import mongomock
import pytest
from mongoengine import connect, disconnect, get_db

from app import create_app
from app.models.recipe.recipe_models import Recipe
from app.routes.recipe.recipe_routes import html_to_lines


@pytest.fixture
def show(monkeypatch):
    app = create_app("testing")
    disconnect()
    connect("test_recipe_detail", host="mongodb://localhost", uuidRepresentation="standard",
            mongo_client_class=mongomock.MongoClient)
    monkeypatch.setattr("app.services.recipes.recipes_services._get_db", get_db)

    def _show(**fields):
        recipe_id = Recipe.from_dict({"title": "Pasta", "payroll_id": "DK-123456", **fields}).save()
        client = app.test_client()
        with client.session_transaction() as sess:
            sess["user"] = {"payroll_id": "DK-123456", "venue_id": "V1"}
        response = client.get(f"/recipes/{recipe_id}")
        assert response.status_code == 200
        return " ".join(response.get_data(as_text=True).split())

    yield _show
    Recipe.drop_collection()
    disconnect()


def test_recipe_coster_recipe(show):
    page = show(
        ingredients=[{"name": "Penne", "qty": 3, "ru": "kg", "comments": "dried"}],
        instructions=[{"content": "<div>1. Boil <b>well</b></div><div>2. Drain<br>and serve</div>"}],
    )
    assert "<strong>3</strong> kg Penne" in page
    assert "(dried)" in page
    for line in ("1. Boil well", "2. Drain", "and serve"):
        assert f'<p class="text-gray-800">{line}</p>' in page
    assert "content&#39;" not in page


def test_step_by_step_recipe(show):
    page = show(ingredients=[{"name": "Penne", "quantity": 500, "unit": "g"}],
                instructions=[{"step": "Boil the pasta.", "time": "10 min"}])
    assert "<strong>500</strong> g Penne" in page
    assert "Boil the pasta." in page
    assert "Time: 10 min" in page


def test_empty_recipe_and_no_dead_edit_link(show):
    page = show(instructions=[{"content": "<div><br></div>"}])
    assert "No ingredients listed." in page
    assert "No instructions provided." in page
    assert "/recipes/edit" not in page


def test_instruction_html_is_never_run(show):
    page = show(instructions=[{"content": "<div><img src=x onerror=alert(1)>&lt;script&gt;alert(2)&lt;/script&gt;</div>"}])
    assert "onerror" not in page
    assert "&lt;script&gt;alert(2)" in page


@pytest.mark.parametrize("html, lines", [
    ("", []), ("<div><br></div>", []), ("Plain text", ["Plain text"]),
    ("First<div>1. \u200bSecond &amp; third</div>", ["First", "1. Second & third"]),
])
def test_html_to_lines(html, lines):
    assert html_to_lines(html) == lines
