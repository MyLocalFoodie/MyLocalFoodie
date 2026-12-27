"""Maestro chat: agents, saved chats, privacy, and Claude with OpenAI as the backup."""
import importlib
import json
import re
from types import SimpleNamespace as NS

import mongomock
import pytest
from mongoengine import connect, disconnect

from app import create_app
from app.models.chatbot.chatbot_models import ChatSession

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
    for name in ("MAESTRO_DEFAULT_PROVIDER", "MAESTRO_ANTHROPIC_MODEL", "OPENAI_MODEL"):
        monkeypatch.delenv(name, raising=False)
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
    fake = NS(anthropic=[text("Hello "), text("there")], openai=[text("Backup")], calls=[])

    def provider(name):
        def ask(agent_id, history):
            fake.calls.append((name, agent_id, history))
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
    assert len(agents) == 10 and agents[0]["id"] == service.DEFAULT_AGENT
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


def test_backup_gets_only_recent_history(monkeypatch):
    import openai
    sent = {}

    class Stream(list):
        __enter__ = lambda self: self
        __exit__ = lambda self, *a: None

    def create(**kwargs):
        sent.update(kwargs)
        return Stream([NS(choices=[NS(delta=NS(content="Yes"), finish_reason=None)]), NS(choices=[]),
                       NS(choices=[NS(delta=NS(content=None), finish_reason="stop")])])
    monkeypatch.setattr(openai, "OpenAI", lambda **_: NS(chat=NS(completions=NS(create=create))))
    history = [{"role": "user", "content": "x" * 5000}] * 3
    assert list(service._ask_openai("general", history)) == [text("Yes")]
    assert len(sent["messages"]) == 3 and sent["messages"][0]["role"] == "system"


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


def ask():
    return list(service._ask_claude("payroll-pro", [{"role": "user", "content": "Rate?"}]))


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
