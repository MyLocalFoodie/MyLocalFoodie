"""Recipes: the My, venue and global lists, and who can edit or remove a recipe."""
import json
import re
from datetime import datetime
from html import unescape

import pytest
from tests.support.database import connect_mock
from mongoengine import disconnect

from app import create_app
from app.models.recipe.recipe_models import Recipe

API = "/api/v1/recipes"


def person(payroll_id, level, venue="V1", area="KITCHEN", department="BOH", **extra):
    return {"payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id.title(),
            "last_name": "Test", "role_id": f"{department}-{level}-201", "venue_id": venue,
            "venue_name": f"Venue {venue}", "work_area_id": area, "work_area_name": area.title(), **extra}


STAFF = {p["payroll_id"]: p for p in [
    person("headchef", "EXE"), person("sous", "SRM"), person("manager", "MGT"), person("sub", "SDM"),
    person("partie", "DPM"),
    person("cook", "EMP"), person("cook2", "EMP"), person("barmanager", "MGT", area="BAR", department="FOH"),
    person("restaurantmanager", "SRM", area="FLOOR", department="FOH"),
    person("bartender", "EMP", area="BAR", department="FOH"),
    person("floater", "MGT", department="FOH"),  # front of house, but works in the kitchen
    person("othersous", "SRM", venue="V2"), person("gone", "EXE", status="inactive"),
]}
COSTED = {
    "title": "Pasta", "description": "Quick",
    "ingredients": [{"name": "Penne", "supplier": "Coles", "qty": 2, "ru": "kg", "ruc": 3.5,
                     "subtotal": 7, "comments": "dried"},
                    {"name": "Salt", "qty": 1, "ru": "g", "ruc": 1, "subtotal": 1, "comments": ""}],
    "instructions": "<div>1. <b>Boil</b></div><div>2. Drain</div>",
    "costing": {"recipe_cost": 8},
}


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture
def db(monkeypatch):
    disconnect()
    db = connect_mock("recipes_test")["recipes_test"]
    db.business_users.insert_many([dict(p) for p in STAFF.values()])
    monkeypatch.setattr("app.services.recipes.recipes_services._get_db", lambda: db)
    yield db
    disconnect()


@pytest.fixture
def call(flask_app, db):
    def _call(who, method, url, **kwargs):
        client = flask_app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {k: v for k, v in STAFF[who].items() if k != "status"}
        return client.open(url, method=method, **kwargs)
    return _call


@pytest.fixture
def create(call):
    def _create(who="cook", **extra):
        response = call(who, "POST", f"{API}/costing", json={**COSTED, **extra})
        assert response.status_code == 201
        return response.json["recipe_id"]
    return _create


@pytest.fixture
def titles(call):
    def _titles(who, name):
        response = call(who, "GET", f"{API}/search/{name}")
        assert response.status_code == 200
        return sorted(r["title"] for r in response.json["data"])
    return _titles


@pytest.fixture
def edit(call):
    def _edit(who, recipe_id, **changes):
        version = Recipe.find_by_id(recipe_id).updated_at.isoformat(timespec="milliseconds")
        return call(who, "PUT", f"{API}/{recipe_id}", json={"version": version, **changes})
    return _edit


def test_new_recipe_is_in_all_three_lists(create, titles):
    create()
    for name in ("mine", "venue", "global"):
        assert titles("cook", name) == ["Pasta"]
    assert titles("cook2", "mine") == []
    assert titles("cook2", "venue") == ["Pasta"]
    assert titles("othersous", "venue") == []
    assert titles("othersous", "global") == ["Pasta"]


def test_signed_out_visitors_see_nothing(create, call):
    recipe_id = create()
    for path in ("/search/global", "/search/mine", "/search/venue"):
        assert call(None, "GET", API + path).status_code == 401
    for path in ("/api/global_recipes", "/api/user_recipes"):
        assert call(None, "GET", path).status_code == 401
    for path in ("search", recipe_id, f"{recipe_id}/edit"):
        response = call(None, "GET", f"/recipes/{path}")
        assert response.status_code == 302 and "login" in response.location
    assert call(None, "PUT", f"{API}/{recipe_id}", json={}).status_code == 401
    for name in ("mine", "venue"):
        assert call(None, "DELETE", f"{API}/{recipe_id}/{name}").status_code == 401


