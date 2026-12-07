from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import ALICE, BOB, subscribe

OGG = ("note.ogg", b"OggS-fake-audio", "audio/ogg; codecs=opus")


def upload(client, files=None, **form):
    return client.post("/api/notes", files=files or {}, data=form)


def test_health_is_public_and_the_rest_needs_a_sign_in(settings, container):
    with TestClient(create_app(settings, container)) as c:
        assert c.get("/api/health").json() == {"ok": True}
        assert c.get("/api/notes").status_code == 401
        assert c.get("/api/notes", headers={"Authorization": "Bearer "}).status_code == 401
        assert c.get("/api/notes", headers={"Authorization": "Bearer wrong"}).status_code == 401
        me = c.get("/api/me", headers=ALICE)
        assert me.status_code == 200
        assert me.json() == {"id": "u-alice", "email": "alice@example.com", "name": "Alice",
                             "timezone": "UTC", "review_hour": 8}


def test_each_user_sees_only_their_own_notes_topics_and_devices(client, notifier):
    upload(client, text="alice private", topic="physics")
    subscribe(client, "https://push.example/alice")
    subscribe(client, "https://push.example/bob", headers=BOB)
    bob_note = client.post("/api/notes", data={"text": "bob private"}, headers=BOB).json()

    assert [n["text"] for n in client.get("/api/notes").json()] == ["alice private"]
    assert [n["text"] for n in client.get("/api/notes", headers=BOB).json()] == ["bob private"]
    assert client.get("/api/topics", headers=BOB).json() == []
    assert client.get(f"/api/notes/{bob_note['id']}").status_code == 404  # not shared: looks missing
    assert client.patch(f"/api/notes/{bob_note['id']}", json={"text": "x"}).status_code == 404
    assert client.delete(f"/api/notes/{bob_note['id']}").status_code == 404

    # Bob's voice note asks only Bob's devices.
    client.post("/api/notes", files={"audio": OGG}, headers=BOB)
    assert notifier.endpoints() == ["https://push.example/bob"]
    assert client.post("/api/push/test").json() == {"sent": 1}
    assert notifier.endpoints()[-1] == "https://push.example/alice"


def test_same_topic_name_for_two_users_is_two_topics(client):
    upload(client, text="a", topic="physics/optics")
    client.post("/api/notes", data={"text": "b", "topic": "physics/optics"}, headers=BOB)
    assert {t["note_count"] for t in client.get("/api/topics").json()} == {1}
    assert {t["note_count"] for t in client.get("/api/topics", headers=BOB).json()} == {1}


def test_topic_counts_include_every_level_below_and_need_a_fixed_number_of_queries(client, container):
    from sqlalchemy import event

    for text, topic in [("a", "physics"), ("b", "physics/optics"), ("c", "physics/optics/lenses"),
                        ("d", "physics/optics/lenses"), ("e", "history/rome")]:
        upload(client, text=text, topic=topic)
    client.post("/api/notes", data={"text": "bob", "topic": "physics/optics"}, headers=BOB)

    def selects_for(path: str) -> tuple[int, list]:
        statements: list[str] = []
        listener = lambda _conn, _cursor, sql, *_args: statements.append(sql)  # noqa: E731
        engine = container.session_factory.kw["bind"]
        event.listen(engine, "before_cursor_execute", listener)
        try:
            body = client.get(path).json()
        finally:
            event.remove(engine, "before_cursor_execute", listener)
        return sum(sql.lstrip().upper().startswith("SELECT") for sql in statements), body

    few, body = selects_for("/api/topics")
    assert {t["path"]: t["note_count"] for t in body} == {
        "history": 1, "history/rome": 1, "physics": 4, "physics/optics": 3, "physics/optics/lenses": 2}
    _, recent = selects_for("/api/topics/recent")
    assert {t["path"]: t["note_count"] for t in recent}["physics/optics/lenses"] == 2

    # More topics do not add queries (no query for each topic).
    for i in range(10):
        upload(client, text=f"x{i}", topic=f"maths/part{i}/sub")
    many, body = selects_for("/api/topics")
    assert len(body) == 26 and many == few


def test_device_moves_to_the_user_who_signed_in_last(client, notifier):
    subscribe(client, "https://push.example/shared-tablet")
    subscribe(client, "https://push.example/shared-tablet", headers=BOB)
    assert client.post("/api/push/test").json() == {"sent": 0}
    assert client.post("/api/push/test", headers=BOB).json() == {"sent": 1}
    # Alice cannot remove Bob's device.
    client.post("/api/push/unsubscribe", json={"endpoint": "https://push.example/shared-tablet"})
    assert client.post("/api/push/test", headers=BOB).json() == {"sent": 1}


def test_voice_upload_is_transcribed_and_asks_every_device_of_the_owner(client, notifier):
    subscribe(client, "https://push.example/phone")
    subscribe(client, "https://push.example/laptop")
    r = upload(client, files={"audio": OGG})
    assert r.status_code == 201
    note_id = r.json()["id"]
    assert r.json()["status"] == "processing"  # the reply comes before transcription

    note = client.get(f"/api/notes/{note_id}").json()  # the background job ran after the reply
    assert note["status"] == "ready" and note["text"] == "lens power is one over focal length"
    assert {t.endpoint for t, _ in notifier.sent} == {"https://push.example/phone", "https://push.example/laptop"}
    msg = notifier.last
    assert msg.url == f"/inbox/{note_id}" and "Which topic" in msg.body and "lens power" in msg.body
    assert [n["id"] for n in client.get("/api/notes", params={"pending": True}).json()] == [note_id]


