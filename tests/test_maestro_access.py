"""Maestro access: who can use the chat, who can change that, and the monthly limits."""
import importlib
import json

import mongoengine
import mongomock
import pytest
from mongoengine import connect, disconnect

from app import create_app
from app.models.chatbot.maestro_models import MaestroPersonSetting, MaestroUsage, MaestroVenueBudget

chat = importlib.import_module("app.services.maestro.maestro_services")
access = importlib.import_module("app.services.maestro.maestro_access_services")
API = "/api/v1/maestro"


def person(payroll_id, level, venue="V1", company="C1", **extra):
    return {
        "payroll_id": payroll_id, "linking_id": f"L-{payroll_id}", "first_name": payroll_id, "last_name": "Test",
        "role_id": f"BOH-{level}-201", "role_name": level, "company_id": company, "venue_id": venue,
        "venue_name": venue and f"Venue {venue}", "password": "SECRET", **extra}


STAFF = [
    person("exec", "EXE"), person("exec2", "EXE", venue=None), person("senior", "SRM"), person("manager", "MGT"),
    person("manager2", "MGT"), person("head", "DPM"), person("cook", "EMP"), person("other", "EMP", venue="V2"),
    person("rival", "EXE", company="C2"), person("gone", "EMP", status="inactive"),
]


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture(autouse=True)
def database(monkeypatch):
    disconnect()
    connect("maestro_access_test", host="mongodb://localhost", mongo_client_class=mongomock.MongoClient)
    db = mongoengine.connection.get_db()
    for name in db.list_collection_names():
        db.drop_collection(name)
    db.business_users.insert_many([dict(p) for p in STAFF])
    monkeypatch.setattr(access, "_get_db", lambda: db)
    yield db
    disconnect()


@pytest.fixture
def api(flask_app):
    def call(who, method="GET", path="", **kwargs):
        client = flask_app.test_client()
        if who:
            with client.session_transaction() as session:
                session["user"] = {"payroll_id": who}
        return client.open(f"{API}{path}", method=method, **kwargs)
    return call


@pytest.fixture
def ask(api, monkeypatch):
    """Ask a question that costs this much. Returns the status code, or "error" from the stream."""
    def call(who, cost=0.01, fail=False):
        def provider(agent_id, history, meter):
            meter.cost += cost
            if fail:
                raise RuntimeError("down")
            yield {"type": "text", "text": "Hi"}
        monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.setattr(chat, "PROVIDERS", {"anthropic": ("Claude", "ANTHROPIC_API_KEY", provider)})
        response = api(who, "POST", "/chat", json={"message": "Hi"})
        if response.status_code != 200:
            return response.status_code
        return json.loads(response.text.splitlines()[-1])["type"]
    return call


def change(api, who, target, **data):
    return api(who, "PUT", f"/access/people/L-{target}", json=data).status_code


def budget(api, who, limit, venue="V1"):
    return api(who, "PUT", "/access/budget", json={"venue_id": venue, "limit": limit}).status_code


# --- Who can chat ----------------------------------------------------------
@pytest.mark.parametrize("who, allowed", [
    ("exec", True), ("exec2", True), ("senior", True), ("manager", True), ("head", False), ("cook", False)])
def test_chat_starts_on_for_management_only(api, ask, who, allowed):
    assert ask(who) == ("done" if allowed else 403)
    assert api(who, path="/chats").json["access"]["allowed"] is allowed


def test_switching_someone_on_and_off(api, ask):
    assert change(api, "manager", "cook", enabled=True) == 200
    assert ask("cook") == "done"
    assert change(api, "manager", "cook", enabled=False) == 200
    assert ask("cook") == 403
    assert len(api("cook", path="/chats").json["chats"]) == 1  # they keep their old chats


@pytest.mark.parametrize("who", ["gone", "stranger"])
def test_inactive_or_unknown_staff_are_refused(api, ask, who):
    assert ask(who) == 403
    assert api(who, path="/chats").status_code == 403


# --- Who can change it -----------------------------------------------------
@pytest.mark.parametrize("who, can_change", [
    ("exec", {"exec", "senior", "manager", "manager2", "head", "cook", "other"}),
    ("exec2", {"exec2", "senior", "manager", "manager2", "head", "cook", "other"}),
    ("senior", {"manager", "manager2", "head", "cook"}),
    ("manager", {"head", "cook"}),
    ("head", set()), ("cook", set()), ("rival", {"rival"}),
])
def test_only_people_below_can_be_changed(api, who, can_change):
    for target in (p["payroll_id"] for p in STAFF):
        assert (change(api, who, target, limit=9) == 200) is (target in can_change), target