def test_author_removes_only_from_my_recipes(create, call, titles):
    recipe_id = create()
    for who in ("cook2", "manager", "headchef"):
        assert call(who, "DELETE", f"{API}/{recipe_id}/mine").status_code == 403
    assert call("cook", "DELETE", f"{API}/{recipe_id}/mine").status_code == 200
    assert titles("cook", "mine") == []
    assert titles("cook", "venue") == titles("cook", "global") == ["Pasta"]


@pytest.mark.parametrize("who,allowed", [
    ("headchef", True), ("sous", True), ("manager", False), ("sub", False), ("cook", False),
    ("othersous", False), ("gone", False),
    ("restaurantmanager", False), ("barmanager", False)])
def test_only_senior_management_removes_from_their_venue(create, call, titles, who, allowed):
    recipe_id = create()
    assert call(who, "DELETE", f"{API}/{recipe_id}/venue").status_code == (200 if allowed else 403)
    assert titles("cook", "venue") == ([] if allowed else ["Pasta"])
    assert titles("cook", "global") == titles("cook", "mine") == ["Pasta"]


def test_kitchen_and_front_of_house_remove_only_their_own(create, call, db):
    recipe_id = create("bartender")
    assert call("headchef", "DELETE", f"{API}/{recipe_id}/venue").status_code == 403
    assert call("restaurantmanager", "DELETE", f"{API}/{recipe_id}/venue").status_code == 200
    # Without the author's staff record, it goes by where the recipe was made
    recipe_id = create("cook")
    db.business_users.delete_one({"payroll_id": "cook"})
    assert call("restaurantmanager", "DELETE", f"{API}/{recipe_id}/venue").status_code == 403
    assert call("headchef", "DELETE", f"{API}/{recipe_id}/venue").status_code == 200


def test_nothing_removes_from_global(create, call, titles):
    recipe_id = create()
    call("cook", "DELETE", f"{API}/{recipe_id}/mine")
    call("headchef", "DELETE", f"{API}/{recipe_id}/venue")
    assert call("headchef", "DELETE", f"{API}/{recipe_id}/global").status_code == 404
    assert call("headchef", "DELETE", f"{API}/{recipe_id}").status_code == 405
    assert titles("othersous", "global") == ["Pasta"]


def test_author_edit_changes_every_list(create, edit, titles, db):
    recipe_id = create()
    assert edit("cook", recipe_id, title="Penne").status_code == 200
    for name in ("mine", "venue", "global"):
        assert titles("cook", name) == ["Penne"]
    assert [r["title"] for r in db.global_recipes.find()] == ["Penne"]


@pytest.mark.parametrize("who,author,allowed", [
    ("manager", "cook", True), ("sub", "cook", False), ("partie", "cook", True), ("partie", "sub", True), ("sous", "cook", True), ("sous", "manager", True),
    ("cook2", "cook", False), ("barmanager", "cook", False), ("othersous", "cook", False),
    ("restaurantmanager", "cook", False), ("floater", "cook", False), ("headchef", "bartender", False),
    ("sous", "bartender", False), ("barmanager", "bartender", True), ("restaurantmanager", "bartender", True),
    ("gone", "cook", False), ("sub", "manager", False), ("manager", "sous", False)])
def test_who_can_edit_someone_elses_recipe(create, edit, call, who, author, allowed):
    recipe_id = create(author)
    assert edit(who, recipe_id, title="New").status_code == (200 if allowed else 403)
    assert call(who, "GET", f"/recipes/{recipe_id}/edit").status_code == (200 if allowed else 403)
    assert Recipe.find_by_id(recipe_id).title == ("New" if allowed else "Pasta")


def test_manager_edit_keeps_the_authors_version(create, edit, call, titles, db):
    recipe_id = create()
    assert edit("manager", recipe_id, title="Better pasta").status_code == 200
    assert titles("cook", "venue") == titles("cook", "global") == ["Better pasta"]
    assert titles("cook", "mine") == ["Better pasta", "Pasta"]
    assert titles("manager", "mine") == []
    assert [r["title"] for r in db.global_recipes.find()] == ["Better pasta"]

    own, shared = Recipe.objects.get(personal_copy=True), Recipe.find_by_id(recipe_id)
    assert own.ingredients == COSTED["ingredients"]
    assert {own.payroll_id, shared.payroll_id} == {"cook"}
    assert {own.linking_id, shared.linking_id} == {"L-cook"}
    assert shared.edited_by_name == "Manager Test"

    # Only the author can see or change their own version
    assert call("cook", "GET", f"/recipes/{own.recipe_id}").status_code == 200
    for who in ("manager", "headchef"):
        assert call(who, "GET", f"/recipes/{own.recipe_id}").status_code == 404
        assert edit(who, own.recipe_id, title="x").status_code == 404
        assert call(who, "DELETE", f"{API}/{own.recipe_id}/venue").status_code == 404
    assert edit("cook", own.recipe_id, title="Still mine").status_code == 200
    assert titles("cook", "global") == ["Better pasta"]

    # A second manager edit has no new work by the author to keep
    assert edit("sous", recipe_id, title="Best pasta").status_code == 200
    assert titles("cook", "mine") == ["Best pasta", "Still mine"]
    # But their own later changes are kept as well
    assert edit("cook", recipe_id, title="My turn").status_code == 200
    assert edit("sous", recipe_id, title="Final").status_code == 200
    assert titles("cook", "mine") == ["Final", "My turn", "Still mine"]


