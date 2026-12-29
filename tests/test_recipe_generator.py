"""Tests for the recipe generator API. The model call is always stubbed."""
import copy
import json
from types import SimpleNamespace

import mongomock
import pytest
from bson import ObjectId
from mongoengine import connect, disconnect

from app import create_app
from app.services.recipe_generator import recipe_generator_services as svc

URL = "/api/v1/recipes/generate"
USER = {"payroll_id": "DK-123456", "venue_id": "VEN-1", "venue_name": "Test Venue", "first_name": "Sam"}

DRAFT = {
    "dietary_conflicts": [], "title": "Tomato Pasta", "description": "Simple.", "tags": ["quick"],
    "prep_time": 10, "cook_time": 20,
    "pantry_ingredients": [{"ingredient_name": "Olive oil", "quantity": 20, "unit": "ml", "notes": "for frying"}],
    "instructions": ["Boil the pasta.", "Add the sauce."],
    "nutrition_per_serving": {"calories": 500, "protein": 15, "carbs": 80, "fat": 12.5},
    "storage_instructions": "Chill within 2 hours.",
}


@pytest.fixture
def app(monkeypatch):
    app = create_app("testing")
    disconnect()
    connect("test_recipes", host="mongodb://localhost", uuidRepresentation="standard",
            mongo_client_class=mongomock.MongoClient)
    monkeypatch.setattr(svc.RecipeGeneratorService, "_call_model",
                        staticmethod(lambda prompt: copy.deepcopy(DRAFT)))
    yield app
    from app.api.v1.features.product_search.bp import Product
    from app.models.recipe.recipe_models import Recipe
    Product.drop_collection()
    Recipe.drop_collection()
    disconnect()


@pytest.fixture
def client(app):
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user"] = USER
    return client


@pytest.fixture
def body(app):
    from app.api.v1.features.product_search.bp import Product
    pasta = Product(INGREDIENT="Pasta", RU="kg", RUC=4.0).save()
    tomato = Product(INGREDIENT="Tomato", RU="g", RUC=0.01).save()
    return {
        "ingredients": [
            {"id": str(pasta.id), "name": "Pasta", "quantity": 500, "unit": "g"},
            {"id": str(tomato.id), "name": "Tomato", "quantity": 1, "unit": "kg"},
        ],
        "servings": 4, "dietary_requirements": ["vegan"], "macro_targets": {"calories": 600},
        "cuisine_preference": "Italian", "difficulty": "Easy",
    }


@pytest.mark.parametrize("path", [URL, URL + "/save"])
def test_requires_a_staff_login(app, path):
    client = app.test_client()
    assert client.post(path, json={}).status_code == 401
    with client.session_transaction() as sess:
        sess["user"] = {"payroll_id": None}
    assert client.post(path, json={}).status_code == 403


def test_generate_returns_page_shape_with_costs(client, body):
    response = client.post(URL, json=body)
    assert response.status_code == 200
    recipe = response.get_json()
    # Same list as validateRecipeStructure() in generator.js
    for field in ("title", "description", "dietary_info", "tags", "difficulty", "prep_time", "cook_time",
                  "servings", "total_cost", "cost_per_serving", "nutrition", "ingredients",
                  "instructions", "storage_instructions"):
        assert field in recipe
    assert [i["cost"] for i in recipe["ingredients"]] == [2.0, 10.0, None]
    assert (recipe["total_cost"], recipe["cost_per_serving"]) == (12.0, 3.0)
    assert recipe["ingredients"][0]["quantity"] == 500
    assert recipe["dietary_info"] == ["vegan"]


@pytest.mark.parametrize("change", [{"unit": "cup"}, {"id": str(ObjectId())}, {"id": "nope"}])
def test_total_cost_is_null_when_an_ingredient_cannot_be_priced(client, body, change):
    body["ingredients"][0].update(change)
    recipe = client.post(URL, json=body).get_json()
    assert recipe["total_cost"] is None
    assert recipe["ingredients"][0]["cost"] is None
    assert recipe["ingredients"][1]["cost"] == 10.0


@pytest.mark.parametrize("change", [
    {"ingredients": []}, {"ingredients": "x"}, {"ingredients": [1, 2]}, {"servings": 0}, {"servings": 2.5},
    {"servings": "4"}, {"servings": True}, {"dietary_requirements": ["<b>vegan</b>"]},
    {"dietary_requirements": ["x" * 65]}, {"dietary_requirements": [str(n) for n in range(11)]},
    {"dietary_requirements": [{}]}, {"macro_targets": {"fat": -1}}, {"cuisine_preference": "Klingon"},
    {"difficulty": "x"},
])
def test_generate_rejects_bad_input(client, body, change):
    assert client.post(URL, json={**body, **change}).status_code == 400


def test_any_dietary_requirement_can_be_asked_for(client, body, monkeypatch):
    prompts = []
    monkeypatch.setattr(svc.RecipeGeneratorService, "_call_model",
                        staticmethod(lambda prompt: prompts.append(json.loads(prompt)) or copy.deepcopy(DRAFT)))
    body["dietary_requirements"] = ["Halal", " No  onion ", "halal"]
    recipe = client.post(URL, json=body).get_json()
    assert recipe["dietary_info"] == prompts[0]["dietary_requirements"] == ["halal", "no onion"]
    saved = client.post(URL + "/save", json={"recipe": recipe}).get_json()
    from app.models.recipe.recipe_models import Recipe
    assert Recipe.find_by_id(saved["recipe_id"]).dietary == ["halal", "no onion"]


