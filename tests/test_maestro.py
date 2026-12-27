"""Maestro chat: agents, saved chats, privacy, and Claude with OpenAI as the backup."""
import importlib
import json
import re
from pathlib import Path
from types import SimpleNamespace as NS

import mongoengine
import mongomock
import pytest
from mongoengine import connect, disconnect

from app import create_app
from app.models.chatbot.chatbot_models import ChatSession
from app.models.chatbot.maestro_models import MaestroUsage
from app.services.maestro.maestro_costs import Meter

service = importlib.import_module("app.services.maestro.maestro_services")
API = "/api/v1/maestro"


@pytest.fixture(scope="module")
def flask_app():
    return create_app("testing")


@pytest.fixture(autouse=True)
def database(monkeypatch):
    disconnect()
    connect("maestro_test", host="mongodb://localhost", mongo_client_class=mongomock.MongoClient)
    ChatSession.drop_collection()
    for name in ("MAESTRO_DEFAULT_PROVIDER", "MAESTRO_EXPERT_MODEL", "MAESTRO_EVERYDAY_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("VOYAGE_API_KEY", raising=False)
    MaestroUsage.drop_collection()
    db = mongoengine.connection.get_db()
    db.business_users.drop()
    db.business_users.insert_many([{
        "payroll_id": who, "linking_id": f"L-{who}", "role_id": "ADM-MGT-101", "company_id": "C1", "venue_id": "V1",
    } for who in ("ann", "bob")])
    monkeypatch.setattr("app.services.maestro.maestro_access_services._get_db", lambda: db)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    yield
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


def text(value):
    return {"type": "text", "text": value}


@pytest.fixture
def ai(monkeypatch):
    """Stand-ins for the two providers. Each is a list of events; an exception in it is raised."""
    fake = NS(anthropic=[text("Hello "), text("there")], openai=[text("Backup")], calls=[], cost=0.01)

    def provider(name):
        def ask(agent_id, history, meter):
            fake.calls.append((name, agent_id, history))
            meter.cost += fake.cost
            for event in getattr(fake, name):
                if isinstance(event, Exception):
                    raise event
                yield event
        return ask
    monkeypatch.setattr(service, "PROVIDERS", {
        name: (label, key, provider(name)) for name, (label, key, _) in service.PROVIDERS.items()})
    return fake


def send(api, who="ann", message="Hi", **data):
    response = api(who, "POST", "/chat", json={"message": message, **data})
    assert response.status_code == 200, response.json
    return [json.loads(line) for line in response.text.splitlines()]


# --- Agents ----------------------------------------------------------------
def test_every_agent_file_loads():
    agents = service.list_agents()
    assert len(agents) == 11 and agents[0]["id"] == service.DEFAULT_AGENT
    assert all(all(a.values()) for a in agents)


@pytest.mark.parametrize("agent", [a["id"] for a in service.list_agents()])
def test_instructions_name_only_agents_that_exist(agent):
    instructions = service.build_instructions(agent, can_look_up=True)
    assert "legal-pro" not in instructions.lower() and "tempro" not in instructions.lower()
    others = [a["name"] for a in service.list_agents() if a["id"] != agent]
    assert all(f"- {name}:" in instructions for name in others)
    assert service.LOOKUP_RULES in instructions
    assert service.NO_LOOKUP_RULES in service.build_instructions(agent, can_look_up=False)


def test_page_lists_the_agents(flask_app):
    client = flask_app.test_client()
    with client.session_transaction() as session:
        session["user"] = {"payroll_id": "ann"}
    page = client.get("/maestro-chat").text
    assert all(f'value="{a["id"]}"' in page for a in service.list_agents())
    assert re.findall('optgroup label="(.+?)"', page) == ["General", "Specialists", "Helpers"]
    assert 'type="file"' not in page and "Bedrock" not in page


# --- Chats -----------------------------------------------------------------
def test_chat_remembers_earlier_messages_when_the_agent_changes(api, ai):
    done = send(api, message="First", agent="hr-pro")[-1]
    assert done["type"] == "done" and done["provider"] == "Claude"
    send(api, message="Second", agent="payroll-pro", chat_id=done["chat_id"])
    assert ai.calls[-1] == ("anthropic", "payroll-pro", [
        {"role": "user", "content": "First"}, {"role": "assistant", "content": "Hello there"},
        {"role": "user", "content": "Second"}])
    chat = api("ann", path=f"/chats/{done['chat_id']}").json
    assert chat["agent"] == "payroll-pro"
    assert [(m["role"], m["agent"]) for m in chat["messages"]] == [
        ("user", "hr-pro"), ("assistant", "hr-pro"), ("user", "payroll-pro"), ("assistant", "payroll-pro")]


def test_chats_are_private(api, ai):
    chat_id = send(api)[-1]["chat_id"]
    assert [c["id"] for c in api("ann", path="/chats").json["chats"]] == [chat_id]
    assert api("bob", path="/chats").json["chats"] == []
    assert api("bob", path=f"/chats/{chat_id}").status_code == 404
    assert api("bob", "DELETE", f"/chats/{chat_id}").status_code == 404
    assert api("bob", "POST", "/chat", json={"message": "Hi", "chat_id": chat_id}).status_code == 404
    assert len(ai.calls) == 1
    assert api("ann", "DELETE", f"/chats/{chat_id}").status_code == 200
    assert api("ann", path=f"/chats/{chat_id}").status_code == 404


def test_older_shared_chat_log_is_not_opened(api):
    ChatSession(session_id="old", user_id="ann").save()
    assert api("ann", path="/chats/old").status_code == 404


def test_sign_in_is_required(api):
    for method, path in [("POST", "/chat"), ("GET", "/chats"), ("GET", "/chats/x"), ("DELETE", "/chats/x")]:
        assert api(None, method, path).status_code == 401


@pytest.mark.parametrize("body", [
    None, [], {}, {"message": "  "}, {"message": 5}, {"message": "x" * 20_001},
    {"message": "Hi", "agent": "legal-pro"}, {"message": "Hi", "agent": {"$ne": 1}},
])
def test_bad_messages_are_refused(api, ai, body):
    assert api("ann", "POST", "/chat", json=body).status_code == 400
    assert not ai.calls


def test_odd_chat_id_finds_nothing(api, ai):
    assert api("ann", "POST", "/chat", json={"message": "Hi", "chat_id": {"$ne": ""}}).status_code == 404


def test_full_chat_is_refused(api, ai, monkeypatch):
    monkeypatch.setattr(service, "MAX_CHAT_MESSAGES", 2)
    chat_id = send(api)[-1]["chat_id"]
    assert api("ann", "POST", "/chat", json={"message": "Hi", "chat_id": chat_id}).status_code == 400


def test_chat_deleted_while_answering_is_not_brought_back(api, ai):
    chat_id = send(api)[-1]["chat_id"]

    class DeleteChat(dict):
        def __getitem__(self, key):
            ChatSession.objects.delete()
            return super().__getitem__(key)
    ai.anthropic = [DeleteChat(text("Late"))]
    assert send(api, chat_id=chat_id)[-1]["type"] == "error"
    assert ChatSession.objects.count() == 0


# --- Backup ----------------------------------------------------------------
def test_openai_answers_when_claude_fails_first(api, ai):
    ai.anthropic = [RuntimeError("secret detail")]
    events = send(api)
    assert events[0] == text("Backup") and events[-1]["provider"] == "OpenAI"


def test_openai_answers_without_a_claude_key(api, ai, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert send(api)[-1]["provider"] == "OpenAI"
    monkeypatch.delenv("OPENAI_API_KEY")
    assert send(api)[-1]["type"] == "error"
    assert api(None, path="/health").json["ready"] is False


def test_provider_order_can_be_swapped(api, ai, monkeypatch):
    monkeypatch.setenv("MAESTRO_DEFAULT_PROVIDER", "openai")
    assert send(api)[-1]["provider"] == "OpenAI"


@pytest.mark.parametrize("failure", [RuntimeError("secret detail"), service.ChatError("Can't help")])
def test_half_answers_are_not_mixed_or_saved(api, ai, failure):
    ai.anthropic = [text("Half"), failure]
    events = send(api)
    assert [e["type"] for e in events] == ["text", "error"]
    assert "secret" not in json.dumps(events)
    assert [c[0] for c in ai.calls] == ["anthropic"] and ChatSession.objects.count() == 0


@pytest.mark.parametrize("agent, model, cost", [("payroll-pro", "gpt-6-sol", 0.0070), ("general", "gpt-6-luna", 0.00035)])
def test_openai_model_and_cost(monkeypatch, agent, model, cost):
    import openai
    sent = {}

    class Stream(list):
        __enter__ = lambda self: self
        __exit__ = lambda self, *a: None

    def chunk(content=None, usage=None):
        return NS(choices=[] if usage else [NS(delta=NS(content=content), finish_reason=None)], usage=usage)

    def create(**kwargs):
        sent.update(kwargs)
        return Stream([chunk("Yes"), chunk(usage=NS(to_dict=lambda: {
            "prompt_tokens": 1000, "completion_tokens": 500}))])
    monkeypatch.setattr(openai, "OpenAI", lambda **_: NS(chat=NS(completions=NS(create=create))))
    meter = Meter()
    assert list(service._ask_openai(agent, [{"role": "user", "content": "Hi"}], meter)) == [text("Yes")]
    assert sent["model"] == model and sent["messages"][-1]["content"] == "Hi"
    assert meter.cost == pytest.approx(cost)


# --- Claude ----------------------------------------------------------------
@pytest.fixture
def claude(monkeypatch):
    """Replays Claude's own event format through the real Anthropic library."""
    import anthropic
    import httpx
    fake = NS(replies=[], requests=[])

    def handle(request):
        fake.requests.append((json.loads(request.content), request.headers))
        events = fake.replies.pop(0)
        body = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, text=body)
    real = anthropic.Anthropic
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: real(
        **kw, http_client=httpx.Client(transport=httpx.MockTransport(handle))))
    return fake


