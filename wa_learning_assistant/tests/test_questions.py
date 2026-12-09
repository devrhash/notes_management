import json
import sqlite3
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app import questions as rules
from app.adapters.llms import GeminiLLM
from app.adapters.questionmakers import LLMQuestionMaker
from app.interfaces import GeneratedQuestion, QuestionError, QuestionsUnavailable
from app.models import Note, User, make_session_factory
from app.services import questions as svc
from scripts import jobs
from tests.conftest import BOB, subscribe

TEXT = ("Lens power is one over focal length. A convex lens makes light rays meet. "
        "A concave lens spreads light rays out. Power is measured in dioptres.")


def g(kind="qa", prompt="Q?", answer="A", evidence="Lens power is one over focal length"):
    return GeneratedQuestion(kind, prompt, answer, evidence)


# ---- Rules ------------------------------------------------------------------------------------------------


def test_short_notes_give_no_parts():
    assert rules.split_note("too short to ask anything") == []


def test_parts_keep_paragraphs_and_cut_long_transcripts_at_sentences():
    paragraph = " ".join(["word"] * 150) + "."
    parts = rules.split_note(f"{paragraph}\n\n{paragraph}\n\n{paragraph}")
    assert [rules.words(p) for p in parts] == [300, 150]
    transcript = " ".join(f"Sentence number {i} is here." for i in range(200))  # 1000 words, one block
    assert all(rules.words(p) <= rules.MAX_CHUNK_WORDS for p in rules.split_note(transcript))


def test_a_heading_starts_a_new_part_only_after_enough_words():
    long = " ".join(["word"] * 120)
    parts = rules.split_note(f"# One\n\n{long}\n\n# Two\n\n{long}")
    assert len(parts) == 2 and parts[1].startswith("# Two")
    short = rules.split_note("# A\n\nfew words here now ok\n\n# B\n\nand a few more words here to pass")
    assert len(short) == 1


def test_hash_ignores_format_but_not_words():
    assert rules.chunk_hash("**Lens** power") == rules.chunk_hash("Lens   power")
    assert rules.chunk_hash("Lens power") != rules.chunk_hash("Lens powers")


def test_only_questions_with_real_evidence_are_kept():
    kept = rules.valid_questions([
        g(),
        g(prompt="Q2?", evidence="“lens power is ONE over focal length.”"),  # quotes, case and dot differ: same
        g(prompt="Invented?", evidence="Lenses were invented in 1284"),
        g(prompt="Too short?", evidence="Lens"),
        g(prompt="", answer="A"),
        g(kind="essay", prompt="Discuss?"),
        g(kind="cloze", prompt="Lens power is one over focal ....", answer="length"),  # blank written as ....
        g(kind="cloze", prompt="No blank here", answer="x"),
        g(prompt="q?"),  # the same question as the first one
    ], TEXT)
    assert [(q.kind, q.prompt) for q in kept] == [
        ("qa", "Q?"), ("qa", "Q2?"), ("cloze", "Lens power is one over focal ___")]


def test_at_most_the_limit_is_kept():
    assert len(rules.valid_questions([g(prompt=f"Q{i}?") for i in range(9)], TEXT, limit=5)) == 5


# ---- Gemini adapter ---------------------------------------------------------------------------------------


def test_gemini_question_maker_asks_for_json_and_reads_questions():
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        reply = {"questions": [{"kind": "cloze", "question": "Lens power is ___", "answer": "1/f",
                                "evidence": "Lens power is 1/f"}]}
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(reply)}]}}]})

    maker = LLMQuestionMaker(GeminiLLM("k", client=httpx.Client(transport=httpx.MockTransport(handler))), max_per_chunk=3)
    assert maker.generate("note part") == [GeneratedQuestion("cloze", "Lens power is ___", "1/f", "Lens power is 1/f")]
    assert "3 questions or fewer" in seen["body"]["systemInstruction"]["parts"][0]["text"]
    assert seen["body"]["generationConfig"]["responseSchema"]["required"] == ["questions"]
    assert seen["body"]["generationConfig"]["temperature"] == 0.2


def test_gemini_question_maker_errors():
    with pytest.raises(QuestionsUnavailable):
        LLMQuestionMaker(GeminiLLM("")).generate("x")
    bad = LLMQuestionMaker(GeminiLLM("k", client=httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(500)))))
    with pytest.raises(QuestionError):
        bad.generate("x")


# ---- Making questions through the API ---------------------------------------------------------------------


def make_note(client, text=TEXT, topic="physics/optics", headers=None):
    return client.post("/api/notes", data={"text": text, "topic": topic}, headers=headers).json()["id"]


