"""The allergen and tag lists that ship with the app, and loading them."""
import mongomock
import pytest

from app.models.allergens.allergens_models import Allergen
from app.models.tags.tags_models import Tag
from app.scripts.resources.load_reference_data import OLD_NAMES, load_allergens, load_tags, read

ALLERGENS, TAGS = read("allergens.json"), read("tags.json")


@pytest.fixture
def db():
    return mongomock.MongoClient()["reference"]


@pytest.mark.parametrize("allergen", ALLERGENS, ids=lambda a: a["slug"])
def test_each_allergen_is_complete(allergen):
    Allergen(**allergen).validate()
    assert allergen["severity"] == allergen["severityMatrix"]["severityLevel"]
    actions = {level: " ".join(steps["action"]) for level, steps in allergen["severityMatrix"]["emergencyActions"].items()}
    assert set(actions) == {"mildSymptoms", "moderateSymptoms", "severeSymptoms"}
    assert "adrenaline" in actions["severeSymptoms"] and "emergency services" in actions["severeSymptoms"]


def test_every_allergen_that_must_be_declared_in_australia_is_there():
    declared = {"wheat", "barley", "oats", "rye", "fish", "crustacean shellfish", "molluscan shellfish", "egg", "milk",
                "lupin", "peanut", "soy (soybeans)", "sesame", "sulphites", "almond", "brazil nut", "cashew", "hazelnut",
                "macadamia nut", "pecan", "pine nut", "pistachio", "walnut"}
    assert declared <= {a["ingredient"].lower() for a in ALLERGENS}


def test_names_are_unique():
    names = [a["ingredient"].lower() for a in ALLERGENS]
    assert len(set(names)) == len({a["slug"] for a in ALLERGENS}) == len(names)
    assert set(OLD_NAMES) <= set(names)
    assert len({(t["name"].lower(), t["type"]) for t in TAGS}) == len(TAGS)


def test_common_diets_are_in_the_tag_list():
    assert {"vegan", "vegetarian", "dairy-free"} <= {t["name"] for t in TAGS if t["type"] == "Dietary"}


@pytest.mark.parametrize("tag", TAGS, ids=lambda t: t["slug"])
def test_each_tag_is_valid(tag):
    Tag(name=tag["name"], type=tag["type"]).validate()
    assert tag["name"] == tag["name"].lower()


def test_nothing_is_saved_unless_asked(db):
    assert len(load_allergens(db)["added"]) == len(ALLERGENS)
    assert len(load_tags(db)["added"]) == len(TAGS)
    assert db.allergens.count_documents({}) == db.tags.count_documents({}) == 0


def test_loading_twice_adds_nothing_new(db):
    for _ in range(2):
        allergens, tags = load_allergens(db, save=True), load_tags(db, save=True)
    assert allergens["added"] == tags["added"] == allergens["not in the list"] == []
    assert db.allergens.count_documents({"is_active": True}) == len(ALLERGENS)
    assert db.tags.count_documents({}) == len(TAGS)


def test_existing_records_are_kept_and_only_refreshed_when_asked(db):
    db.allergens.insert_many([
        {"_id": 1, "ingredient": "Almonds", "severity": "High", "img_url": "mine.png", "is_active": False},
        {"_id": 2, "ingredient": "milk", "severity": "Low"},
        {"_id": 3, "ingredient": "Tomatoes"}])
    result = load_allergens(db, save=True)
    assert result["left alone"] == ["Almond", "Milk"] and result["not in the list"] == ["Tomatoes"]
    assert db.allergens.find_one({"_id": 2}) == {"_id": 2, "ingredient": "milk", "severity": "Low"}

    assert "Almond" in load_allergens(db, save=True, update=True)["updated"]
    almond = db.allergens.find_one({"_id": 1})
    assert (almond["ingredient"], almond["severity"], almond["img_url"], almond["is_active"]) == (
        "Almond", "HIGH", "mine.png", False)
    assert db.allergens.find_one({"_id": 3}) == {"_id": 3, "ingredient": "Tomatoes"}
    assert db.allergens.count_documents({}) == len(ALLERGENS) + 1


def test_old_names_still_find_the_food(client, allergen_collection):
    allergen_collection.insert_one({"ingredient": "Kiwis", "is_active": True})
    load_allergens(allergen_collection.database, save=True, update=True)
    for name, old in OLD_NAMES.items():
        found = client.get(f"/api/v1/allergen-search?search_query={old}").get_json()["items"]
        assert name in [a["ingredient"].lower() for a in found]


def test_search_finds_other_names(client, allergen_collection):
    allergen_collection.insert_many([{**a, "is_active": True} for a in ALLERGENS])
    found = client.get("/api/v1/allergen-search?search_query=ovalbumin").get_json()["items"]
    assert [a["ingredient"] for a in found] == ["Egg"]
    assert client.get("/api/v1/allergen-search?severity=Medium").get_json()["total"] == 10
