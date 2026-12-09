from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.adapters.whatsapp import TwilioWhatsApp, twilio_signature
from app.interfaces import WhatsAppMessage
from app.main import create_app
from app.models import Question, ReviewLog, WhatsAppCard
from app.services import whatsapp as svc
from scripts import jobs
from tests.conftest import BOB, FakeWhatsApp, sign_in

TEXT = ("Lens power is one over focal length. A convex lens makes light rays meet. "
        "A concave lens spreads light rays out. Power is measured in dioptres.")
ALICE_PHONE, BOB_PHONE, GUEST_PHONE = "+919800000001", "+919800000002", "+919800000003"
WEBHOOK = "http://testserver/api/whatsapp/webhook"


def make_note(client, text=TEXT, headers=None):
    note_id = client.post("/api/notes", data={"text": text, "topic": "physics/optics"}, headers=headers).json()["id"]
    assert client.post(f"/api/notes/{note_id}/questions/generate", headers=headers).status_code == 200
    return note_id


def incoming(client, phone, body="", payload="", signature=None):
    """Twilio calls the webhook for one WhatsApp message (the reply runs as a background task)."""
    form = {"From": f"whatsapp:{phone}", "To": "whatsapp:+14155238886", "Body": body}
    if payload:
        form["ButtonPayload"] = payload
    sig = signature if signature is not None else twilio_signature(FakeWhatsApp.AUTH_TOKEN, WEBHOOK, form)
    return client.post("/api/whatsapp/webhook", data=form, headers={"X-Twilio-Signature": sig})


def link(client, phone, headers=None):
    code = client.post("/api/whatsapp/link", headers=headers).json()
    assert code["message"] == f"LINK {code['code']}" and code["number"] == "+14155238886"
    assert incoming(client, phone, code["message"]).status_code == 200
    return code


# ---- Numbers, codes and the webhook --------------------------------------------------------------------------


@pytest.mark.parametrize(("raw", "phone"), [("+91 98000-00001", "+919800000001"), ("0091 9800000001", "+919800000001"),
                                            ("whatsapp:+14155238886", "+14155238886")])
def test_phone_numbers_are_normalized(raw, phone):
    assert svc.normalize_phone(raw) == phone


@pytest.mark.parametrize("raw", ["9800000001", "+0123456789", "+91 98", "call me"])
def test_numbers_without_a_country_code_are_refused(raw):
    with pytest.raises(ValueError):
        svc.normalize_phone(raw)


def test_webhook_needs_a_valid_twilio_signature(client, whatsapp):
    assert incoming(client, ALICE_PHONE, "HELP", signature="").status_code == 403
    assert incoming(client, ALICE_PHONE, "HELP", signature="d3Jvbmc=").status_code == 403
    r = incoming(client, ALICE_PHONE, "HELP")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/xml")
    assert "not connected" in whatsapp.last.text  # an unknown number gets no questions


def test_without_twilio_settings_there_is_no_whatsapp(settings, container):
    container.whatsapp = None
    with TestClient(create_app(settings, container), headers={"Authorization": "Bearer alice-token"}) as c:
        assert c.get("/api/whatsapp").json()["available"] is False
        assert c.post("/api/whatsapp/link").status_code == 503
        assert incoming(c, ALICE_PHONE, "HELP").status_code == 404