def test_tags_from_the_model_are_lower_case(client, body, monkeypatch):
    monkeypatch.setattr(svc.RecipeGeneratorService, "_call_model",
                        staticmethod(lambda prompt: {**copy.deepcopy(DRAFT), "tags": ["Weeknight", "weeknight", "Pasta"]}))
    assert client.post(URL, json=body).get_json()["tags"] == ["weeknight", "pasta"]


def test_page_searches_dietary_tags_only(client):
    page = client.get("/menu-dev/recipe-generator").get_data(as_text=True)
    assert 'id="source-tags-input"' in page and 'data-tag-type="Dietary"' in page
    assert "js/components/tags/_tags_search.js" in page and "dietary-checkbox" not in page


def test_dietary_search_leaves_out_other_tags(client):
    from app.models.tags.tags_models import Tag
    Tag(name="Vegan", type="Dietary").save()
    Tag(name="Vegan Fusion", type="Cuisine").save()
    Tag._get_collection().update_one({"name": "vegan"}, {"$set": {"name": "Vegan"}})  # as older ones were saved
    found = client.get("/api/v1/tags_search/suggest?query=veg&type=Dietary").get_json()
    Tag.drop_collection()
    assert [tag["name"] for tag in found] == ["vegan"]


def test_generate_rejects_non_object(client):
    assert client.post(URL, json=[1]).status_code == 400
    assert client.post(URL, data="nope").status_code == 400


def test_dietary_conflict_is_reported(client, body, monkeypatch):
    draft = {**DRAFT, "dietary_conflicts": ["Butter is not vegan"]}
    monkeypatch.setattr(svc.RecipeGeneratorService, "_call_model", staticmethod(lambda prompt: draft))
    response = client.post(URL, json=body)
    assert response.status_code == 422
    assert "Butter is not vegan" in response.get_json()["error"]


@pytest.mark.parametrize("change", [{"instructions": []}, {"title": None}, {"pantry_ingredients": ["oil"]},
                                    {"nutrition_per_serving": None}, {"prep_time": "10"}])
def test_unusable_model_output_is_a_502(client, body, monkeypatch, change):
    monkeypatch.setattr(svc.RecipeGeneratorService, "_call_model", staticmethod(lambda prompt: {**DRAFT, **change}))
    assert client.post(URL, json=body).status_code == 502


def test_save_stores_recipe_under_the_signed_in_user(client, body, monkeypatch):
    from mongoengine import get_db
    from app.models.recipe.recipe_models import Recipe
    monkeypatch.setattr("app.services.recipes.recipes_services._get_db", get_db)  # the page looks up staff
    recipe = client.post(URL, json=body).get_json()
    recipe["payroll_id"] = "SOMEONE-ELSE"
    response = client.post(URL + "/save", json={"recipe": recipe, "user_id": "SOMEONE-ELSE"})
    assert response.status_code == 201

    saved = Recipe.find_by_id(response.get_json()["recipe_id"])
    assert (saved.payroll_id, saved.venue_name, saved.created_by) == ("DK-123456", "Test Venue", "Sam")
    assert (saved.servings, saved.prep_time, saved.difficulty) == (4, 10, "Easy")
    assert saved.ingredients[0]["name"] == "Pasta"
    assert saved.nutrition["per_serving"]["calories"] == 500
    assert saved.costing["total_cost"] == 12.0

    page = client.get(f"/recipes/{saved.recipe_id}")
    assert page.status_code == 200
    assert b"Boil the pasta." in page.data


def test_save_rejects_bad_recipe(client):
    assert client.post(URL + "/save", json={"recipe": {"title": "x"}}).status_code == 400
    assert client.post(URL + "/save", json=[]).status_code == 400


# ---- provider calls, with fake SDK clients ----
def _fake_anthropic(monkeypatch, stop_reason="end_turn"):
    import anthropic
    calls = {}

    def create(**kwargs):
        calls.update(kwargs)
        return SimpleNamespace(stop_reason=stop_reason,
                               content=[SimpleNamespace(type="text", text=json.dumps(DRAFT))])

    monkeypatch.setattr(anthropic, "Anthropic",
                        lambda **kw: SimpleNamespace(messages=SimpleNamespace(create=create)))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    return calls


def test_anthropic_is_used_when_configured(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    calls = _fake_anthropic(monkeypatch)
    assert svc.RecipeGeneratorService._call_model("{}") == DRAFT
    assert calls["output_config"]["format"]["schema"] is svc.RECIPE_SCHEMA


def test_stopped_response_is_not_used(monkeypatch):
    _fake_anthropic(monkeypatch, stop_reason="max_tokens")
    with pytest.raises(svc.RecipeGenerationError):
        svc.RecipeGeneratorService._call_model("{}")


def test_openai_is_the_fallback_provider(monkeypatch):
    import openai
    message = SimpleNamespace(tool_calls=[SimpleNamespace(function=SimpleNamespace(arguments=json.dumps(DRAFT)))])
    completions = SimpleNamespace(create=lambda **kw: SimpleNamespace(choices=[SimpleNamespace(message=message)]))
    monkeypatch.setattr(openai, "OpenAI", lambda **kw: SimpleNamespace(chat=SimpleNamespace(completions=completions)))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    assert svc.RecipeGeneratorService._call_model("{}") == DRAFT


def test_no_provider_configured(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(svc.RecipeGenerationError) as err:
        svc.RecipeGeneratorService._call_model("{}")
    assert err.value.status_code == 503
