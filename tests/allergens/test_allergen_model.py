# tests/allergens/test_allergen_model.py
"""
Tests for the Allergen MongoEngine model and DAO helpers.
"""
import pytest
from mongoengine import connect, disconnect
import mongomock
from unittest.mock import patch


@pytest.fixture(autouse=True)
def _clean_mongo():
    """Provide a fresh mongomock connection for each test.

    Patches ensure_indexes to avoid mongomock compatibility issue with
    mongoengine passing 'background' as duplicate keyword argument.
    """
    disconnect()
    connect(
        "test_allergens_model",
        host="mongodb://localhost",
        uuidRepresentation="standard",
        mongo_client_class=mongomock.MongoClient,
    )
    with patch("mongoengine.document.Document.ensure_indexes", return_value=None):
        yield
    disconnect()


@pytest.mark.models
class TestAllergenModel:
    """Tests for the Allergen document model."""

    def test_allergen_creation_basic(self):
        from app.models.allergens.allergens_models import Allergen
        allergen = Allergen(ingredient="Peanuts", severity="HIGH")
        allergen.save()
        assert allergen.id is not None

    def test_clean_normalizes_ingredient_and_derives_key(self):
        from app.models.allergens.allergens_models import Allergen
        allergen = Allergen(ingredient="  Almonds  ", severity="MODERATE")
        allergen.clean()
        assert allergen.ingredient == "Almonds"
        assert allergen.ingredient_key == "almonds"

    def test_clean_strips_whitespace(self):
        from app.models.allergens.allergens_models import Allergen
        allergen = Allergen(ingredient=" Cashews ", severity="LOW")
        allergen.save()
        assert allergen.ingredient == "Cashews"
        assert allergen.ingredient_key == "cashews"

    def test_clean_empty_ingredient_clears_key(self):
        from app.models.allergens.allergens_models import Allergen
        allergen = Allergen(ingredient="")
        allergen.clean()
        assert allergen.ingredient_key is None

    def test_clean_none_ingredient_clears_key(self):
        from app.models.allergens.allergens_models import Allergen
        allergen = Allergen(ingredient=None)
        allergen.clean()
        assert allergen.ingredient_key is None

    def test_clean_updates_updated_at(self):
        from app.models.allergens.allergens_models import Allergen
        import datetime
        allergen = Allergen(ingredient="Soy")
        before = datetime.datetime.utcnow()
        allergen.clean()
        after = datetime.datetime.utcnow()
        assert before <= allergen.updatedAt <= after

    def test_symptoms_defaults_to_empty_list(self):
        from app.models.allergens.allergens_models import Allergen
        allergen = Allergen(ingredient="Egg")
        assert allergen.symptoms == []

    def test_ingredient_key_is_lowercase(self):
        from app.models.allergens.allergens_models import Allergen
        allergen = Allergen(ingredient="SESAME")
        allergen.clean()
        assert allergen.ingredient_key == "sesame"

    def test_collection_name_is_allergens(self):
        from app.models.allergens.allergens_models import Allergen
        assert Allergen._meta["collection"] == "allergens"


@pytest.mark.models
class TestAllergenDAO:
    """Tests for the DAO helper functions."""

    def test_create_allergen_saves_document(self):
        from app.models.allergens.allergens_models import create_allergen, Allergen
        allergen = create_allergen(ingredient="Hazelnut", severity="HIGH")
        assert allergen.id is not None
        assert allergen.ingredient == "Hazelnut"
        assert allergen.ingredient_key == "hazelnut"

    def test_create_allergen_with_symptoms(self):
        from app.models.allergens.allergens_models import create_allergen
        allergen = create_allergen(
            ingredient="Shellfish",
            severity="HIGH",
            symptoms=["Hives", "Anaphylaxis"],
        )
        assert allergen.symptoms == ["Hives", "Anaphylaxis"]

    def test_get_allergen_by_ingredient_finds_existing(self):
        from app.models.allergens.allergens_models import create_allergen, get_allergen_by_ingredient
        create_allergen(ingredient="Walnut", severity="MODERATE")
        found = get_allergen_by_ingredient("Walnut")
        assert found is not None
        assert found.ingredient == "Walnut"

    def test_get_allergen_by_ingredient_case_insensitive(self):
        from app.models.allergens.allergens_models import create_allergen, get_allergen_by_ingredient
        create_allergen(ingredient="Brazil Nut", severity="HIGH")
        assert get_allergen_by_ingredient("brazil nut") is not None
        assert get_allergen_by_ingredient("BRAZIL NUT") is not None
        assert get_allergen_by_ingredient("Brazil Nut") is not None

    def test_get_allergen_by_ingredient_returns_none_for_missing(self):
        from app.models.allergens.allergens_models import get_allergen_by_ingredient
        assert get_allergen_by_ingredient("NonExistentIngredient") is None

    def test_get_allergen_by_ingredient_empty_string_returns_none(self):
        from app.models.allergens.allergens_models import get_allergen_by_ingredient
        assert get_allergen_by_ingredient("") is None

    def test_create_allergen_none_ingredient_allowed(self):
        from app.models.allergens.allergens_models import create_allergen
        allergen = create_allergen(ingredient=None)
        assert allergen.id is not None