def test_twilio_adapter_sends_a_template_or_text_with_the_hint():
    calls = []

    class Client:
        def post(self, url, data, auth):
            calls.append((url, data, auth))
            return type("R", (), {"status_code": 201})()

    t = TwilioWhatsApp("AC1", "tok", "whatsapp:+14155238886", {"question": "HXq", "answer": ""}, client=Client())
    t.send(WhatsAppMessage(to=ALICE_PHONE, text="Q?", kind="question", hint="Reply 0"))
    t.send(WhatsAppMessage(to=ALICE_PHONE, text="A!", kind="answer", hint="Reply 1, 2 or 3"))
    (url, q, auth), (_, a, _) = calls
    assert url.endswith("/Accounts/AC1/Messages.json") and auth == ("AC1", "tok")
    assert q["From"] == "whatsapp:+14155238886" and q["To"] == f"whatsapp:{ALICE_PHONE}"
    assert q["ContentSid"] == "HXq" and q["ContentVariables"] == '{"1": "Q?"}' and "Body" not in q
    assert a["Body"] == "A!\n\nReply 1, 2 or 3"  # no template for answers: text and typed replies
    assert t.valid_signature("https://x/hook", {"A": "1"}, twilio_signature("tok", "https://x/hook", {"A": "1"}))
    assert not t.valid_signature("https://x/hook", {"A": "2"}, twilio_signature("tok", "https://x/hook", {"A": "1"}))


# ---- Your own number -----------------------------------------------------------------------------------------


def test_link_your_number_with_a_one_time_code(client, whatsapp):
    assert client.get("/api/whatsapp").json() == {"available": True, "number": "+14155238886", "linked": None}
    code = link(client, ALICE_PHONE)
    assert "linked" in whatsapp.last.text and whatsapp.last.to == ALICE_PHONE
    assert client.get("/api/whatsapp").json()["linked"] == {"phone": ALICE_PHONE, "opted_out": False}

    incoming(client, BOB_PHONE, code["message"])  # a used code does not work again
    assert "not valid" in whatsapp.last.text
    sign_in(client, BOB)
    bob_code = client.post("/api/whatsapp/link", headers=BOB).json()
    incoming(client, ALICE_PHONE, bob_code["message"])  # Alice's number cannot also be Bob's
    assert "another account" in whatsapp.last.text

    assert client.delete("/api/whatsapp/link").status_code == 204
    assert client.get("/api/whatsapp").json()["linked"] is None


def test_review_your_own_questions_on_whatsapp(client, container, whatsapp):
    note_id = make_note(client)
    link(client, ALICE_PHONE)

    incoming(client, ALICE_PHONE, "", payload="START")  # the "Start review" button
    q = whatsapp.last
    assert q.kind == "question" and "(4 left today)" in q.text and "physics › optics" in q.text
    assert q.hint == svc.QUESTION_HINT

    incoming(client, ALICE_PHONE, "3")  # a rating before the answer shows the answer first
    assert whatsapp.last.kind == "answer" and "Answer:" in whatsapp.last.text
    incoming(client, ALICE_PHONE, "Good", payload="GOOD")
    assert whatsapp.last.kind == "question" and whatsapp.last.text.startswith("👍 Saved.")
    # A new question rated Good comes back in some minutes (an FSRS learning step): still 4 today.
    assert "(4 left today)" in whatsapp.last.text
    incoming(client, ALICE_PHONE, "0")
    incoming(client, ALICE_PHONE, "4")  # Easy: the next time is days away
    assert "(3 left today)" in whatsapp.last.text

    with container.unit_of_work() as uow:  # the owner's own schedule changed: no card, one review log
        assert uow.session.query(ReviewLog).count() == 2
        assert uow.session.query(WhatsAppCard).count() == 0
        reviewed = [q for q in uow.session.query(Question).filter_by(note_id=note_id) if q.logs]
        assert len(reviewed) == 2
    assert client.get("/api/reviews/stats").json()["due_today"] == 3  # the Review page agrees


def test_stop_and_start(client, whatsapp, container):
    make_note(client)
    link(client, ALICE_PHONE)
    incoming(client, ALICE_PHONE, "stop")
    assert "no more messages" in whatsapp.last.text
    incoming(client, ALICE_PHONE, "0")
    assert "You stopped" in whatsapp.last.text
    with container.unit_of_work() as uow:
        assert svc.send_reminders(uow, container.whatsapp, datetime.now(UTC) + timedelta(days=1)) == 0
    incoming(client, ALICE_PHONE, "start")
    assert whatsapp.last.kind == "question"


# ---- A number that the owner adds to a note -------------------------------------------------------------------


