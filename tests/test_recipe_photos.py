"""Recipe photos: who can add them, what is kept, and who can see them. Runs against a small S3-style server."""
import io
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from mongoengine import disconnect
from PIL import Image

from app import create_app
from app.models.recipe.recipe_models import Recipe
from app.services.photos import photos_services as photos
from tests.support.database import connect_mock
from tests.test_recipes import API, COSTED, STAFF


def picture(size=(400, 300), kind="JPEG", mode="RGB", colour="red", **extra):
    out = io.BytesIO()
    Image.new(mode, size, colour).save(out, kind, **extra)
    return out.getvalue()


@pytest.fixture
def bucket(monkeypatch):
    """What's in the bucket, as {path: bytes}. Set bucket["down"] to make every request fail."""
    files = {}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _reply(self, status, body=b""):
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _do(self):
            data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if "down" in files or "Credential=key/" not in self.headers.get("Authorization", ""):
                return self._reply(403)
            if self.command == "PUT":
                files[self.path] = data
                return self._reply(200)
            if self.command == "DELETE":
                files.pop(self.path, None)
                return self._reply(204)
            if self.path not in files:
                return self._reply(404, b"<Error><Code>NoSuchKey</Code></Error>")
            return self._reply(200, files[self.path])

        do_GET = do_PUT = do_DELETE = _do

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    # The bucket's own page in Cloudflare shows the address with the bucket name on the end
    monkeypatch.setenv("R2_ENDPOINT_URL", f"http://127.0.0.1:{server.server_port}/photos")
    monkeypatch.setenv("R2_BUCKET", "photos")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "secret")
    photos._client.cache_clear()
    yield files
    photos._client.cache_clear()
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture
def call(flask_app, bucket, monkeypatch):
    disconnect()
    db = connect_mock("photos_test")["photos_test"]
    db.business_users.insert_many([dict(p) for p in STAFF.values()])
    monkeypatch.setattr("app.services.recipes.recipes_services._get_db", lambda: db)

    def _call(who, method, url, **kwargs):
        client = flask_app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {k: v for k, v in STAFF[who].items() if k != "status"}
        return client.open(url, method=method, **kwargs)
    yield _call
    disconnect()


@pytest.fixture
def recipe_id(call):
    return call("cook", "POST", f"{API}/costing", json=COSTED).json["recipe_id"]


@pytest.fixture
def add(call, recipe_id):
    def _add(who="cook", data=None, **query):
        return call(who, "PUT", f"{API}/{recipe_id}/photo", data=picture() if data is None else data,
                    content_type="image/jpeg", query_string=query)
    return _add


def address(recipe_id):
    return Recipe.find_by_id(recipe_id).img_url


# ----- Adding and seeing -----
def test_a_photo_shows_on_the_recipe_and_in_the_lists(add, call, recipe_id, bucket):
    assert add().status_code == 200
    url = address(recipe_id)
    assert re.fullmatch(r"/recipes/photos/[0-9a-f]{32}\.jpg", url) and len(bucket) == 1
    assert url in call("othersous", "GET", f"/recipes/{recipe_id}").get_data(as_text=True)
    assert call("cook2", "GET", f"{API}/search/global").json["data"][0]["img_url"] == url
    shown = call("othersous", "GET", url)  # everyone signed in can see every recipe
    assert shown.status_code == 200 and shown.mimetype == "image/jpeg"
    assert "private" in shown.headers["Cache-Control"] and "immutable" in shown.headers["Cache-Control"]
    assert Image.open(io.BytesIO(shown.data)).size == (400, 300)


def test_signed_out_people_cannot_see_or_change_photos(add, call, recipe_id, bucket):
    add()
    assert call(None, "GET", address(recipe_id)).status_code == 404
    assert add(None).status_code == 401
    assert call(None, "DELETE", f"{API}/{recipe_id}/photo").status_code == 401
    assert len(bucket) == 1


@pytest.mark.parametrize("name", ["0" * 32 + ".jpg", "nope.jpg", "..%2Fsecret", "x.png"])
def test_other_addresses_are_not_found(call, name):
    assert call("cook", "GET", f"/recipes/photos/{name}").status_code == 404


# ----- What is kept -----
def test_photos_are_shrunk_turned_upright_and_lose_their_location(add, call, recipe_id):
    exif = Image.Exif()
    exif[0x0112] = 6  # held sideways
    exif.get_ifd(0x8825)[2] = (33.0, 52.0, 4.0)  # where it was taken
    add(data=picture((4000, 3000), exif=exif))
    saved = Image.open(io.BytesIO(call("cook", "GET", address(recipe_id)).data))
    assert saved.size == (900, 1200) and saved.format == "JPEG"
    assert not saved.getexif()