def test_manager_edit_does_not_bring_back_a_removed_recipe(create, edit, call, titles):
    recipe_id = create()
    call("cook", "DELETE", f"{API}/{recipe_id}/mine")
    assert edit("manager", recipe_id, title="New").status_code == 200
    assert titles("cook", "mine") == []


def test_managers_cannot_edit_once_off_the_venue_list(create, edit, call):
    recipe_id = create()
    call("sous", "DELETE", f"{API}/{recipe_id}/venue")
    assert edit("manager", recipe_id, title="New").status_code == 403
    assert edit("cook", recipe_id, title="New").status_code == 200


def test_editing_ingredients_keeps_costs_that_still_apply(create, edit):
    recipe_id = create()
    row = {"row": 0, "name": "Penne", "quantity": "3", "unit": "kg", "notes": "dried"}
    salt = {"row": 1, "name": "Salt", "quantity": "1", "unit": "g", "notes": "fine"}
    assert edit("cook", recipe_id, ingredients=[salt]).status_code == 200
    recipe = Recipe.find_by_id(recipe_id)
    assert recipe.ingredients == [{**COSTED["ingredients"][1], "comments": "fine"}]
    assert recipe.costing == {"recipe_cost": 8, "out_of_date": True}

    recipe_id = create()
    assert edit("cook", recipe_id, ingredients=[row, {"name": "Oil", "quantity": "a dash"}]).status_code == 200
    assert Recipe.find_by_id(recipe_id).ingredients == [
        {**COSTED["ingredients"][0], "qty": 3, "subtotal": 10.5}, {"name": "Oil", "qty": "a dash"}]

    recipe_id = create()
    assert edit("cook", recipe_id, ingredients=[{**row, "name": "Rigatoni", "quantity": "2"}, salt]).status_code == 200
    assert Recipe.find_by_id(recipe_id).ingredients[0] == {
        "name": "Rigatoni", "qty": 2, "ru": "kg", "comments": "dried"}


def test_saving_the_form_unchanged_changes_no_content(create, edit, flask_app, call):
    from app.services.recipes.recipes_services import RecipesService
    recipe_id = create()
    before = Recipe.find_by_id(recipe_id)
    form = RecipesService("cook").to_form(before)
    assert (form["instructions"], form["numbered"]) == (["Boil", "Drain"], True)
    assert call("cook", "PUT", f"{API}/{recipe_id}", json=form).status_code == 200
    after = Recipe.find_by_id(recipe_id)
    for field in ("ingredients", "instructions", "costing", "title", "description"):
        assert getattr(after, field) == getattr(before, field)
    # The form is now out of date
    assert call("cook", "PUT", f"{API}/{recipe_id}", json=form).status_code == 409


@pytest.mark.parametrize("who", ["cook", "manager"])
def test_two_people_saving_at_once(create, edit, db, monkeypatch, who):
    """The other save lands after this one has checked the version."""
    recipe_id = create()
    save = Recipe.save

    def save_second(self, *args, **kwargs):
        if self.recipe_id == recipe_id:
            db.recipes.update_one({"recipe_id": recipe_id}, {"$set": {
                "title": "First", "updated_at": datetime(2030, 1, 1)}})
        return save(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Recipe, "save", save_second)
        assert edit(who, recipe_id, title="Second").status_code == 409
    assert [r.title for r in Recipe.objects] == ["First"]
    assert [r["title"] for r in db.global_recipes.find()] == ["Pasta"]


def test_recipe_without_an_update_time_can_be_edited(db, call):
    db.recipes.insert_one({"recipe_id": "old", "title": "Old", "payroll_id": "cook", "venue_id": "V1"})
    assert call("cook", "PUT", f"{API}/old", json={"version": "", "title": "New"}).status_code == 200
    assert Recipe.find_by_id("old").title == "New"


