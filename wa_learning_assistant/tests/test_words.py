import json

import httpx

from app.adapters.llms import GeminiLLM
from app.adapters.wordexplainers import LLMWordExplainer
from app.config import ProviderConfig, Secrets
from app.registry import build_word_explainer
from tests.conftest import BOB, sign_in


def _note(client, text="Lens power is one over the focal length.", topic="physics/optics"):
    data = {"text": text}
    if topic:
        data["topic"] = topic
    return client.post("/api/notes", data=data).json()


def test_highlight_asks_the_ai_once_and_counts_visits(client, word_explainer):
    note = _note(client)
    r = client.post("/api/words", json={"note_id": note["id"], "term": "  focal length. "})
    assert r.status_code == 201
    word = r.json()
    assert word["term"] == "focal length" and word["topic_path"] == "physics/optics"
    assert word["summary"] == "focal length means something." and word["examples"] == ["an example"]
    assert word["related"] == ["other idea"] and word["visit_count"] == 1
    assert word_explainer.calls == [("focal length", "physics/optics")]

    # The same word again (other case): no new AI call, one more visit.
    again = client.post("/api/words", json={"note_id": note["id"], "term": "Focal Length"})
    assert again.status_code == 200 and again.json()["id"] == word["id"] and again.json()["visit_count"] == 2
    assert len(word_explainer.calls) == 1

    visited = client.post(f"/api/words/{word['id']}/visits")
    assert visited.status_code == 200 and visited.json()["visit_count"] == 3
    assert client.get(f"/api/words/{word['id']}").json()["visit_count"] == 3  # reading does not count


def test_topic_lists_its_words_and_the_words_of_its_subtopics(client):
    optics = _note(client)
    physics = _note(client, text="Power and work.", topic="physics")
    client.post("/api/words", json={"note_id": optics["id"], "term": "lens"})
    client.post("/api/words", json={"note_id": physics["id"], "term": "Work"})
    client.post("/api/words", json={"note_id": physics["id"], "term": "power"})

    rows = client.get(f"/api/topics/{physics['topic_id']}/words").json()
    assert [w["term"] for w in rows] == ["lens", "power", "Work"]
    own = client.get(f"/api/topics/{physics['topic_id']}/words", params={"subtopics": "false"}).json()
    assert [w["term"] for w in own] == ["power", "Work"]
    assert client.get("/api/topics/9999/words").status_code == 404


def test_the_same_word_in_two_topics_is_two_words(client, word_explainer):
    a = _note(client, topic="physics")
    b = _note(client, topic="biology")
    one = client.post("/api/words", json={"note_id": a["id"], "term": "cell"}).json()
    two = client.post("/api/words", json={"note_id": b["id"], "term": "cell"}).json()
    assert one["id"] != two["id"] and len(word_explainer.calls) == 2


def test_errors(client, container, word_explainer):
    inbox_note = _note(client, topic=None)
    r = client.post("/api/words", json={"note_id": inbox_note["id"], "term": "lens"})
    assert r.status_code == 422 and "topic" in r.json()["detail"]

    note = _note(client)
    assert client.post("/api/words", json={"note_id": note["id"], "term": " ... "}).status_code == 422
    long = " ".join(["word"] * 9)
    assert client.post("/api/words", json={"note_id": note["id"], "term": long}).status_code == 422

    word_explainer.fail = True
    assert client.post("/api/words", json={"note_id": note["id"], "term": "lens"}).status_code == 502
    container.word_explainer = None
    assert client.post("/api/words", json={"note_id": note["id"], "term": "lens"}).status_code == 503


def test_only_the_owner_can_use_the_words(client):
    note = _note(client)
    word = client.post("/api/words", json={"note_id": note["id"], "term": "lens"}).json()
    sign_in(client, BOB)
    client.post(f"/api/notes/{note['id']}/shares", json={"email": "bob@example.com"})
    assert client.post("/api/words", json={"note_id": note["id"], "term": "lens"}, headers=BOB).status_code == 403
    assert client.get(f"/api/words/{word['id']}", headers=BOB).status_code == 404
    assert client.post(f"/api/words/{word['id']}/visits", headers=BOB).status_code == 404
    assert client.delete(f"/api/words/{word['id']}", headers=BOB).status_code == 404
    assert client.get(f"/api/topics/{note['topic_id']}/words", headers=BOB).status_code == 404


def test_delete_word(client):
    note = _note(client)
    word = client.post("/api/words", json={"note_id": note["id"], "term": "lens"}).json()
    assert client.delete(f"/api/words/{word['id']}").status_code == 204
    assert client.get(f"/api/words/{word['id']}").status_code == 404


def test_gemini_explainer_sends_the_word_and_topic_but_not_the_note():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        reply = {"summary": "A lens bends light.", "explanation": "It is glass.", "examples": ["glasses", ""],
                 "related": ["focus"]}
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(reply)}]}}]})

    llm = GeminiLLM(api_key="k", client=httpx.Client(transport=httpx.MockTransport(handler)))
    details = LLMWordExplainer(llm).explain("lens", "physics/optics")
    assert details.summary == "A lens bends light." and details.examples == ("glasses",)
    assert seen["body"]["contents"][0]["parts"][0]["text"] == "Word: lens\nTopic: physics/optics"


def test_registry_builds_the_explainer_only_when_configured():
    assert build_word_explainer(None, Secrets()) is None
    explainer = build_word_explainer(ProviderConfig(provider="gemini", model="gemini-2.5-flash"), Secrets())
    assert isinstance(explainer, LLMWordExplainer)
