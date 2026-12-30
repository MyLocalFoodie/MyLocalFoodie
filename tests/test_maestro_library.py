"""Maestro's library: reading documents, searching them, and using them in answers."""
import importlib
import json
import re
from types import SimpleNamespace as NS

import mongomock
import pytest
import yaml

from app.services.maestro import maestro_knowledge as knowledge
from app.services.maestro import maestro_library as library
from app.services.maestro.maestro_costs import Meter

chat = importlib.import_module("app.services.maestro.maestro_services")


def passage(number, document="award", **extra):
    return {"_id": number, "document": document, "title": "Award", "heading": f"{number} Clause", "position": number,
            "text": f"Text {number}", "url": "https://fwc.gov.au/a", "version": "v1", "agents": ["fair-work"], **extra}


@pytest.fixture(autouse=True)
def db(monkeypatch):
    database = mongomock.MongoClient().test
    monkeypatch.setattr(knowledge, "_get_db", lambda: database)
    monkeypatch.setattr(library, "_get_db", lambda: database)
    monkeypatch.setenv("VOYAGE_API_KEY", "x")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    return database


# --- Reading and splitting -------------------------------------------------
def test_an_act_keeps_the_headings_above_each_section():
    page = b"""<html><body><p class="TOC5">117 Notice....90</p><p class="ActHead2">Part 2-2 Standards</p>
      <p class="ActHead5">117 Requirement for <i>notice</i></p><p class="subsection">(1) An employer must not</p>
      <table><tr><td><p>1 year</p></td><td><p>1 week</p></td></tr></table>
      <p class="ActHead5">118 Awards</p><p>Other rules</p><p class="ActHead2">Part 2-3 More</p><p>Last</p></body></html>"""
    assert library.read_html(page) == [
        (("Part 2-2 Standards", "117 Requirement for notice"), "(1) An employer must not\n1 year | 1 week"),
        (("Part 2-2 Standards", "118 Awards"), "Other rules"),
        (("Part 2-3 More",), "Last")]


def test_web_pages_leave_out_menus_and_dont_repeat_lists():
    page = b"<nav><li>Menu</li></nav><main><h1>Cooling</h1><ul><li><p>To 21C in 2 hours</p></li></ul></main>"
    assert library.read_html(page) == [(("Cooling",), "- To 21C in 2 hours")]


def test_scanned_text_is_tidied():
    text = "# Book.pdf\n~ -\nCook.the.meat.at.62.5.degrees..Then.rest.it.\nServe it. Enjoy."
    assert library.read_text(text) == [((), "Cook the meat at 62.5 degrees. Then rest it\nServe it. Enjoy.")]


def test_short_sections_are_joined_and_long_ones_split():
    joined = library.split([(("Part 1", "1 A"), "a"), (("Part 1", "2 B"), "b"), (("Part 2", "3 C"), "c")])
    assert joined == [{"heading": "Part 1 > 1 A; 2 B", "text": "1 A\na\n2 B\nb"},
                      {"heading": "Part 2 > 3 C", "text": "3 C\nc"}]
    words = " ".join(str(n) for n in range(3000))
    pieces = library.split([(("Part 1", "1 A"), words)])
    assert all(len(p["text"]) <= library.PASSAGE_CHARS + 10 and p["text"].startswith("1 A\n") for p in pieces)
    assert " ".join(p["text"][4:] for p in pieces) == words


def test_every_document_is_listed_correctly():
    entries = yaml.safe_load((library.LIBRARY / "library.yaml").read_text(encoding="utf-8"))
    ids = [e["id"] for e in entries]
    assert len(ids) == len(set(ids))
    for entry in entries:
        assert set(entry["agents"]) <= set(chat._agents()) - {"general"}
        assert sum(k in entry for k in ("url", "manual", "path")) == 1
        assert "path" not in entry or (library.ROOT / entry["path"]).is_file()
    for check in yaml.safe_load((library.LIBRARY / "checks.yaml").read_text(encoding="utf-8")):
        for document in check["expect"]:
            assert check["agent"] in entries[ids.index(document)]["agents"], check