def test_owner_adds_a_number_that_must_confirm_with_the_code(client, container, whatsapp):
    note_id = make_note(client)
    r = client.post(f"/api/notes/{note_id}/whatsapp", json={"phone": "+91 98000 00003", "name": "Guest"})
    assert r.status_code == 201
    added = r.json()
    assert added["subscriber"]["phone"] == GUEST_PHONE and added["subscriber"]["confirmed"] is False
    assert added["code"]["message"].startswith("LINK ")
    assert whatsapp.sent == []  # nothing goes to a number before the person confirms it

    incoming(client, GUEST_PHONE, "START")
    assert "not connected" in whatsapp.last.text
    incoming(client, BOB_PHONE, added["code"]["message"])  # the code works only from the added number
    assert "different number" in whatsapp.last.text
    incoming(client, GUEST_PHONE, added["code"]["message"])
    assert "Alice's notes" in whatsapp.last.text
    assert client.get(f"/api/notes/{note_id}/whatsapp").json()[0]["confirmed"] is True

    incoming(client, GUEST_PHONE, "START")
    assert "(4 left today)" in whatsapp.last.text  # the questions made before the number was added
    incoming(client, GUEST_PHONE, "0")
    incoming(client, GUEST_PHONE, "1")  # Again

    with container.unit_of_work() as uow:  # the guest has their own card; Alice's schedule did not change
        card = uow.session.query(WhatsAppCard).one()
        assert card.reviews == 1 and card.last_rating == 1
        assert uow.session.query(ReviewLog).count() == 0
    assert client.get("/api/reviews/stats").json()["due_today"] == 4

    again = client.post(f"/api/notes/{note_id}/whatsapp", json={"phone": GUEST_PHONE}).json()
    assert again["code"] is None  # already confirmed: no new code


def test_only_the_owner_adds_numbers_and_never_their_own(client):
    note_id = make_note(client)
    sign_in(client, BOB)
    client.post(f"/api/notes/{note_id}/shares", json={"email": "bob@example.com"})
    r = client.post(f"/api/notes/{note_id}/whatsapp", json={"phone": GUEST_PHONE}, headers=BOB)
    assert r.status_code == 403
    link(client, ALICE_PHONE)
    r = client.post(f"/api/notes/{note_id}/whatsapp", json={"phone": ALICE_PHONE})
    assert r.status_code == 422 and "your own" in r.json()["detail"]
    r = client.post(f"/api/notes/{note_id}/whatsapp", json={"phone": "12345678"})
    assert r.status_code == 422


def test_questions_made_later_go_to_the_owner_and_every_subscriber(client, container, whatsapp):
    note_id = make_note(client)
    added = client.post(f"/api/notes/{note_id}/whatsapp", json={"phone": GUEST_PHONE}).json()
    incoming(client, GUEST_PHONE, added["code"]["message"])
    link(client, ALICE_PHONE)

    longer = TEXT + "\n\n" + "A prism splits white light into colours. A mirror reflects light rays back."
    client.patch(f"/api/notes/{note_id}", json={"text": longer})
    client.post(f"/api/notes/{note_id}/questions/generate")

    with container.unit_of_work() as uow:
        now = datetime.now(UTC)
        alice = uow.wa_contacts.by_phone(ALICE_PHONE)
        guest = uow.wa_contacts.by_phone(GUEST_PHONE)
        assert svc.due_total(uow, alice, now) == svc.due_total(uow, guest, now) > 4


# ---- A note shared with you ----------------------------------------------------------------------------------


