"""Notes: private notes stay private, and who can read and post on each notice board."""
import mongomock
import pytest
from mongoengine import connect, disconnect

from app import create_app
from app.models.business_entities.companies_models import BusinessEntity
from app.models.business_entities.venues_models import Venue
from app.models.business_entities.workAreas_models import WorkArea
from app.models.notes.notes_models import Note

API = "/api/v1/notes"


def person(payroll_id, level, venue="V1", area="KITCHEN", company="C1", **extra):
    return {
        "payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id,
        "last_name": "Test", "role_id": f"BOH-{level}-201", "company_id": company,
        "venue_id": venue, "venue_name": f"Venue {venue}", "work_area_id": area,
        "work_area_name": area.title(), "password": "SECRET", **extra,
    }


STAFF = [
    person("exec", "EXE"), person("senior", "SRM"), person("manager", "MGT"), person("head", "DPM"),
    person("sub", "SDM"), person("cook", "EMP"), person("barback", "EMP", area="BAR"),
    person("other", "EMP", venue="V2"), person("rival", "EXE", company="C2"),
    person("gone", "EXE", status="inactive"),
]
VENUE = {"scope": "venue", "venue_id": "V1"}
KITCHEN = {"scope": "work_area", "venue_id": "V1", "work_area_id": "KITCHEN"}
BAR = {**KITCHEN, "work_area_id": "BAR"}
VENUE_2 = {"scope": "venue", "venue_id": "V2"}


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture
def db(monkeypatch):
    disconnect()
    db = connect("notes_test", host="mongodb://localhost",
                 mongo_client_class=mongomock.MongoClient)["notes_test"]
    db.business_users.insert_many([dict(p) for p in STAFF])
    monkeypatch.setattr("app.services.notes.notes_services._get_db", lambda: db)
    yield db
    disconnect()


@pytest.fixture
def api(flask_app, db):
    def call(who, method="GET", path="", **kwargs):
        client = flask_app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(f"{API}{path}", method=method, **kwargs)
    return call


def post(api, who, place, title="Hello", **extra):
    return api(who, "POST", json={"title": title, "text": "Text", **place, **extra})


def boards(api, who, venue=None):
    data = api(who, path=f"?venue_id={venue}" if venue else "").json
    return {b["name"]: b for b in data["boards"]}


def test_private_notes_are_only_seen_by_their_author(api):
    note = post(api, "cook", {"scope": "personal"}, title="Mine").json
    assert [n["title"] for n in api("cook").json["personal"]] == ["Mine"]
    for who in ("exec", "senior", "manager", "sub", "rival"):
        assert "Mine" not in api(who).get_data(as_text=True)
        # The same answer as for a note that doesn't exist
        for method in ("PUT", "DELETE"):
            assert api(who, method, f"/{note['id']}", json={"title": "x"}).status_code == 404
    assert Note.objects.get().title == "Mine"


def test_private_note_ignores_any_other_owner_or_place_sent(api):
    post(api, "cook", {"scope": "personal"}, author_id="L-exec", company_id="C2", **{"venue_id": "V2"})
    note = Note.objects.get()
    assert (note.author_id, note.company_id, note.venue_id) == ("L-cook", "C1", None)
    assert api("exec").json["personal"] == []


@pytest.mark.parametrize("who, can_post", [
    ("exec", {"venue", "kitchen", "bar", "venue 2"}), ("senior", {"venue", "kitchen", "bar"}),
    ("manager", {"venue", "kitchen"}), ("head", {"kitchen"}), ("sub", {"kitchen"}),
    ("cook", set()), ("barback", set()), ("other", set()), ("rival", {"venue"}),
])
def test_who_can_post_edit_and_delete(api, who, can_post):
    places = {"venue": VENUE, "kitchen": KITCHEN, "bar": BAR, "venue 2": VENUE_2}
    if who == "rival":  # their own company also has a venue called V1, so its board is separate
        assert post(api, who, VENUE).status_code == 200
        assert boards(api, "cook")["Venue V1"]["notes"] == []
        can_post = set()
        places.pop("venue"), places.pop("kitchen")
    for name, place in places.items():
        allowed = name in can_post
        assert (post(api, who, place).status_code == 200) is allowed, name
        notice = post(api, "exec", place).json
        for method in ("PUT", "DELETE"):
            status = api(who, method, f"/{notice['id']}", json={"title": "Changed"}).status_code
            assert (status == 200) is allowed, (name, method, status)


