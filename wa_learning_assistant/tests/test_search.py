import pytest

from app.services.search import parse_query
from tests.conftest import BOB, sign_in


def _note(client, text, topic="physics/optics"):
    data = {"text": text}
    if topic:
        data["topic"] = topic
    return client.post("/api/notes", data=data).json()


def _search(client, q, **params):
    r = client.get("/api/search", params={"q": q, **params})
    assert r.status_code == 200, r.text
    return r.json()


def test_every_word_must_match_and_case_is_ignored(client):
    lens = _note(client, "# Lenses\nLens power is one over the FOCAL length.")
    _note(client, "Focal points of a mirror.")
    hits = _search(client, "focal LENS")
    assert [h["note_id"] for h in hits] == [lens["id"]]
    hit = hits[0]
    assert hit["title"] == "Lenses" and hit["topic_path"] == "physics/optics" and hit["has_audio"] is False
    assert hit["snippet"] == "Lenses Lens power is one over the FOCAL length."
    assert [hit["snippet"][a:b] for a, b in hit["highlights"]] == ["Lens", "Lens", "FOCAL"]
    assert hit["matches"] == 3


def test_a_phrase_in_quotes_must_stand_together(client):
    together = _note(client, "The focal\nlength of a lens.")
    _note(client, "The length is not focal here.")
    assert [h["note_id"] for h in _search(client, '"focal length"')] == [together["id"]]
    assert len(_search(client, "focal length")) == 2


def test_more_matches_and_a_match_in_the_title_come_first(client):
    one = _note(client, "Notes\nA lens.")
    many = _note(client, "Notes\nLens, lens and lens.")
    title = _note(client, "Lens basics\nSomething.")
    assert [h["note_id"] for h in _search(client, "lens")] == [title["id"], many["id"], one["id"]]


def test_the_snippet_shows_the_text_around_the_first_match(client):
    text = " ".join(f"word{i}" for i in range(100)) + " refraction " + " ".join(f"tail{i}" for i in range(100))
    _note(client, text)
    hit = _search(client, "refraction")[0]
    assert hit["snippet"].startswith("…") and hit["snippet"].endswith("…")
    assert len(hit["snippet"]) <= 170
    (start, end), = hit["highlights"]
    assert hit["snippet"][start:end] == "refraction"


def test_markdown_marks_are_not_in_the_snippet(client):
    _note(client, "Some **bold lens** and a [link](https://example.com/lens-page).")
    hit = _search(client, "bold")[0]
    assert hit["snippet"] == "Some bold lens and a link."


def test_a_word_only_in_a_link_target_does_not_match(client):
    _note(client, "See [this page](https://example.com/refraction).")
    assert _search(client, "refraction") == []


def test_wildcards_are_plain_characters(client):
    percent = _note(client, "Efficiency is 50% here.")
    _note(client, "Efficiency is 500 here.")
    assert [h["note_id"] for h in _search(client, "50%")] == [percent["id"]]
    assert _search(client, "a_b") == []


def test_topic_filter_includes_subtopics(client):
    optics = _note(client, "lens one", topic="physics/optics")
    physics = _note(client, "lens two", topic="physics")
    _note(client, "lens three", topic="biology")
    inbox = _note(client, "lens four", topic=None)
    ids = {h["note_id"] for h in _search(client, "lens", topic_id=physics["topic_id"])}
    assert ids == {optics["id"], physics["id"]}
    assert inbox["id"] in {h["note_id"] for h in _search(client, "lens")}  # no filter: the inbox too
    assert _search(client, "lens", topic_id=9999) == []


def test_only_your_own_notes(client):
    note = _note(client, "secret lens")
    sign_in(client, BOB)
    client.post(f"/api/notes/{note['id']}/shares", json={"email": "bob@example.com"})
    assert client.get("/api/search", params={"q": "lens"}, headers=BOB).json() == []


def test_bad_queries(client):
    assert client.get("/api/search", params={"q": ""}).status_code == 422
    assert client.get("/api/search", params={"q": '  "" '}).status_code == 422
    assert client.get("/api/search", params={"q": "x" * 201}).status_code == 422


def test_parse_query():
    assert parse_query('lens "focal  length" Lens x') == ["lens", "focal length", "x"]
    assert len(parse_query(" ".join(f"w{i}" for i in range(20)))) == 8
    with pytest.raises(ValueError):
        parse_query('   ""  ')