def test_make_questions_now_keeps_only_supported_questions(client, question_maker):
    note_id = make_note(client)
    r = client.post(f"/api/notes/{note_id}/questions/generate")
    assert r.status_code == 200 and r.json() == {"added": 4, "retired": 0, "total": 4}  # the invented one is gone
    qs = client.get(f"/api/notes/{note_id}/questions").json()
    assert {q["evidence"] for q in qs} == {s.strip() for s in TEXT.split(".") if s.strip()}
    # The same text again: nothing new goes to the AI.
    calls = len(question_maker.calls)
    assert client.post(f"/api/notes/{note_id}/questions/generate").json() == {"added": 0, "retired": 0, "total": 4}
    assert len(question_maker.calls) == calls


def test_an_edit_replaces_only_the_changed_part(client, question_maker):
    first = " ".join(["Alpha beta gamma delta."] * 30)  # about 120 words: one part
    second = " ".join(["Lens power is one over focal length."] * 20)
    note_id = make_note(client, text=f"{first}\n\n# Optics\n\n{second}")
    client.post(f"/api/notes/{note_id}/questions/generate")
    before = {q["id"] for q in client.get(f"/api/notes/{note_id}/questions").json()}
    question_maker.calls.clear()

    changed = second.replace("Lens power", "Mirror power")
    client.patch(f"/api/notes/{note_id}", json={"text": f"{first}\n\n# Optics\n\n{changed}"})
    r = client.post(f"/api/notes/{note_id}/questions/generate").json()
    assert len(question_maker.calls) == 1 and "Mirror power" in question_maker.calls[0]  # only the new part
    assert r["retired"] == r["added"] >= 1  # the old part's questions out, the new part's questions in
    after = {q["id"]: q for q in client.get(f"/api/notes/{note_id}/questions").json()}
    kept = [after[i] for i in before & set(after)]
    assert kept and all("Alpha" in q["evidence"] for q in kept)  # the first part kept its questions (and reviews)
    assert any("Mirror power" in q["evidence"] for q in after.values())


def test_question_routes_are_for_the_owner_only(client):
    note_id = make_note(client)
    client.get("/api/me", headers=BOB)
    client.post(f"/api/notes/{note_id}/shares", json={"email": "bob@example.com"})
    assert client.post(f"/api/notes/{note_id}/questions/generate", headers=BOB).status_code == 403
    assert client.get(f"/api/notes/{note_id}/questions", headers=BOB).status_code == 403


def test_make_questions_errors(client, container, question_maker):
    note_id = make_note(client)
    question_maker.fail = True
    assert client.post(f"/api/notes/{note_id}/questions/generate").status_code == 502
    container.question_maker = None
    assert client.post(f"/api/notes/{note_id}/questions/generate").status_code == 503


# ---- The nightly job --------------------------------------------------------------------------------------


def test_nightly_does_changed_filed_notes_and_retries_failures(client, container, question_maker):
    filed = make_note(client)
    make_note(client, topic="")  # still in the Inbox: waits
    with container.unit_of_work() as uow:
        assert svc.run_nightly(uow, container.question_maker).added == 4
        assert svc.notes_to_process(uow) == []  # nothing changed: nothing to do
        assert svc.run_nightly(uow, container.question_maker).added == 0

    client.patch(f"/api/notes/{filed}", json={"text": TEXT + " Glasses use lenses to help the eyes."})
    question_maker.fail = True
    with container.unit_of_work() as uow:
        assert svc.run_nightly(uow, container.question_maker).added == 0
        assert [n.id for n in svc.notes_to_process(uow)] == [filed]  # still waiting: tried again next night
    question_maker.fail = False
    with container.unit_of_work() as uow:
        assert svc.run_nightly(uow, container.question_maker).added == 5


def test_deleting_a_note_deletes_its_questions(client, container):
    note_id = make_note(client)
    client.post(f"/api/notes/{note_id}/questions/generate")
    client.post(f"/api/reviews/{client.get('/api/reviews/due').json()[0]['id']}", json={"rating": 3})
    assert client.delete(f"/api/notes/{note_id}").status_code == 204
    with container.unit_of_work() as uow:
        assert uow.questions.count() == 0


# ---- Reviews ----------------------------------------------------------------------------------------------


