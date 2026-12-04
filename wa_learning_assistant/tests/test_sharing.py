from tests.conftest import BOB, CAROL, sign_in, subscribe

OGG = ("note.ogg", b"OggS-fake-audio", "audio/ogg")


def note_of_alice(client, **form):
    form.setdefault("text", "Lens power is 1/f")
    return client.post("/api/notes", data=form).json()["id"]


def share(client, note_id, email, headers=None):
    return client.post(f"/api/notes/{note_id}/shares", json={"email": email}, headers=headers)


def test_share_shows_in_the_shared_folder_and_notifies_only_the_recipient(client, notifier):
    sign_in(client, BOB)
    subscribe(client, "https://push.example/alice")
    subscribe(client, "https://push.example/bob", headers=BOB)
    note_id = note_of_alice(client, topic="physics/optics")

    r = share(client, note_id, "  Bob@Example.com ")
    assert r.status_code == 201 and r.json()["user"]["email"] == "bob@example.com"
    assert notifier.endpoints() == ["https://push.example/bob"]
    assert notifier.last.url == f"/notes/{note_id}" and "Alice shared a note" in notifier.last.body

    shared = client.get("/api/shared", headers=BOB).json()
    assert [n["id"] for n in shared] == [note_id]
    seen = shared[0]
    assert seen["is_owner"] is False and seen["owner"]["name"] == "Alice" and seen["shared_at"]
    assert seen["topic_id"] is None and seen["topic_path"] is None  # Alice's topics stay private
    assert client.get("/api/shared").json() == []  # not in the owner's own Shared folder
    assert client.get("/api/notes", headers=BOB).json() == []  # not in Bob's own notes
    assert [s["user"]["id"] for s in client.get(f"/api/notes/{note_id}/shares").json()] == ["u-bob"]


def test_recipient_can_read_and_play_but_not_change(client):
    sign_in(client, BOB)
    note_id = client.post("/api/notes", files={"audio": OGG}).json()["id"]
    share(client, note_id, "bob@example.com")

    assert client.get(f"/api/notes/{note_id}", headers=BOB).json()["text"] == "lens power is one over focal length"
    assert client.get(f"/api/notes/{note_id}/audio", headers=BOB).content == b"OggS-fake-audio"
    assert client.patch(f"/api/notes/{note_id}", json={"text": "hacked"}, headers=BOB).status_code == 403
    assert client.patch(f"/api/notes/{note_id}", json={"mind_map": "A -> B"}, headers=BOB).status_code == 403
    assert client.delete(f"/api/notes/{note_id}", headers=BOB).status_code == 403
    assert client.post(f"/api/notes/{note_id}/mind-map/generate", headers=BOB).status_code == 403
    assert share(client, note_id, "carol@example.com", headers=BOB).status_code == 403  # cannot share on
    assert client.get(f"/api/notes/{note_id}/shares", headers=BOB).status_code == 403


def test_share_errors(client):
    note_id = note_of_alice(client)
    assert share(client, note_id, "nobody@example.com").status_code == 422  # never signed in
    assert share(client, note_id, "alice@example.com").status_code == 422  # yourself
    sign_in(client, BOB)
    assert share(client, note_id, "bob@example.com").status_code == 201
    assert share(client, note_id, "bob@example.com").status_code == 201  # twice is the same share
    assert len(client.get(f"/api/notes/{note_id}/shares").json()) == 1
    assert share(client, 999, "bob@example.com").status_code == 404


def test_unshare_removes_access(client):
    sign_in(client, BOB)
    note_id = note_of_alice(client)
    share(client, note_id, "bob@example.com")
    assert client.delete(f"/api/notes/{note_id}/shares/u-bob").status_code == 204
    assert client.get(f"/api/notes/{note_id}", headers=BOB).status_code == 404
    assert client.get("/api/shared", headers=BOB).json() == []
    assert client.get(f"/api/notes/{note_id}/comments", headers=BOB).status_code == 404


def test_comments_notify_everyone_on_the_note_except_the_author(client, notifier):
    for who in (BOB, CAROL):
        sign_in(client, who)
    subscribe(client, "https://push.example/alice")
    subscribe(client, "https://push.example/bob", headers=BOB)
    subscribe(client, "https://push.example/carol", headers=CAROL)
    note_id = note_of_alice(client)
    share(client, note_id, "bob@example.com")
    share(client, note_id, "carol@example.com")
    notifier.sent.clear()

    r = client.post(f"/api/notes/{note_id}/comments", json={"text": "  Is f in metres? "}, headers=BOB)
    assert r.status_code == 201 and r.json()["text"] == "Is f in metres?" and r.json()["author"]["name"] == "Bob"
    assert sorted(notifier.endpoints()) == ["https://push.example/alice", "https://push.example/carol"]
    assert notifier.last.url == f"/notes/{note_id}" and notifier.last.body == "Bob: Is f in metres?"

    notifier.sent.clear()
    client.post(f"/api/notes/{note_id}/comments", json={"text": "Yes"})
    assert sorted(notifier.endpoints()) == ["https://push.example/bob", "https://push.example/carol"]

    comments = client.get(f"/api/notes/{note_id}/comments", headers=CAROL).json()
    assert [(c["author"]["id"], c["text"]) for c in comments] == [("u-bob", "Is f in metres?"), ("u-alice", "Yes")]
    assert [c["can_delete"] for c in comments] == [False, False]  # Carol wrote neither


def test_comment_permissions_and_errors(client):
    sign_in(client, BOB)
    note_id = note_of_alice(client)
    assert client.post(f"/api/notes/{note_id}/comments", json={"text": "x"}, headers=BOB).status_code == 404
    share(client, note_id, "bob@example.com")
    assert client.post(f"/api/notes/{note_id}/comments", json={"text": "   "}, headers=BOB).status_code == 422
    bob_comment = client.post(f"/api/notes/{note_id}/comments", json={"text": "hi"}, headers=BOB).json()
    alice_comment = client.post(f"/api/notes/{note_id}/comments", json={"text": "hello"}).json()

    assert client.delete(f"/api/notes/{note_id}/comments/{alice_comment['id']}", headers=BOB).status_code == 403
    assert client.delete(f"/api/notes/{note_id}/comments/{bob_comment['id']}", headers=BOB).status_code == 204
    # The owner can remove any comment on the note.
    assert client.delete(f"/api/notes/{note_id}/comments/{alice_comment['id']}").status_code == 204
    assert client.delete(f"/api/notes/{note_id}/comments/12345").status_code == 404


def test_deleting_a_note_removes_its_shares_and_comments(client):
    sign_in(client, BOB)
    note_id = note_of_alice(client)
    share(client, note_id, "bob@example.com")
    client.post(f"/api/notes/{note_id}/comments", json={"text": "hi"}, headers=BOB)
    assert client.delete(f"/api/notes/{note_id}").status_code == 204
    assert client.get("/api/shared", headers=BOB).json() == []


def test_push_messages_show_plain_text_not_markdown(client, notifier):
    sign_in(client, BOB)
    subscribe(client, "https://push.example/bob", headers=BOB)
    note_id = note_of_alice(client, text="# Optics\n\n**Lens** power is <u>1/f</u>")
    share(client, note_id, "bob@example.com")
    assert notifier.last.body == "Alice shared a note: “Optics Lens power is 1/f”"