def test_missing_manual_document_says_what_to_do(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "FILES", tmp_path)
    entry = {"id": "award", "title": "Award", "agents": [], "manual": "https://fwc.gov.au/a.pdf"}
    with pytest.raises(library.LibraryError, match="save https://fwc.gov.au/a.pdf as library_files/award.pdf"):
        library.read(entry)
    (tmp_path / "award.md").write_text("# 1 Title\nText")
    pages, version = library.read(entry)
    assert pages == [(entry["manual"], [(("1 Title",), "Text")])] and version.startswith("saved ")


# --- Storing ---------------------------------------------------------------
def test_store_replaces_a_document_only_when_it_changes(db, monkeypatch):
    embedded = []

    def voyage(endpoint, inputs, **_):
        embedded.append(inputs[0])
        return {"data": [{"data": [{"index": i, "embedding": [i]} for i in reversed(range(len(inputs[0])))]}]}
    monkeypatch.setattr(library, "voyage", voyage)
    entry = {"id": "award", "title": "Award", "agents": ["fair-work"]}
    old = [{"heading": "1", "text": "a"}, {"heading": "2", "text": "b"}]
    assert library.store(entry, old, "v1") is True
    assert [r["embedding"] for r in db.maestro_library.find().sort("position", 1)] == [[0], [1]]
    assert library.store({**entry, "agents": ["hr-pro"]}, old, "v2") is False
    assert len(embedded) == 1
    assert {(tuple(r["agents"]), r["version"]) for r in db.maestro_library.find()} == {(("general", "hr-pro"), "v2")}
    assert library.store(entry, [{"heading": "1", "text": "new"}], "v3") is True
    assert [r["text"] for r in db.maestro_library.find()] == ["new"]

    # A load that stopped after adding the new passages but before removing the old
    db.maestro_library.insert_one({"document": "award", "digest": "old", "text": "superseded", "version": "v2"})
    assert library.store(entry, [{"heading": "1", "text": "new"}], "v3") is False
    assert [r["text"] for r in db.maestro_library.find()] == ["new"]


def test_store_uploads_a_long_document_in_parts(db, monkeypatch):
    monkeypatch.setattr(library, "UPLOAD_ROWS", 2)
    monkeypatch.setattr(library, "_embed", lambda passages: [[i] for i in range(len(passages))])
    passages = [{"heading": str(i), "text": f"text {i}"} for i in range(5)]
    assert library.store({"id": "act", "title": "Act", "agents": []}, passages, "v1") is True
    assert [(r["position"], r["text"], r["embedding"]) for r in db.maestro_library.find().sort("position", 1)] == [
        (i, f"text {i}", [i]) for i in range(5)]


def test_the_database_address_is_never_logged():
    """It holds the password, and people share what a command prints."""
    call = re.compile(r"^[ \t]*(?:self\.)?(?:log|logger|logging|print|click)\b[.\w]*\((?:[^()]|\([^()]*\))*\)", re.M)
    address = re.compile(r"\{(?:mongo\w*_)?uri\}|, *(?:mongo\w*_)?uri\b(?! *=)", re.I)
    shown = [f"{path}: {found[0]}" for path in (library.ROOT / "app").rglob("*.py")
             for found in call.finditer(path.read_text(encoding="utf-8")) if address.search(found[0])]
    assert not shown


def test_each_passage_links_to_the_page_it_came_from(monkeypatch):
    entry = {"id": "advice", "title": "Advice", "agents": [], "url": ["https://a.au/cooling", "https://a.au/allergens"]}
    monkeypatch.setattr(library, "entries", lambda: [entry])
    monkeypatch.setattr(library, "_download", lambda url: f"<h1>{url[13:]}</h1><p>Text</p>".encode())
    [(_, passages, _)] = library._prepare(())
    assert [(p["heading"], p["url"]) for p in passages] == [
        ("cooling", "https://a.au/cooling"), ("allergens", "https://a.au/allergens")]