def test_see_through_pictures_get_a_white_background(add, call, recipe_id):
    add(data=picture((10, 10), "PNG", "RGBA", (0, 0, 0, 0)))
    saved = Image.open(io.BytesIO(call("cook", "GET", address(recipe_id)).data))
    assert saved.getpixel((5, 5)) == (255, 255, 255)


@pytest.mark.parametrize("data", [b"", b"not a picture", b"<svg xmlns='http://www.w3.org/2000/svg'/>", picture()[:200],
                                  picture(kind="GIF")])
def test_anything_else_is_refused(add, recipe_id, bucket, data):
    response = add(data=data)
    assert response.status_code == 400 and "JPEG, PNG or WebP" in response.json["error"]
    assert not bucket and not address(recipe_id)


def test_huge_pictures_are_refused(add, bucket, monkeypatch):
    monkeypatch.setattr(photos, "MAX_PIXELS", 1000)
    assert add().status_code == 400
    monkeypatch.setattr(photos, "MAX_BYTES", 100)
    response = add()
    assert response.status_code == 413 and "too big" in response.json["error"]
    assert not bucket


# ----- Who -----
@pytest.mark.parametrize("who", ["cook2", "barmanager", "restaurantmanager", "othersous", "gone"])
def test_people_who_cannot_edit_the_recipe_cannot_change_its_photo(add, call, recipe_id, bucket, who):
    assert add(who).status_code == 403
    assert call(who, "DELETE", f"{API}/{recipe_id}/photo").status_code == 403
    assert not bucket


def test_when_a_manager_changes_it_the_author_keeps_theirs(add, call, recipe_id, bucket):
    add("cook")
    first = address(recipe_id)
    assert add("manager").status_code == 200
    own = Recipe.objects(personal_copy=True).first()
    assert own.payroll_id == "cook" and own.img_url == first
    assert address(recipe_id) != first and len(bucket) == 2  # the author's version still uses the first
    assert call("cook", "GET", first).status_code == 200


def test_replaced_and_removed_photos_are_deleted(add, call, recipe_id, bucket):
    add()
    first = address(recipe_id)
    add()
    assert address(recipe_id) != first and len(bucket) == 1
    assert call("cook", "DELETE", f"{API}/{recipe_id}/photo").status_code == 200
    assert not address(recipe_id) and not bucket


def test_pictures_from_elsewhere_are_left_alone(add, recipe_id):
    Recipe.objects(recipe_id=recipe_id).update_one(set__img_url="https://filedn.eu/pasta.jpg")
    assert add().status_code == 200


# ----- Alongside other edits -----
def test_the_text_and_the_photo_can_be_saved_one_after_the_other(add, call, recipe_id):
    def edit(version, title):
        return call("cook", "PUT", f"{API}/{recipe_id}", json={"version": version, "title": title})
    first = edit(Recipe.find_by_id(recipe_id).updated_at.isoformat(timespec="milliseconds"), "New")
    second = add(version=first.json["version"])
    assert second.status_code == 200
    assert edit(second.json["version"], "Newer").status_code == 200
    saved = Recipe.find_by_id(recipe_id)
    assert saved.title == "Newer" and saved.img_url


def test_a_photo_does_not_hide_that_someone_else_has_edited(add, recipe_id, bucket):
    assert add(version="2020-01-01T00:00:00.000").status_code == 409
    assert not bucket


# ----- When storage isn't there -----
def test_a_storage_fault_says_so_and_changes_nothing(add, call, recipe_id, bucket):
    add()
    before = address(recipe_id)
    bucket["down"] = True
    response = add()
    assert response.status_code == 503 and "try again" in response.json["error"].lower()
    assert address(recipe_id) == before
    shown = call("cook", "GET", before)
    assert shown.status_code == 503 and "immutable" not in shown.headers.get("Cache-Control", "")


def test_nothing_offers_photos_until_storage_is_set_up(add, call, recipe_id, monkeypatch):
    pages = [f"/recipes/{recipe_id}/edit", "/menu-dev/recipe-coster"]
    for page in pages:
        assert "data-photo" in call("cook", "GET", page).get_data(as_text=True)
    monkeypatch.delenv("R2_BUCKET")
    photos._client.cache_clear()
    for page in pages:
        text = call("cook", "GET", page).get_data(as_text=True)
        assert "data-photo" not in text and "recipe_photo.js" not in text
    assert add().status_code == 503
