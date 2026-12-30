"""Offline response fixtures for both Maestro suites."""
import json
from types import SimpleNamespace as NS

import pytest


def text(value):
    return {"type": "text", "text": value}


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
