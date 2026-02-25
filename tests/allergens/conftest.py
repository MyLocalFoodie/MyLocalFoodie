# tests/allergens/conftest.py
"""
Pytest fixtures for allergen feature tests.
Uses mongomock for in-memory MongoDB — never connects to a real database.
"""
import pytest
import mongomock
from mongoengine import connect, disconnect
from unittest.mock import patch


@pytest.fixture(scope="function")
def mongo_db():
    """In-memory MongoDB connection via mongomock.

    Patches MongoEngine ensure_indexes to avoid a known compatibility issue
    where mongoengine passes 'background' both as explicit kwarg and in **opts.
    """
    disconnect()
    connect(
        "test_allergens",
        host="mongodb://localhost",
        uuidRepresentation="standard",
        mongo_client_class=mongomock.MongoClient,
    )
    # Patch ensure_indexes to avoid mongomock's duplicate keyword argument issue
    with patch("mongoengine.document.Document.ensure_indexes", return_value=None):
        yield
    disconnect()


@pytest.fixture(scope="function")
def app(mongo_db):
    """Flask test application with mongomock wired in."""
    from app import create_app
    flask_app = create_app("testing")
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = False

    # Wire the mongomock client into the app's mongo manager
    import mongomock as mm
    mock_client = mm.MongoClient()
    mock_db = mock_client["test_allergens"]

    class _MockMongo:
        db = mock_db

    flask_app.mongo = _MockMongo()

    yield flask_app


@pytest.fixture(scope="function")
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture(scope="function")
def allergen_collection(app):
    """Direct access to the mongomock allergens collection."""
    return app.mongo.db["allergens"]


@pytest.fixture(scope="function")
def sample_allergens(allergen_collection):
    """Insert sample allergen documents and return inserted data."""
    docs = [
        {
            "ingredient": "Peanuts",
            "ingredient_key": "peanuts",
            "severity": "HIGH",
            "reactionType": "Direct",
            "symptoms": ["Hives", "Anaphylaxis", "Throat swelling"],
            "is_active": True,
            "img_url": "https://example.com/peanuts.jpg",
        },
        {
            "ingredient": "Milk",
            "ingredient_key": "milk",
            "severity": "MODERATE",
            "reactionType": "Direct",
            "symptoms": ["Bloating", "Diarrhoea", "Nausea"],
            "is_active": True,
            "img_url": None,
        },
        {
            "ingredient": "Shellfish",
            "ingredient_key": "shellfish",
            "severity": "HIGH",
            "reactionType": "Direct",
            "symptoms": ["Hives", "Anaphylaxis"],
            "is_active": True,
            "img_url": None,
        },
        {
            "ingredient": "Wheat",
            "ingredient_key": "wheat",
            "severity": "LOW",
            "reactionType": "Cross-Reactive",
            "symptoms": ["Bloating", "Fatigue"],
            "is_active": False,  # inactive — should be excluded from default queries
            "img_url": None,
        },
    ]
    result = allergen_collection.insert_many(docs)
    return docs