def test_instructions_are_saved_in_the_recipes_own_format(create, edit, db):
    recipe_id = create()
    assert edit("cook", recipe_id, instructions=["Boil <b>", " ", "Serve"]).status_code == 200
    assert Recipe.find_by_id(recipe_id).instructions == [
        {"content": "<div>1. Boil &lt;b&gt;</div><div>2. Serve</div>"}]
    recipe_id = create(instructions="<div>For the sauce:</div><div>1. Stir</div>")
    assert edit("cook", recipe_id, instructions=["For the sauce:", "1. Whisk"]).status_code == 200
    assert Recipe.find_by_id(recipe_id).instructions == [
        {"content": "<div>For the sauce:</div><div>1. Whisk</div>"}]
    db.recipes.update_one({"recipe_id": recipe_id}, {"$set": {"instructions": [{"step": "Mix", "time": "5 min"}]}})
    assert edit("cook", recipe_id, instructions=["Mix", "Bake"]).status_code == 200
    assert Recipe.find_by_id(recipe_id).instructions == [{"step": "Mix", "time": "5 min"}, {"step": "Bake"}]


def test_editing_times_and_servings(create, edit):
    recipe_id = create()
    assert edit("cook", recipe_id, prep_time=10, cook_time=None).status_code == 200
    recipe = Recipe.find_by_id(recipe_id)
    assert (recipe.prep_time, recipe.cook_time, recipe.costing) == (10, None, {"recipe_cost": 8})
    assert edit("cook", recipe_id, servings=4).status_code == 200
    recipe = Recipe.find_by_id(recipe_id)
    assert (recipe.servings, recipe.costing["out_of_date"]) == (4, True)


def test_editing_labels(create, edit, call):
    recipe_id = create()
    assert edit("cook", recipe_id, tags=["Quick", " quick ", "", "Winter"], dietary=["keto", "vegan"],
                difficulty="Hard").status_code == 200
    recipe = Recipe.find_by_id(recipe_id)
    assert (recipe.tags, recipe.dietary, recipe.difficulty) == (["quick", "winter"], ["keto", "vegan"], "Hard")
    page = call("cook", "GET", f"/recipes/{recipe_id}/edit").get_data(as_text=True)
    assert page.count(" selected") == 1
    assert edit("cook", recipe_id, tags=[], dietary=[], difficulty="").status_code == 200
    recipe = Recipe.find_by_id(recipe_id)
    assert (recipe.tags, recipe.dietary, recipe.difficulty) == ([], [], None)


def test_older_labels_can_be_kept(create, edit, db):
    recipe_id = create()
    db.recipes.update_one({"recipe_id": recipe_id}, {"$set": {"dietary": ["Vegan", "100% halal"], "difficulty": "Expert"}})
    assert edit("cook", recipe_id, dietary=["100% halal", "Vegan"], difficulty="Expert").status_code == 200
    recipe = Recipe.find_by_id(recipe_id)
    assert (recipe.dietary, recipe.difficulty) == (["vegan", "100% halal"], "Expert")
    assert edit("cook", recipe_id, dietary=["100% kosher"]).status_code == 400


def test_coster_tags_are_saved_by_name(create):
    # The tag box sends what it knows about each tag
    recipe_id = create(tags=[{"name": "Gluten-Free", "type": "Dietary", "_id": "1"}, {"name": "House special"}, "quick"])
    assert Recipe.find_by_id(recipe_id).tags == ["gluten-free", "house special", "quick"]


def test_older_recipes_show_labels_in_lower_case(create, call, db):
    recipe_id = create()
    db.recipes.update_one({"recipe_id": recipe_id}, {"$set": {"tags": ["Spicy", "spicy"], "dietary": ["Vegan"]}})
    for path in ("", "/edit"):
        page = call("cook", "GET", f"/recipes/{recipe_id}{path}").get_data(as_text=True)
        assert "spicy" in page and "vegan" in page and "Spicy" not in page and "Vegan" not in page


@pytest.mark.parametrize("wanted,found", [
    (["VEGAN"], ["Old", "Generated"]), (["vegan"], ["Old", "Generated"]), (["Quick"], ["Fast"]),
    (["quick", "vegan"], []), (["quick", "spicy"], ["Fast"]), (["veg"], []), ([".*"], [])])