def test_answering_files_the_note_and_empties_the_inbox(client):
    note_id = upload(client, files={"audio": OGG}).json()["id"]
    r = client.patch(f"/api/notes/{note_id}", json={"topic": "Physics / Optics"})
    assert r.status_code == 200 and r.json()["topic_path"] == "physics/optics"
    assert client.get("/api/notes", params={"pending": True}).json() == []
    assert [t["path"] for t in client.get("/api/topics/recent").json()] == ["physics/optics"]
    topics = {t["path"]: t["note_count"] for t in client.get("/api/topics").json()}
    assert topics == {"physics": 1, "physics/optics": 1}


def test_upload_with_a_topic_does_not_ask(client, notifier):
    subscribe(client)
    r = upload(client, files={"audio": OGG}, topic="history/rome")
    assert r.json()["topic_path"] == "history/rome"
    assert notifier.sent == []


def test_failed_transcription_keeps_audio_and_still_asks(client, notifier, transcriber):
    transcriber.fail = True
    subscribe(client)
    note_id = upload(client, files={"audio": OGG}).json()["id"]
    note = client.get(f"/api/notes/{note_id}").json()
    assert note["status"] == "failed" and note["has_audio"]
    assert "could not transcribe" in notifier.last.body
    fixed = client.patch(f"/api/notes/{note_id}", json={"text": "typed by hand"}).json()
    assert fixed["text"] == "typed by hand" and fixed["status"] == "ready"


def test_audio_round_trip_and_delete(client, container):
    note_id = upload(client, files={"audio": OGG}).json()["id"]
    r = client.get(f"/api/notes/{note_id}/audio")
    assert r.content == b"OggS-fake-audio" and r.headers["content-type"].startswith("audio/ogg")
    assert client.delete(f"/api/notes/{note_id}").status_code == 204
    assert client.get(f"/api/notes/{note_id}").status_code == 404
    assert not any((container.storage.root / "voice").rglob("*.ogg"))


def test_audio_is_stored_under_the_owner(client, container):
    upload(client, files={"audio": OGG})
    assert [p.parts[-4] for p in (container.storage.root / "voice").rglob("*.ogg")] == ["u-alice"]


def test_text_notes_and_topic_listing(client):
    upload(client, text="Founded 753 BC", topic="history/rome")
    upload(client, text="Lens power is 1/f", topic="physics/optics")
    history = next(t for t in client.get("/api/topics").json() if t["path"] == "history")
    notes = client.get("/api/notes", params={"topic_id": history["id"]}).json()
    assert [(n["text"], n["source"], n["topic_path"]) for n in notes] == [("Founded 753 BC", "typed", "history/rome")]


def test_bad_uploads_are_refused(client):
    assert upload(client).status_code == 422
    assert upload(client, text="   ").status_code == 422
    assert upload(client, files={"audio": ("x.txt", b"hello", "text/plain")}).status_code == 415
    assert upload(client, files={"audio": ("e.ogg", b"", "audio/ogg")}).status_code == 422
    big = ("big.ogg", b"0" * (1024 * 1024 + 1), "audio/ogg")
    assert upload(client, files={"audio": big}).status_code == 413
    assert client.patch("/api/notes/999", json={"topic": "x"}).status_code == 404
    assert client.patch("/api/notes/1", json={"topic": ""}).status_code in (404, 422)


def test_expired_subscriptions_are_removed(client, notifier):
    subscribe(client, "https://push.example/old")
    subscribe(client, "https://push.example/new")
    notifier.gone.add("https://push.example/old")
    assert client.post("/api/push/test").json() == {"sent": 1}
    assert client.post("/api/push/test").json() == {"sent": 1}
    assert [t.endpoint for t, _ in notifier.sent] == ["https://push.example/new"] * 2


def test_subscribe_twice_updates_and_unsubscribe_removes(client, notifier):
    subscribe(client)
    subscribe(client)
    assert client.post("/api/push/test").json() == {"sent": 1}
    client.post("/api/push/unsubscribe", json={"endpoint": "https://push.example/abc"})
    assert client.post("/api/push/test").json() == {"sent": 0}


def test_public_key(client, container):
    assert client.get("/api/push/public-key").json() == {"public_key": "BPublicKey"}
    container.vapid_public_key = ""
    assert client.get("/api/push/public-key").status_code == 503


def test_built_frontend_is_served_with_spa_fallback(settings, container, tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>app</html>")
    (dist / "sw.js").write_text("// sw")
    settings.frontend_dist = dist
    with TestClient(create_app(settings, container)) as c:
        assert c.get("/").text == "<html>app</html>"
        assert c.get("/inbox/5").text == "<html>app</html>"
        assert c.get("/sw.js").headers["cache-control"] == "no-cache"
        assert c.get("/api/nope").status_code == 404
        assert c.get("/../../etc/passwd").text == "<html>app</html>"


def test_empty_transcript_message(client, notifier, transcriber):
    transcriber.text = ""
    subscribe(client)
    upload(client, files={"audio": OGG})
    assert "could not hear any speech" in notifier.last.body


def test_times_are_sent_as_utc(client):
    note_id = upload(client, text="x", topic="t").json()["id"]
    created = client.get(f"/api/notes/{note_id}").json()["created_at"]  # read back from SQLite
    assert created.endswith(("Z", "+00:00"))
    assert client.get("/api/topics/recent").json()[0]["last_used_at"].endswith(("Z", "+00:00"))


def test_old_single_user_database_gives_a_clear_error(tmp_path):
    import sqlite3

    import pytest

    from app.models import make_session_factory

    db = tmp_path / "old.db"
    sqlite3.connect(db).execute("create table notes (id integer primary key, text text)").connection.commit()
    with pytest.raises(RuntimeError, match="single-user version"):
        make_session_factory(f"sqlite:///{db}")