def test_a_shared_note_recipient_opts_in_and_the_share_end_stops_it(client, whatsapp):
    note_id = make_note(client)
    sign_in(client, BOB)
    client.post(f"/api/notes/{note_id}/shares", json={"email": "bob@example.com"})

    r = client.post(f"/api/notes/{note_id}/whatsapp/me", headers=BOB)
    assert r.status_code == 422 and "Link your WhatsApp" in r.json()["detail"]
    link(client, BOB_PHONE, headers=BOB)
    r = client.post(f"/api/notes/{note_id}/whatsapp/me", headers=BOB)
    assert r.status_code == 201 and r.json()["is_me"] is True

    # Bob sees only his own subscription; Alice sees all of them.
    assert [s["phone"] for s in client.get(f"/api/notes/{note_id}/whatsapp", headers=BOB).json()] == [BOB_PHONE]
    assert len(client.get(f"/api/notes/{note_id}/whatsapp").json()) == 1

    incoming(client, BOB_PHONE, "START")
    assert "(4 left today)" in whatsapp.last.text

    client.delete(f"/api/notes/{note_id}/shares/u-bob")
    assert client.get(f"/api/notes/{note_id}/whatsapp").json() == []
    incoming(client, BOB_PHONE, "START")
    assert "No more questions" in whatsapp.last.text

    assert client.post(f"/api/notes/{note_id}/whatsapp/me").status_code == 422  # the owner: not needed


def test_a_retired_question_is_skipped(client, container, whatsapp):
    make_note(client)
    link(client, ALICE_PHONE)
    incoming(client, ALICE_PHONE, "START")
    with container.unit_of_work() as uow:
        current = uow.wa_contacts.by_phone(ALICE_PHONE).current_question_id
    client.post(f"/api/reviews/{current}/retire")
    incoming(client, ALICE_PHONE, "0")
    assert whatsapp.last.kind == "question" and "(3 left today)" in whatsapp.last.text


# ---- The daily reminder --------------------------------------------------------------------------------------


def test_whatsapp_reminder_once_a_day_at_the_contacts_morning(client, container, whatsapp):
    client.patch("/api/me", json={"timezone": "Asia/Kolkata"})  # 08:00 there is 02:30 UTC
    make_note(client)
    link(client, ALICE_PHONE)
    whatsapp.sent.clear()
    day = datetime.combine(datetime.now(UTC).date() + timedelta(days=1), datetime.min.time(), tzinfo=UTC)

    with container.unit_of_work() as uow:
        assert svc.send_reminders(uow, container.whatsapp, day + timedelta(hours=1)) == 0  # 06:30 there
        assert svc.send_reminders(uow, container.whatsapp, day + timedelta(hours=3)) == 1  # 08:30 there
        assert svc.send_reminders(uow, container.whatsapp, day + timedelta(hours=5)) == 0  # once a day
    r = whatsapp.last
    assert r.kind == "reminder" and r.variables == {"1": "4"} and "4 questions" in r.text


def test_no_whatsapp_reminder_without_due_questions_or_for_unconfirmed_numbers(client, container, whatsapp):
    note_id = make_note(client)
    client.post(f"/api/notes/{note_id}/whatsapp", json={"phone": GUEST_PHONE})  # never confirmed
    link(client, BOB_PHONE, headers=BOB)  # Bob has no questions
    whatsapp.sent.clear()
    with container.unit_of_work() as uow:
        assert svc.send_reminders(uow, container.whatsapp, datetime.now(UTC) + timedelta(days=1)) == 0


def test_the_reminders_job_also_sends_whatsapp(client, container, whatsapp, monkeypatch):
    make_note(client)
    link(client, ALICE_PHONE)
    whatsapp.sent.clear()
    monkeypatch.setattr(jobs, "build_container", lambda _settings: container)
    monkeypatch.setattr(jobs, "load_settings", lambda: None)
    tomorrow = datetime.combine(datetime.now(UTC).date() + timedelta(days=1), datetime.min.time(), tzinfo=UTC)
    monkeypatch.setattr(svc, "utcnow", lambda: tomorrow + timedelta(hours=12))
    jobs.main(["reminders"])
    assert [m.kind for m in whatsapp.sent] == ["reminder"]


def test_a_failed_send_is_logged_not_raised(client, container, whatsapp):
    make_note(client)
    link(client, ALICE_PHONE)
    whatsapp.fail = True
    assert incoming(client, ALICE_PHONE, "START").status_code == 200  # Twilio still gets its 200