def test_big_documents_are_embedded_in_batches(monkeypatch):
    sizes = []

    def voyage(endpoint, inputs, **_):
        sizes.append(sum(map(len, inputs[0])))
        return {"data": [{"data": [{"index": i, "embedding": [0]} for i in range(len(inputs[0]))]}]}
    monkeypatch.setattr(library, "voyage", voyage)
    assert len(library._embed([{"heading": "h", "text": "x" * 2_800}] * 200)) == 200
    assert len(sizes) == 9 and max(sizes) <= library.BATCH_CHARS


def test_a_batch_that_is_too_big_is_split_in_order(monkeypatch):
    def voyage(endpoint, inputs, **_):
        if len(inputs[0]) > 2:
            response = NS(status_code=400, text='{"detail": "too many tokens"}')
            raise library.requests.HTTPError(response=response)
        return {"data": [{"data": [{"index": i, "embedding": [t]} for i, t in enumerate(inputs[0])]}]}
    monkeypatch.setattr(library, "voyage", voyage)
    found = library._embed([{"heading": "", "text": str(n)} for n in range(5)])
    assert found == [[f"\n{n}"] for n in range(5)]


# --- Searching -------------------------------------------------------------
class FakeCollection:
    def __init__(self, meaning, words):
        self.results, self.pipelines = {"$vectorSearch": meaning, "$search": words}, []

    def aggregate(self, pipeline):
        self.pipelines.append(pipeline)
        found = self.results[next(iter(pipeline[0]))]
        if isinstance(found, Exception):
            raise found
        return found


@pytest.fixture
def atlas(monkeypatch):
    def setup(meaning, words, scores=None):
        fake = FakeCollection(meaning, words)
        monkeypatch.setattr(knowledge, "_get_db", lambda: {knowledge.COLLECTION: fake})

        def voyage(endpoint, **body):
            if endpoint == "contextualizedembeddings":
                return {"data": [{"data": [{"embedding": [0.1], "index": 0}]}]}
            if scores is None:
                raise RuntimeError("down")
            fake.ranked = body["documents"]
            return {"data": [{"index": i, "relevance_score": s} for i, s in scores], "usage": {"total_tokens": 10_000}}
        monkeypatch.setattr(knowledge, "voyage", voyage)
        return fake
    return setup


def test_search_joins_both_ways_and_ranks_them(atlas):
    fake = atlas([passage(1), passage(2)], [passage(3), passage(2)], scores=[(2, 0.9), (0, 0.5), (1, 0.1)])
    found, cost = knowledge.search("fair-work", "notice")
    assert fake.ranked[0].endswith("Text 2")  # found both ways, so it goes first
    assert len(found) == 2 and found[1]["_id"] == 2  # the 0.1 one isn't relevant enough
    assert cost == pytest.approx(0.0005)
    filters = json.dumps(fake.pipelines)
    assert '"filter": {"agents": "fair-work"}' in filters and '"value": "fair-work"' in filters


def test_search_copes_when_part_of_it_fails(atlas):
    atlas(RuntimeError(), [passage(3)])
    assert [p["_id"] for p in knowledge.search("fair-work", "x")[0]] == [3]
    atlas(RuntimeError(), RuntimeError())
    with pytest.raises(knowledge.KnowledgeError):
        knowledge.search("fair-work", "x")
    atlas([], [])
    assert knowledge.search("fair-work", "x") == ([], 0.0)


def test_documents_lists_what_is_loaded_for_an_agent(db, monkeypatch):
    db.maestro_library.insert_many([passage(0), passage(1), {**passage(2), "agents": ["hr-pro"], "position": 0}])
    assert knowledge.documents("fair-work") == [{"title": "Award", "version": "v1"}]
    assert knowledge.documents("cuisine-pro") == []
    monkeypatch.delenv("VOYAGE_API_KEY")
    assert knowledge.documents("fair-work") == []


# --- In answers ------------------------------------------------------------
from tests.support.maestro import answer, claude, reply, text  # noqa: E402,F401

CALL = ({"type": "tool_use", "id": "t1", "name": "search_library", "input": {}},
        {"type": "input_json_delta", "partial_json": '{"query": "notice period"}'})