def test_tag_filter_ignores_capitals_and_finds_dietary_labels(create, call, db, wanted, found):
    """A recipe must have every chosen label, so "vegan" and "gluten-free" never shows one that is only vegan."""
    create(title="Old")
    db.recipes.update_one({"title": "Old"}, {"$set": {"tags": ["Vegan"]}})  # saved before tags were lower case
    create(title="Generated")
    db.recipes.update_one({"title": "Generated"}, {"$set": {"dietary": ["vegan"]}})
    create(title="Fast", tags=["QUICK", "spicy"])
    for which in ("global", "mine", "venue"):
        response = call("cook", "GET", f"{API}/search/{which}", query_string={"tags[]": wanted})
        assert sorted(r["title"] for r in response.json["data"]) == sorted(found)


@pytest.fixture
def search(call):
    def _search(who="cook", which="global", **params):
        response = call(who, "GET", f"{API}/search/{which}", query_string=params)
        assert response.status_code == 200
        return response.json["data"]
    return _search


@pytest.mark.parametrize("q,found", [
    ("lem", ["Lemon tart"]), ("TART lemon", ["Lemon tart"]), ("vegan", ["Soup"]), ("italian", ["Soup"]),
    ("lemon soup", []), (".*", []), ("", ["Soup", "Lemon tart"])])
def test_search_finds_part_words_in_names_and_tags(create, db, search, q, found):
    create(title="Lemon tart")
    create(title="Soup")
    db.recipes.update_one({"title": "Soup"}, {"$set": {"dietary": ["vegan"], "cuisine": "Italian"}})
    assert [r["title"] for r in search(q=q)] == found


def test_category_uses_the_saved_one_or_else_the_tags(create, db, search):
    create(title="Tagged", tags=["dessert"])
    create(title="Saved")
    create(title="Saved as a side", tags=["dessert"])
    db.recipes.update_one({"title": "Saved"}, {"$set": {"meal_type": "dessert"}})
    db.recipes.update_one({"title": "Saved as a side"}, {"$set": {"meal_type": "side"}})
    assert sorted(r["title"] for r in search(category="dessert")) == ["Saved", "Tagged"]
    assert [r["title"] for r in search(category="side")] == ["Saved as a side"]
    assert search(category="nonsense") == []


def test_sorting(create, db, search):
    for title, minutes in (("banana bread", 60), ("Apple pie", None), ("Coleslaw", 10)):
        create(title=title)
        db.recipes.update_one({"title": title}, {"$set": {"prep_time": minutes}})
    names = lambda sort, **extra: [r["title"] for r in search(sort=sort, **extra)]
    assert names("title") == ["Apple pie", "banana bread", "Coleslaw"]
    assert names("quickest") == ["Coleslaw", "banana bread", "Apple pie"]  # no time given goes last
    assert names("quickest", page_size=1, page=2) == ["banana bread"]
    assert names("newest") == ["Coleslaw", "Apple pie", "banana bread"]


def test_search_only_sends_costs_to_people_who_can_edit(create, call, db):
    recipe_id = create(tags=["quick"])
    db.recipes.update_one({"recipe_id": recipe_id}, {"$set": {
        "costing": {"total_cost": 12, "cost_per_serving": 3}, "prep_time": 10, "cook_time": 15, "servings": 4}})
    for who, cost in {"cook": 3, "manager": 3, "cook2": None, "restaurantmanager": None, "othersous": None}.items():
        response = call(who, "GET", f"{API}/search/global")
        assert response.json["data"][0]["cost_per_serving"] == cost
        assert "costing" not in response.get_data(as_text=True) and "Penne" not in response.get_data(as_text=True)
    found = call("cook2", "GET", f"{API}/search/venue").json["data"][0]
    assert (found["minutes"], found["servings"], found["tags"], found["by"]) == (25, 4, ["quick"], "Cook Test")
    assert call("othersous", "GET", f"{API}/search/global").json["data"][0]["by"] == "Venue V1"
    db.recipes.update_one({"recipe_id": recipe_id}, {"$set": {"costing.out_of_date": True}})
    assert call("cook", "GET", f"{API}/search/mine").json["data"][0]["cost_per_serving"] is None


def test_old_global_address_has_no_costs(create, call, db, monkeypatch):
    create()
    monkeypatch.setattr("app.routes.search.recipe_search.recipeSearch_routes._get_db", lambda: db)
    page = call("cook2", "GET", "/api/global_recipes").get_data(as_text=True)
    assert "Penne" in page
    assert not any(word in page for word in ("recipe_cost", '"ruc"', "subtotal"))