def reply(stop_reason, *blocks, container=None):
    events = [{"type": "message_start", "message": {
        "id": "m", "type": "message", "role": "assistant", "model": "x", "content": [],
        "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}}]
    for i, (block, *deltas) in enumerate(blocks):
        events.append({"type": "content_block_start", "index": i, "content_block": block})
        events += [{"type": "content_block_delta", "index": i, "delta": d} for d in deltas]
        events.append({"type": "content_block_stop", "index": i})
    return events + [
        {"type": "message_delta", "usage": {"output_tokens": 5},
         "delta": {"stop_reason": stop_reason, "stop_sequence": None, "container": container}},
        {"type": "message_stop"}]


def answer(value, *citations):
    return ({"type": "text", "text": ""}, {"type": "text_delta", "text": value},
            *({"type": "citations_delta", "citation": c} for c in citations))


SEARCH = ({"type": "server_tool_use", "id": "s1", "name": "web_search", "input": {}},
          {"type": "input_json_delta", "partial_json": '{"query": "public holiday rate"}'})
RESULT = ({"type": "web_search_tool_result", "tool_use_id": "s1", "content": [
    {"type": "web_search_result", "url": "https://www.fairwork.gov.au/a", "title": "Pay",
     "encrypted_content": "e", "page_age": None}]},)
CITATION = {"type": "web_search_result_location", "url": "https://www.fairwork.gov.au/a", "title": "Pay",
            "cited_text": "c", "encrypted_index": "i"}


def ask(agent="payroll-pro", meter=None):
    return list(service._ask_claude(agent, [{"role": "user", "content": "Rate?"}], meter or Meter()))


def test_claude_continues_a_paused_search_and_gives_sources(claude):
    claude.replies = [reply("pause_turn", SEARCH, RESULT, container={"id": "c1", "expires_at": "2027-01-01T00:00:00Z"}),
                      reply("end_turn", answer("It is 225%.", CITATION, CITATION))]
    assert ask() == [{"type": "status", "text": "Checking official sites…"}, text("It is 225%."),
                     {"type": "sources", "sources": [{"url": CITATION["url"], "title": "Pay"}]}]
    first, second = (body for body, _ in claude.requests)
    assert second["container"] == "c1"
    assert second["messages"][:-1] == first["messages"]
    paused = second["messages"][-1]["content"]
    assert paused[0]["input"] == {"query": "public holiday rate"}
    assert paused[1]["content"][0]["encrypted_content"] == "e"


def test_claude_request_settings(claude):
    claude.replies = [reply("end_turn", answer("Hi"))]
    ask()
    body, headers = claude.requests[0]
    assert body["fallbacks"] == "default" and body["output_config"] == {"effort": "medium"}
    assert "server-side-fallback-2026-07-01" in headers["anthropic-beta"]
    assert not {"temperature", "top_p", "thinking", "tool_choice"} & set(body)
    assert all("fairwork.gov.au" in tool["allowed_domains"] for tool in body["tools"])


def test_claude_refusal_and_endless_pause_are_explained(claude):
    claude.replies = [reply("refusal")]
    with pytest.raises(service.ChatError):
        ask()
    claude.replies = [reply("pause_turn", SEARCH, RESULT)] * 9
    with pytest.raises(service.ChatError):
        ask()
    assert len(claude.requests) == 2 + service.MAX_RESUMES


def test_claude_cut_short_says_so(claude):
    claude.replies = [reply("max_tokens", answer("Long"))]
    assert "cut short" in ask()[-1]["text"]


@pytest.mark.parametrize("agent, model", [
    ("payroll-pro", "claude-opus-5-6"), ("hr-pro", "claude-opus-5-6"), ("finance-pro", "claude-opus-5-6"),
    ("bas-assistant", "claude-opus-5-6"), ("general", "claude-sonnet-5-6"), ("cuisine-pro", "claude-sonnet-5-6")])
def test_agents_use_the_model_for_their_level(claude, agent, model):
    claude.replies = [reply("end_turn", answer("Hi"))]
    ask(agent)
    assert claude.requests[0][0]["model"] == model


def usage_reply(model, usage, stop_reason="end_turn"):
    return NS(model=model, stop_reason=stop_reason, content=[NS(text="x" * 3000)], usage=NS(to_dict=lambda: usage))


def test_claude_costs():
    meter = Meter()
    meter.add_claude(usage_reply("claude-opus-5-6", {
        "input_tokens": 1000, "output_tokens": 1000, "cache_creation_input_tokens": 1000,
        "cache_read_input_tokens": 10000, "server_tool_use": {"web_search_requests": 2}}))
    assert meter.cost == pytest.approx(0.004 + 0.02 + 0.005 + 0.002 + 0.02)
    # Stopped part way: the text so far is charged
    meter = Meter()
    meter.add_claude(usage_reply("claude-sonnet-5-6", {"input_tokens": 0, "output_tokens": 1}, None))
    assert meter.cost == pytest.approx(0.01)
    # A declined attempt and its replacement are both charged, each at its own price
    meter = Meter()
    meter.add_claude(usage_reply("claude-opus-5", {"input_tokens": 9, "output_tokens": 9, "iterations": [
        {"type": "message", "model": "claude-opus-5-6", "input_tokens": 1000, "output_tokens": 0},
        {"type": "fallback_message", "model": "claude-opus-5", "input_tokens": 1000, "output_tokens": 0}]}))
    assert meter.cost == pytest.approx(0.004 + 0.005)


def test_every_default_model_has_a_price():
    from app.services.maestro.maestro_costs import MODELS, PRICES
    assert all(model in PRICES for levels in MODELS.values() for _, model in levels.values())


def test_stopping_an_answer_still_counts_its_cost(claude, flask_app):
    claude.replies = [reply("end_turn", answer("Long answer " * 50))]
    maestro = service.MaestroService("ann")
    with flask_app.app_context():
        events = maestro.send({"message": "Hi"})
        next(events)
        events.close()
    usage = MaestroUsage.objects.get()
    assert 0 < usage.cost < 0.02


def test_every_agent_has_an_icon_and_example_questions():
    root = Path(__file__).resolve().parent.parent
    page = (root / "templates/chatbot/maestro.html").read_text(encoding="utf-8")
    script = (root / "static/js/chatbot/maestro/maestro.js").read_text(encoding="utf-8")
    for path in (root / "app/services/maestro/agents").glob("*.md"):
        assert f"'{path.stem}': 'fa-" in page, path.stem
        assert re.search(rf"^    '?{path.stem}'?: \[", script, re.M), path.stem