@pytest.mark.parametrize("who, venue, status", [
    ("exec", "V1", 200), ("exec", "V2", 200), ("exec", "", 200), ("senior", "V1", 200), ("senior", "V2", 403),
    ("manager", "V1", 403), ("cook", "V1", 403), ("rival", "V2", 403), ("exec", None, 403), ("exec", {"$ne": 1}, 403)])
def test_who_can_change_a_venue_budget(api, who, venue, status):
    assert budget(api, who, 10, venue) == status


def test_overview(api, ask):
    ask("manager", 1.5)
    ask("manager", 0.25)
    data = api("senior", path="/access").json
    assert [p["name"] for p in data["people"]] == ["cook Test", "head Test", "manager Test", "manager2 Test"]
    assert data["people"][2] == {
        "id": "L-manager", "name": "manager Test", "role": "MGT", "enabled": True, "limit": 5, "questions": 2, "spent": 1.75}
    assert (data["budget"], data["spent"], data["can_change_budget"]) == (50, 1.75, True)
    assert "SECRET" not in json.dumps(data)
    assert api("manager", path="/access").json["can_change_budget"] is False
    assert api("senior", path="/access?venue_id=V2").status_code == 403
    assert [v["id"] for v in api("exec2", path="/access").json["venues"]] == ["V1", "V2", ""]
    assert [p["name"] for p in api("exec", path="/access?venue_id=V2").json["people"]] == ["other Test"]
    assert api("cook", path="/access").status_code == 403


def test_sign_in_is_required(api):
    assert api(None, path="/access").status_code == 401
    assert api(None, "PUT", "/access/budget").status_code == 401
    assert api(None, "PUT", "/access/people/L-cook").status_code == 401


@pytest.mark.parametrize("data", [
    None, [], {}, {"enabled": "yes"}, {"enabled": None}, {"limit": -1}, {"limit": 1001}, {"limit": "5"},
    {"limit": True}, {"limit": None}, {"limit": float("nan")}])
def test_bad_changes_are_refused(api, data):
    assert api("manager", "PUT", "/access/people/L-cook", json=data).status_code == 400
    assert MaestroPersonSetting.objects.count() == 0


# --- Limits ----------------------------------------------------------------
def test_chat_stops_at_the_persons_allowance(api, ask):
    assert ask("manager", 4.99) == "done"
    assert ask("manager", 1) == "done"  # started just under the limit
    assert ask("manager") == 403
    assert ask("manager2") == "done"
    assert change(api, "senior", "manager", limit=10) == 200
    assert ask("manager") == "done"


def test_chat_stops_at_the_venues_budget(api, ask):
    assert budget(api, "senior", 2) == 200
    assert ask("manager", 2) == "done"
    assert ask("manager2") == 403 and ask("exec") == 403
    assert ask("exec2") == "done"  # not in this venue
    assert budget(api, "senior", 3) == 200
    assert ask("manager2") == "done"
    assert MaestroVenueBudget.objects.count() == 1


def test_zero_means_none(api, ask):
    change(api, "senior", "manager", limit=0)
    assert ask("manager") == 403


def test_limits_start_again_each_month(ask, monkeypatch):
    ask("manager", 9)
    assert ask("manager") == 403
    monkeypatch.setattr(access, "_month", lambda: "2099-01")
    assert ask("manager") == "done"


def test_failed_questions_count_only_what_they_cost(ask):
    assert ask("manager", 0, fail=True) == "error"
    assert MaestroUsage.objects.count() == 0
    assert ask("manager", 0.3, fail=True) == "error"
    assert MaestroUsage.objects.get().cost == 0.3


def test_several_questions_at_once_cannot_slip_past(flask_app):
    with flask_app.app_context():
        manager = access.MaestroAccessService("manager")
        MaestroPersonSetting(person_id="L-manager", company_id="C1", monthly_limit=0.2, changed_by="x").save()
        with manager.spending("general"):
            with pytest.raises(access.NotAllowedError):
                with manager.spending("general"):
                    pass
        assert MaestroUsage.objects.count() == 0


def test_usage_never_stores_the_question(ask, database):
    ask("manager")
    assert set(database.maestro_usage.find_one()) == {
        "_id", "person_id", "company_id", "venue_id", "month", "agent", "cost", "created_at"}