@pytest.mark.parametrize("who, readable", [
    ("exec", {"Venue V1", "Kitchen", "Bar"}), ("senior", {"Venue V1", "Kitchen", "Bar"}),
    ("manager", {"Venue V1", "Kitchen"}), ("sub", {"Venue V1", "Kitchen"}),
    ("cook", {"Venue V1", "Kitchen"}), ("barback", {"Venue V1", "Bar"}), ("other", {"Venue V2", "Kitchen"}),
])
def test_who_can_read_which_board(api, who, readable):
    for place in (VENUE, KITCHEN, BAR, VENUE_2):
        assert post(api, "exec", place, title=f"{place['venue_id']} {place.get('work_area_id')}").status_code == 200
    seen = boards(api, who)
    assert set(seen) == readable
    titles = {n["title"] for b in seen.values() for n in b["notes"]}
    assert titles == ({"V2 None"} if who == "other" else
                      {f"V1 {b.upper()}" if b != "Venue V1" else "V1 None" for b in readable})
    assert "SECRET" not in api(who).get_data(as_text=True)


def test_only_executives_can_open_another_venue(api):
    assert [v["id"] for v in api("exec").json["venues"]] == ["V1", "V2"]
    assert set(boards(api, "exec", "V2")) == {"Venue V2", "Kitchen"}
    for who in ("senior", "manager", "cook"):
        assert api(who, path="?venue_id=V2").status_code == 403
    assert api("rival", path="?venue_id=V2").status_code == 403


def test_notice_shows_who_posted_and_who_edited(api):
    notice = post(api, "manager", KITCHEN).json
    assert (notice["author"], notice["editor"]) == ("manager Test", "")
    edited = api("sub", "PUT", f"/{notice['id']}", json={"title": "New", "text": "", "scope": "venue"}).json
    assert (edited["title"], edited["author"], edited["editor"]) == ("New", "manager Test", "sub Test")
    assert Note.objects.get().scope == "work_area"  # editing can't move it to another board


def test_board_follows_a_change_of_work_area(api, db):
    post(api, "sub", KITCHEN)
    db.business_users.update_one(
        {"payroll_id": "sub"}, {"$set": {"work_area_id": "BAR", "work_area_name": "Bar"}})
    assert set(boards(api, "sub")) == {"Venue V1", "Bar"}
    notice = Note.objects.get()
    assert api("sub", "DELETE", f"/{notice.id}").status_code == 404


def test_new_venue_has_boards_before_it_has_staff(api, db):
    venue = Venue(venue_id="V3", venue_name="Annexe", workareas=[
        WorkArea(work_area_id="PASTRY", work_area_name="Pastry")]).to_mongo()
    db[Venue._get_collection_name()].insert_one(venue)
    db[BusinessEntity._get_collection_name()].insert_one({"company_id": "C1", "venues": [venue["_id"]]})
    assert set(boards(api, "exec", "V3")) == {"Annexe", "Pastry"}
    assert post(api, "exec", {"scope": "work_area", "venue_id": "V3", "work_area_id": "PASTRY"}).status_code == 200
    assert api("rival", path="?venue_id=V3").status_code == 403


@pytest.mark.parametrize("data, message", [
    ({"title": " "}, "title"), ({"title": "x" * 101}, "100"), ({"title": 5}, "title"),
    ({"text": "x" * 5001}, "5000"), ({"text": {"$gt": ""}}, "5000"), ({"scope": "everyone"}, "where"),
])
def test_bad_input_is_refused(api, data, message):
    response = api("exec", "POST", json={"title": "Hi", "text": "", **VENUE, **data})
    assert response.status_code == 400 and message in response.json["error"]
    assert Note.objects.count() == 0


@pytest.mark.parametrize("place", [
    {"scope": "venue"}, {"scope": "venue", "venue_id": "V9"}, {"scope": "venue", "venue_id": ["V1"]},
    {"scope": "venue", "venue_id": {"$gt": ""}}, {"scope": "work_area", "venue_id": "V1"},
    {"scope": "work_area", "venue_id": "V2", "work_area_id": "BAR"},
])
def test_boards_that_do_not_exist_are_refused(api, place):
    assert post(api, "exec", place).status_code == 403


def test_missing_notes_and_sign_in(api):
    for note_id in ("nope", "0" * 24):
        assert api("exec", "DELETE", f"/{note_id}").status_code == 404
    assert api("exec", "POST", data="x").status_code == 400
    assert api(None).status_code == 401
    assert post(api, None, {"scope": "personal"}).status_code == 401
    assert api("gone").status_code == 403