def test_review_flow_schedules_the_next_time(client):
    note_id = make_note(client)
    client.post(f"/api/notes/{note_id}/questions/generate")
    assert client.get("/api/reviews/stats").json() == {"due_today": 4, "total": 4}

    due = client.get("/api/reviews/due").json()
    first = due[0]
    assert first["note_topic"] == "physics/optics"
    assert set(first["intervals"]) == {"1", "2", "3", "4"}
    assert first["intervals"]["1"] < first["intervals"]["4"]  # Again comes back sooner than Easy

    r = client.post(f"/api/reviews/{first['id']}", json={"rating": 4, "duration_ms": 2500})
    assert r.status_code == 200 and r.json()["due"] > first["due"]
    assert client.get("/api/reviews/stats").json()["due_today"] == 3  # Easy: days away

    assert client.post(f"/api/reviews/{due[1]['id']}/retire").status_code == 204
    assert client.get("/api/reviews/stats").json() == {"due_today": 2, "total": 3}
    assert client.post(f"/api/reviews/{due[1]['id']}", json={"rating": 3}).status_code == 404


def test_reviews_are_private_and_checked(client):
    note_id = make_note(client)
    client.post(f"/api/notes/{note_id}/questions/generate")
    qid = client.get("/api/reviews/due").json()[0]["id"]
    assert client.get("/api/reviews/due", headers=BOB).json() == []
    assert client.post(f"/api/reviews/{qid}", json={"rating": 3}, headers=BOB).status_code == 404
    assert client.post(f"/api/reviews/{qid}", json={"rating": 5}).status_code == 422


def test_me_sets_time_zone_and_hour(client):
    r = client.patch("/api/me", json={"timezone": "Asia/Kolkata", "review_hour": 7})
    assert r.status_code == 200 and (r.json()["timezone"], r.json()["review_hour"]) == ("Asia/Kolkata", 7)
    assert client.patch("/api/me", json={"timezone": "Mars/Olympus"}).status_code == 422
    assert client.patch("/api/me", json={"review_hour": 24}).status_code == 422


# ---- The daily reminder -----------------------------------------------------------------------------------


def test_reminder_comes_once_a_day_at_the_users_morning(client, container, notifier):
    client.patch("/api/me", json={"timezone": "Asia/Kolkata"})  # 08:00 there is 02:30 UTC
    subscribe(client, "https://push.example/alice")
    client.post(f"/api/notes/{make_note(client)}/questions/generate")
    notifier.sent.clear()
    # Tomorrow at 00:00 UTC: the questions made now are due by then. (A fixed date fails once it is in the past.)
    day = datetime.combine(datetime.now(UTC).date() + timedelta(days=1), datetime.min.time(), tzinfo=UTC)

    with container.unit_of_work() as uow:
        assert svc.send_review_reminders(uow, container.notifier, day + timedelta(hours=1)) == 0  # 06:30 there
        assert svc.send_review_reminders(uow, container.notifier, day + timedelta(hours=3)) == 1  # 08:30 there
        assert notifier.last.url == "/review" and notifier.last.body == "You have 4 questions to review today."
        assert svc.send_review_reminders(uow, container.notifier, day + timedelta(hours=5)) == 0  # once a day
        assert uow.users.get("u-alice").last_review_push_on == day.date()
        assert svc.send_review_reminders(uow, container.notifier, day + timedelta(hours=27)) == 1  # next morning


def test_no_reminder_without_due_questions(client, container, notifier):
    subscribe(client, "https://push.example/alice")
    with container.unit_of_work() as uow:
        assert svc.send_review_reminders(uow, container.notifier, datetime(2026, 12, 5, 9, tzinfo=UTC)) == 0
    assert notifier.sent == []


def test_bad_time_zone_falls_back_to_utc():
    assert svc.user_zone(User(id="x", email="x@x", timezone="Not/AZone")).key == "UTC"


# ---- Jobs script and database upgrade ---------------------------------------------------------------------


def test_jobs_script_runs_both_jobs(monkeypatch, container):
    monkeypatch.setattr(jobs, "load_settings", lambda: None)
    monkeypatch.setattr(jobs, "build_container", lambda _s: container)
    jobs.main(["nightly"])
    jobs.main(["reminders"])
    with pytest.raises(SystemExit):
        jobs.main(["unknown"])


def test_new_columns_are_added_to_an_existing_database(tmp_path):
    db = tmp_path / "v2.db"
    con = sqlite3.connect(db)
    con.execute("create table users (id varchar primary key, email varchar, display_name varchar, created_at datetime)")
    con.execute("create table notes (id integer primary key, user_id varchar, topic_id integer, text text, "
                "audio_key varchar, audio_mime varchar, source varchar, status varchar, content_hash varchar, "
                "mind_map text, created_at datetime)")
    con.execute("insert into users values ('u1', 'a@x.io', '', '2026-01-01')")
    con.commit()
    session = make_session_factory(f"sqlite:///{db}")
    with session() as s:
        user = s.get(User, "u1")
        assert (user.timezone, user.review_hour, user.last_review_push_on) == ("UTC", 8, None)
        assert s.query(Note).count() == 0
