import json

import httpx
import pytest

from app import mindmap
from app.adapters.llms import GeminiLLM
from app.adapters.mindmappers import LLMMindMapper
from app.config import ProviderConfig, Secrets
from app.interfaces import MindMapError, MindMapUnavailable
from app.registry import build_mind_mapper


def test_parse_arrows_commas_chains_cycles_and_single_nodes():
    m = mindmap.parse("A -> B\nB → C\n\n C -> A,  D \nE -> F -> G\nH\nA -> B")
    assert m.edges == [("A", "B"), ("B", "C"), ("C", "A"), ("C", "D"), ("E", "F"), ("F", "G")]
    assert m.nodes == ["A", "B", "C", "D", "E", "F", "G", "H"]


@pytest.mark.parametrize("bad", ["A ->", "-> B", "A -> ,", "A -> -> B"])
def test_parse_reports_the_bad_line(bad):
    with pytest.raises(ValueError, match="Line 2"):
        mindmap.parse(f"X -> Y\n{bad}")


def test_parse_limits_the_size():
    with pytest.raises(ValueError, match="more than"):
        mindmap.parse("\n".join(f"n{i} -> n{i + 1}" for i in range(mindmap.MAX_EDGES + 1)))


def test_normalise_groups_targets_by_source():
    assert mindmap.normalise("A -> B\nB -> C\nC -> A\nC -> D\nlonely") == "A -> B\nB -> C\nC -> A, D\nlonely"
    assert mindmap.normalise("") == ""


def test_labels_from_the_ai_cannot_break_the_format():
    text = mindmap.to_text([("speed, velocity", "a -> b")])
    assert mindmap.parse(text).edges == [("speed; velocity", "a - b")]


def test_owner_edits_mind_map_and_it_comes_back_as_nodes_and_edges(client):
    note_id = client.post("/api/notes", data={"text": "x"}).json()["id"]
    r = client.patch(f"/api/notes/{note_id}", json={"mind_map": "A -> B\nB -> C\nC -> A, D"})
    assert r.status_code == 200
    m = r.json()["mind_map"]
    assert m["text"] == "A -> B\nB -> C\nC -> A, D"
    assert m["edges"] == [["A", "B"], ["B", "C"], ["C", "A"], ["C", "D"]] and m["nodes"] == ["A", "B", "C", "D"]
    bad = client.patch(f"/api/notes/{note_id}", json={"mind_map": "A ->"})
    assert bad.status_code == 422 and "Line 1" in bad.json()["detail"]


def test_generate_uses_the_ai_and_saves_the_result(client, mind_mapper):
    note_id = client.post("/api/notes", data={"text": "Lens power is 1/f"}).json()["id"]
    r = client.post(f"/api/notes/{note_id}/mind-map/generate")
    assert r.status_code == 200 and r.json()["mind_map"]["text"] == "A -> B\nB -> C\nC -> A, D"
    assert mind_mapper.seen == ["Lens power is 1/f"]
    assert client.get(f"/api/notes/{note_id}").json()["mind_map"]["text"] == "A -> B\nB -> C\nC -> A, D"


def test_generate_errors(client, container, mind_mapper):
    note_id = client.post("/api/notes", data={"text": "x"}).json()["id"]
    mind_mapper.fail = True
    assert client.post(f"/api/notes/{note_id}/mind-map/generate").status_code == 502
    mind_mapper.fail, mind_mapper.edges = False, []
    assert client.post(f"/api/notes/{note_id}/mind-map/generate").status_code == 502
    container.mind_mapper = None
    assert client.post(f"/api/notes/{note_id}/mind-map/generate").status_code == 503


def test_gemini_adapter_asks_for_json_and_reads_edges():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"], seen["key"] = str(request.url), request.headers["x-goog-api-key"]
        seen["body"] = json.loads(request.content)
        edges = {"edges": [{"from": "A", "to": "B"}, {"from": "C", "to": " "}]}
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(edges)}]}}]})

    g = LLMMindMapper(GeminiLLM("key", model="gemini-test",
                                client=httpx.Client(transport=httpx.MockTransport(handler))))
    assert g.generate("note text") == [("A", "B")]
    assert seen["url"].endswith("/models/gemini-test:generateContent") and seen["key"] == "key"
    assert seen["body"]["generationConfig"]["responseMimeType"] == "application/json"
    assert seen["body"]["contents"][0]["parts"][0]["text"] == "note text"
    schema = seen["body"]["generationConfig"]["responseSchema"]
    assert schema["type"] == "OBJECT" and "additionalProperties" not in schema  # Gemini's own schema form


def test_gemini_errors():
    with pytest.raises(MindMapUnavailable):
        LLMMindMapper(GeminiLLM("")).generate("x")
    bad = LLMMindMapper(GeminiLLM("k", client=httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(429, json={"error": "quota"})))))
    with pytest.raises(MindMapError):
        bad.generate("x")
    junk = LLMMindMapper(GeminiLLM("k", client=httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "not json"}]}}]})))))
    with pytest.raises(MindMapError):
        junk.generate("x")


def test_registry_mind_mapper_is_optional():
    assert build_mind_mapper(None, Secrets()) is None
    m = build_mind_mapper(ProviderConfig(provider="gemini"), Secrets())
    assert isinstance(m, LLMMindMapper) and isinstance(m.llm, GeminiLLM)
