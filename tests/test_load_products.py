"""The Coles product list, loading it, and finding its products."""
import mongomock
import pytest
from mongoengine import connect, disconnect

from app import create_app
from app.scripts.resources import load_products


@pytest.fixture
def collection():
    disconnect()
    yield connect("products_test", host="mongodb://localhost",
                  mongo_client_class=mongomock.MongoClient)["products_test"].products_list
    disconnect()


def test_the_list():
    products = load_products.read()
    assert len({(p["name"], p["PU"]) for p in products}) == len(products) == 160
    for p in products:
        assert p["name"] and p["PU"] and 0 < p["SUC"] < 100
        assert (p["SU"], p["RU"]) in {("kg", "g"), ("EA", "EA")}
        assert p["RUC"] == pytest.approx(p["SUC"] / (1000 if p["SU"] == "kg" else 1))
        assert set(p["category"]) <= {"Protein", "Meat", "Poultry", "Game", "Fruits"}


def test_nothing_is_saved_unless_asked(collection):
    assert len(load_products.load(collection)["added"]) == 160
    assert collection.count_documents({}) == 0


def test_loading_twice_keeps_changed_prices(collection):
    collection.insert_one({"INGREDIENT": "strawberries", "SUPPLIER": "COLES", "PU": "250g", "SUC": 1.0})
    assert load_products.load(collection, save=True)["left alone"] == ["Strawberries 250g"]
    assert load_products.load(collection, save=True)["added"] == []
    assert collection.count_documents({}) == 160
    assert collection.find_one({"INGREDIENT": "strawberries"})["SUC"] == 1.0


def test_products_can_be_searched(collection):
    app = create_app("testing")
    disconnect()
    db = connect("products_test", host="mongodb://localhost", mongo_client_class=mongomock.MongoClient)["products_test"]
    load_products.load(db.products_list, save=True)
    data = app.test_client().get("/api/v1/product-search/search?q=kangaroo&supplier=Coles").get_json()
    assert data["total"] == 9
    mince = next(p for p in data["items"] if p["name"] == "Mince Kangaroo K-Roo")
    assert (mince["PU"], mince["SUC"], mince["RU"], mince["RUC"]) == ("1kg", 14.0, "g", 0.014)