def test_category_can_be_set_on_the_edit_page(create, call, edit):
    recipe_id = create()
    assert edit("cook", recipe_id, meal_type="dessert").status_code == 200
    assert '<option value="dessert" selected>' in call("cook", "GET", f"/recipes/{recipe_id}/edit").get_data(as_text=True)
    assert edit("cook", recipe_id, meal_type="").status_code == 200
    assert not Recipe.find_by_id(recipe_id).meal_type


@pytest.mark.parametrize("path", ["/recipes", "/recipes/search", "/menu-dev/recipe-search"])
def test_recipes_page(call, path):
    page = call("cook", "GET", path).get_data(as_text=True)
    for text in ('id="recipe-search-input"', 'data-list="mine"', 'value="dessert"', 'value="gluten-free"',
                 "/menu-dev/recipe-generator", "/menu-dev/recipe-coster", "js/recipe_search/index.js"):
        assert text in page


def test_edit_page_has_the_costers_tag_box(create, call, db):
    recipe_id = create(tags=["quick"])
    db.recipes.update_one({"recipe_id": recipe_id}, {"$set": {"dietary": ["vegan"]}})
    page = call("cook", "GET", f"/recipes/{recipe_id}/edit").get_data(as_text=True)
    assert "js/components/tags/_tags_search.js" in page and 'id="source-tag-suggestions"' in page
    assert 'type="checkbox" name="dietary"' not in page
    assert json.loads(unescape(re.search(r'id="source-tags-hidden"[^>]*value="([^"]*)"', page)[1])) == [
        {"name": "vegan", "type": "Dietary"}, {"name": "quick"}]


def test_costs_only_show_to_people_who_can_edit(create, call):
    recipe_id = create()
    for who, shown in {"cook": True, "manager": True, "cook2": False, "restaurantmanager": False}.items():
        page = call(who, "GET", f"/recipes/{recipe_id}").get_data(as_text=True)
        assert ("$8.00" in page, "($7.00)" in page) == (shown, shown)


@pytest.mark.parametrize("changes", [
    {"title": " "}, {"title": 5}, {"title": "x" * 201}, {"ingredients": "x"}, {"ingredients": [5]},
    {"ingredients": [{"name": ""}]}, {"ingredients": [{"name": "x"}] * 201}, {"instructions": "x"},
    {"instructions": [5]}, {"servings": 0}, {"servings": 1.5}, {"prep_time": "5"}, {"cook_time": True},
    {"tags": "x"}, {"tags": [5]}, {"tags": ["x" * 65]}, {"tags": [str(i) for i in range(21)]},
    {"dietary": "vegan"}, {"dietary": ["<b>"]}, {"dietary": [{}]}, {"difficulty": "Expert"}, {"difficulty": 5},
    {"meal_type": "brunch"}, {"meal_type": 5}])
def test_bad_edits_are_refused(create, edit, changes):
    recipe_id = create()
    assert edit("manager", recipe_id, **changes).status_code == 400
    assert Recipe.objects.count() == 1


def test_recipe_page_offers_only_what_the_person_can_do(create, call):
    recipe_id = create()
    expected = {"cook": (True, True, False), "manager": (True, False, False),
                "headchef": (True, False, True), "cook2": (False, False, False)}
    for who, shown in expected.items():
        page = call(who, "GET", f"/recipes/{recipe_id}").get_data(as_text=True)
        assert (f"/recipes/{recipe_id}/edit" in page, 'data-remove="mine"' in page,
                'data-remove="venue"' in page) == shown
    assert call("cook", "GET", "/recipes/missing").status_code == 404
    assert call("cook", "DELETE", f"{API}/missing/mine").status_code == 404


def test_recipes_saved_before_these_rules_still_show(db, titles):
    db.recipes.insert_one({"recipe_id": "old", "title": "Old", "payroll_id": "cook", "venue_id": "V1"})
    for name in ("mine", "venue", "global"):
        assert titles("cook", name) == ["Old"]


def test_old_search_address_only_returns_your_own(flask_app, call, db, monkeypatch):
    db.user_recipes.insert_many([{"title": "Mine", "user_id": "cook"}, {"title": "Theirs", "user_id": "cook2"}])
    monkeypatch.setattr("app.routes.search.recipe_search.recipeSearch_routes._get_db", lambda: db)
    page = call("cook", "GET", "/api/user_recipes").get_data(as_text=True)
    assert "Mine" in page and "Theirs" not in page