@pytest.fixture
def loaded(monkeypatch):
    asked = []
    monkeypatch.setattr(chat, "documents", lambda agent_id: [{"title": "Award", "version": "v1"}])

    def search(agent_id, query):
        asked.append((agent_id, query))
        return [passage(1)], 0.001
    monkeypatch.setattr(chat, "search", search)
    return asked


def ask(meter=None):
    return list(chat._ask_claude("fair-work", [{"role": "user", "content": "Notice?"}], meter or Meter()))


def test_claude_searches_the_library_and_cites_it(claude, loaded):  # noqa: F811
    cited = {"type": "search_result_location", "source": "https://fwc.gov.au/a", "title": "Award: 1 Clause",
             "cited_text": "Text 1", "search_result_index": 0, "start_block_index": 0, "end_block_index": 1}
    claude.replies = [reply("tool_use", CALL), reply("end_turn", answer("One week.", cited))]
    meter = Meter()
    assert ask(meter) == [
        {"type": "status", "text": "Checking the library…"}, text("One week."),
        {"type": "sources", "sources": [{"url": "https://fwc.gov.au/a", "title": "Award"}]}]
    assert loaded == [("fair-work", "notice period")] and meter.cost > 0.001
    first, second = (r[0] for r in claude.requests)
    assert "- Award, v1" in first["system"] and first["tools"][-1]["name"] == "search_library"
    result = second["messages"][-1]["content"][0]
    assert result["tool_use_id"] == "t1" and result["content"][0]["citations"] == {"enabled": True}
    assert result["content"][0]["content"] == [{"type": "text", "text": "Text 1"}]


def test_sources_name_the_page_when_a_document_has_several(claude, loaded):  # noqa: F811
    cited = [{"type": "search_result_location", "source": f"https://a.au/{n}", "title": f"Advice: {n} > Part",
              "cited_text": "x", "search_result_index": 0, "start_block_index": 0, "end_block_index": 1}
             for n in ("cooling", "allergens", "cooling")]
    claude.replies = [reply("end_turn", answer("Ok", *cited))]
    assert ask()[-1]["sources"] == [{"url": "https://a.au/cooling", "title": "Advice"},
                                    {"url": "https://a.au/allergens", "title": "Advice: allergens"}]


def test_library_searches_are_limited(claude, loaded):  # noqa: F811
    claude.replies = [reply("tool_use", CALL)] * (chat.MAX_LIBRARY_ROUNDS + 1) + [reply("end_turn", answer("Ok"))]
    assert text("Ok") in ask()
    assert len(loaded) == chat.MAX_LIBRARY_ROUNDS
    assert "No more searches" in claude.requests[-1][0]["messages"][-1]["content"][0]["content"]


def test_a_failed_library_search_doesnt_stop_the_answer(claude, loaded, monkeypatch):  # noqa: F811
    def fail(*_):
        raise knowledge.KnowledgeError("down")
    monkeypatch.setattr(chat, "search", fail)
    claude.replies = [reply("tool_use", CALL), reply("end_turn", answer("Ok"))]
    assert text("Ok") in ask()
    assert claude.requests[1][0]["messages"][-1]["content"][0]["is_error"] is True


def test_without_a_library_claude_isnt_offered_one(claude, monkeypatch):  # noqa: F811
    monkeypatch.setattr(chat, "documents", lambda agent_id: [])
    claude.replies = [reply("end_turn", answer("Ok"))]
    ask()
    sent = claude.requests[0][0]
    assert "Your library holds" not in sent["system"] and len(sent["tools"]) == len(chat.TOOLS)


def test_the_backup_model_gets_matching_passages(loaded, monkeypatch):
    import openai
    sent = {}

    class Stream(list):
        __enter__ = lambda self: self
        __exit__ = lambda self, *a: None
    monkeypatch.setattr(openai, "OpenAI", lambda **_: NS(chat=NS(completions=NS(
        create=lambda **kw: sent.update(kw) or Stream()))))
    list(chat._ask_openai("fair-work", [{"role": "user", "content": "Notice?"}], Meter()))
    assert loaded == [("fair-work", "Notice?")]
    assert '<passage from="Award: 1 Clause">\nText 1\n</passage>' in sent["messages"][0]["content"]
