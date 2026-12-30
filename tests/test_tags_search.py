"""Check saved tags and lookup through the registered Flask view."""
import pytest
from flask import Flask

from app.api.v1.features.tags_search.bp import bp
from app.models.tags.tags_models import Tag, lower_case_tags


@pytest.fixture
def tag_client(db):
    app = Flask(__name__)
    app.register_blueprint(bp, url_prefix="/tags")
    for name in ["  GREEN    Peas ", "Green lentils", "Red lentils"]:
        Tag(name=name, type="Cuisine").save()
    return app.test_client()


@pytest.mark.parametrize("query,limit,expected", [
    ("g", "3", []),
    ("grEEn", "invalid", ["green lentils", "green peas"]),
    ("GREEN", "1", ["green lentils"]),
    ("PEAS", "25", ["green peas"]),
])
def test_search(tag_client, query, limit, expected):
    response = tag_client.get("/tags/suggest", query_string={
        "query": query, "type": "cuisine", "limit": limit,
    })
    assert response.status_code == 200
    if len(query) < 2:
        assert response.json == {"items": []}
    else:
        assert [item["name"] for item in response.json] == expected


def test_tag_normalization():
    assert lower_case_tags(["Peas", "  peas ", "RED   lentils", ""]) == ["peas", "red lentils"]
