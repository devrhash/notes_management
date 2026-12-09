"""Study questions on WhatsApp (through Twilio).

Who gets questions:
- A user links their own number (Settings): it gets the user's own due questions, and the questions of the
  shared notes that the user subscribed to ("Get questions on WhatsApp" on a shared note).
- The owner of a note adds any number to the note: that person gets the questions of that note only.
In both cases nothing is sent before the person sends "LINK <code>" from the number. This proves the number and
is their consent. STOP ends all messages; START begins again.

Each person has their own spaced-repetition schedule. The owner keeps the schedule in questions.fsrs_card (the
same as the Review page); every other contact has a WhatsAppCard for each question. A question without a card is
new, so a subscriber gets the existing questions at once, and every question made later too.

The conversation, one question at a time:
  reminder (once a day) ── Start review ──► question ── Show answer ──► answer ── Again / Hard / Good ──► next …
The person can also type: START, 0 (show the answer), 1 Again, 2 Hard, 3 Good, 4 Easy, STOP, HELP.
"""
from __future__ import annotations

import logging
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.container import Container
from app.interfaces import WhatsAppError, WhatsAppMessage, WhatsAppSender
from app.models import (
    Note,
    Question,
    User,
    WhatsAppCard,
    WhatsAppCode,
    WhatsAppContact,
    WhatsAppSubscription,
    utcnow,
)
from app.repositories import UnitOfWork
from app.services import questions

log = logging.getLogger(__name__)

USER_CODE_TTL = timedelta(hours=1)  # the user is in the app and sends the code at once
INVITE_CODE_TTL = timedelta(days=7)  # the owner passes the code to another person
_PHONE = re.compile(r"\+[1-9]\d{7,14}")

RATINGS = {"1": 1, "AGAIN": 1, "2": 2, "HARD": 2, "3": 3, "GOOD": 3, "4": 4, "EASY": 4}
START_WORDS = {"START", "START REVIEW", "REVIEW", "NEXT", "YES"}
SHOW_WORDS = {"0", "SHOW", "SHOW ANSWER", "ANSWER"}
STOP_WORDS = {"STOP", "UNSUBSCRIBE", "STOP ALL"}

HELP = ("Send START to review your questions, STOP to get no more messages, "
        "or LINK and a code from the app to connect this number.")
QUESTION_HINT = "Reply 0 to see the answer."
ANSWER_HINT = "How well did you remember it? Reply 1 Again · 2 Hard · 3 Good · 4 Easy"


class WhatsAppUnavailable(Exception):
    """The server has no WhatsApp settings (TWILIO_*)."""


# ---- Numbers and codes ------------------------------------------------------------------------------------


def normalize_phone(raw: str) -> str:
    """E.164 (+ and 8 to 15 digits). Spaces, dashes, brackets, "whatsapp:" and a leading 00 are accepted."""
    phone = re.sub(r"[\s\-().]", "", raw.strip().removeprefix("whatsapp:"))
    if phone.startswith("00"):
        phone = "+" + phone[2:]
    if not _PHONE.fullmatch(phone):
        raise ValueError("Write the number with its country code, for example +919876543210")
    return phone


def _new_code(uow: UnitOfWork) -> str:
    while True:
        code = f"{secrets.randbelow(1_000_000):06d}"
        if uow.wa_codes.get(code) is None:
            return code


def start_link(uow: UnitOfWork, user: User, now: datetime | None = None) -> WhatsAppCode:
    """A code that links the number that sends "LINK <code>" to this user. An older code of the user stops working."""
    now = now or utcnow()
    uow.wa_codes.delete_for_user(user.id)
    code = uow.wa_codes.add(WhatsAppCode(code=_new_code(uow), user_id=user.id, expires_at=now + USER_CODE_TTL))
    uow.flush()
    return code


def linked_contact(uow: UnitOfWork, user: User) -> WhatsAppContact | None:
    return uow.wa_contacts.by_user(user.id)


def unlink(uow: UnitOfWork, user: User) -> None:
    """The user's number gets nothing more for this user: no own questions, no shared-note subscriptions.
    If an owner also added the number to a note, it keeps those questions."""
    contact = uow.wa_contacts.by_user(user.id)
    uow.wa_codes.delete_for_user(user.id)
    if contact is None:
        return
    for sub in list(contact.subscriptions):
        if sub.added_by_id == user.id:
            uow.wa_subscriptions.delete(sub)
    contact.user_id = None
    contact.current_question_id = None
    uow.flush()
    uow.refresh(contact)
    if contact.added_by_id is None and not contact.subscriptions:
        uow.wa_contacts.delete(contact)


# ---- Subscriptions to the questions of one note -------------------------------------------------------------


def add_number(uow: UnitOfWork, owner: User, note: Note, raw_phone: str, name: str,
               now: datetime | None = None) -> tuple[WhatsAppSubscription, WhatsAppCode | None]:
    """The owner adds a number to a note. Return the subscription, and the code the person must send from that
    number (None when the number is already confirmed). Raise ValueError for a bad number or the owner's own."""
    now = now or utcnow()
    phone = normalize_phone(raw_phone)
    contact = uow.wa_contacts.by_phone(phone)
    if contact is not None and contact.user_id == owner.id:
        raise ValueError("This is your own WhatsApp number. Your own questions already go to it.")
    if contact is None:
        contact = uow.wa_contacts.add(WhatsAppContact(phone=phone, name=name.strip()[:120], added_by_id=owner.id,
                                                      timezone=owner.timezone, review_hour=owner.review_hour))
        uow.flush()
    sub = uow.wa_subscriptions.find(note.id, contact.id)
    if sub is None:
        sub = uow.wa_subscriptions.add(WhatsAppSubscription(note=note, contact=contact, added_by_id=owner.id))
    code = None
    if not contact.verified:
        uow.wa_codes.delete_for_contact(contact.id)
        code = uow.wa_codes.add(WhatsAppCode(code=_new_code(uow), contact_id=contact.id,
                                             expires_at=now + INVITE_CODE_TTL))
    uow.flush()
    return sub, code


def remove_number(uow: UnitOfWork, note: Note, contact_id: int) -> None:
    sub = uow.wa_subscriptions.find(note.id, contact_id)
    if sub is not None:
        uow.wa_subscriptions.delete(sub)


def subscribe_shared(uow: UnitOfWork, user: User, note: Note) -> WhatsAppSubscription:
    """A user with whom the note is shared gets its questions on their linked number. The caller checks the share."""
    contact = uow.wa_contacts.by_user(user.id)
    if contact is None or not contact.verified:
        raise ValueError("Link your WhatsApp number in Settings first.")
    sub = uow.wa_subscriptions.find(note.id, contact.id)
    if sub is None:
        sub = uow.wa_subscriptions.add(WhatsAppSubscription(note=note, contact=contact, added_by_id=user.id))
        uow.flush()
    return sub


def unsubscribe_shared(uow: UnitOfWork, user: User, note: Note) -> None:
    contact = uow.wa_contacts.by_user(user.id)
    if contact is not None:
        remove_number(uow, note, contact.id)


def subscriptions_for(uow: UnitOfWork, user: User, note: Note) -> list[WhatsAppSubscription]:
    """The owner sees every number on the note. Another user sees only their own subscription."""
    subs = uow.wa_subscriptions.for_note(note.id)
    if note.user_id == user.id:
        return subs
    return [s for s in subs if s.contact.user_id == user.id]


# ---- What is due for a contact ------------------------------------------------------------------------------


@dataclass
class ReviewItem:
    question: Question
    card: WhatsAppCard | None  # None: the owner's own question, or a subscribed question with no card yet
    own: bool  # True: the contact's user owns the question; its schedule is questions.fsrs_card

    @property
    def due(self) -> datetime:
        if self.own:
            return self.question.due
        return self.card.due if self.card is not None else self.question.created_at


def _zone_and_hour(contact: WhatsAppContact) -> tuple[ZoneInfo, int]:
    tz, hour = (contact.user.timezone, contact.user.review_hour) if contact.user else (contact.timezone,
                                                                                       contact.review_hour)
    try:
        return ZoneInfo(tz or "UTC"), hour
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC"), hour


def _end_of_day(contact: WhatsAppContact, now: datetime) -> datetime:
    """Questions due before the person's midnight count as today, like the Review page."""
    zone, _ = _zone_and_hour(contact)
    local = now.astimezone(zone)
    return datetime.combine(local.date() + timedelta(days=1), time.min, tzinfo=zone).astimezone(now.tzinfo)


def due_items(uow: UnitOfWork, contact: WhatsAppContact, now: datetime, limit: int = 50) -> list[ReviewItem]:
    before = _end_of_day(contact, now)
    items: list[ReviewItem] = []
    if contact.user_id:
        items += [ReviewItem(q, None, True) for q in uow.questions.due(contact.user_id, before, limit)]
    items += [ReviewItem(q, card, False)
              for q, card in uow.wa_cards.subscribed_due(contact.id, before, contact.user_id, limit)]

    def key(item: ReviewItem) -> tuple:
        due = item.due
        # SQLite gives times without a zone; compare them all as UTC.
        return (due.replace(tzinfo=None) if due.tzinfo is None else due.astimezone(now.tzinfo).replace(tzinfo=None),
                item.question.id)

    return sorted(items, key=key)[:limit]


def due_total(uow: UnitOfWork, contact: WhatsAppContact, now: datetime) -> int:
    before = _end_of_day(contact, now)
    own = uow.questions.due_count(contact.user_id, before) if contact.user_id else 0
    return own + uow.wa_cards.subscribed_due_count(contact.id, before, contact.user_id)


def item_for(uow: UnitOfWork, contact: WhatsAppContact, question_id: int | None) -> ReviewItem | None:
    """The question, if this contact may still review it (it is active, and owned or subscribed)."""
    q = uow.questions.get(question_id) if question_id is not None else None
    if q is None or not q.active:
        return None
    if contact.user_id and q.user_id == contact.user_id:
        return ReviewItem(q, None, True)
    if uow.wa_subscriptions.subscribed(contact.id, q.note_id):
        return ReviewItem(q, uow.wa_cards.find(contact.id, q.id), False)
    return None


def rate(uow: UnitOfWork, contact: WhatsAppContact, item: ReviewItem, rating: int, now: datetime) -> datetime:
    """Save one answer and schedule the next time. Return that time."""
    if item.own:
        return questions.review(uow, item.question, rating, now).due
    card = item.card
    if card is None:
        card = uow.wa_cards.add(WhatsAppCard(contact_id=contact.id, question_id=item.question.id, fsrs_card="",
                                             due=now))
    card.fsrs_card, card.due = questions.schedule(card.fsrs_card or None, rating, now)
    card.reviews = (card.reviews or 0) + 1
    card.last_rating, card.last_reviewed_at = rating, now
    uow.flush()
    return card.due


# ---- The conversation ----------------------------------------------------------------------------------------


def _text(contact: WhatsAppContact, text: str) -> WhatsAppMessage:
    return WhatsAppMessage(to=contact.phone, text=text)


def _source(q: Question) -> str:
    topic = q.note.topic.path.replace("/", " › ") if q.note and q.note.topic else ""
    return f"\n\n📚 {topic}" if topic else ""


def _next_question(uow: UnitOfWork, contact: WhatsAppContact, now: datetime, before: str = "") -> WhatsAppMessage:
    items = due_items(uow, contact, now, limit=1)
    if not items:
        contact.current_question_id, contact.answer_shown = None, False
        return _text(contact, f"{before}🎉 No more questions for today. Well done!")
    q = items[0].question
    contact.current_question_id, contact.answer_shown = q.id, False
    left = due_total(uow, contact, now)
    text = f"{before}❓ *Question* ({left} left today)\n\n{q.prompt}{_source(q)}"
    return WhatsAppMessage(to=contact.phone, text=text, kind="question", hint=QUESTION_HINT)


def _show_answer(uow: UnitOfWork, contact: WhatsAppContact, now: datetime) -> WhatsAppMessage:
    item = item_for(uow, contact, contact.current_question_id)
    if item is None:
        return _next_question(uow, contact, now)
    contact.answer_shown = True
    q = item.question
    text = f"✅ *Answer:* {q.answer}\n\n_From the note:_ “{q.evidence}”"
    return WhatsAppMessage(to=contact.phone, text=text, kind="answer", hint=ANSWER_HINT)


def _rate_current(uow: UnitOfWork, contact: WhatsAppContact, rating: int, now: datetime) -> WhatsAppMessage:
    item = item_for(uow, contact, contact.current_question_id)
    if item is None:
        return _next_question(uow, contact, now, before="That question is no longer in your list.\n\n")
    if not contact.answer_shown:
        return _show_answer(uow, contact, now)  # rate after you saw the answer
    rate(uow, contact, item, rating, now)
    return _next_question(uow, contact, now, before="👍 Saved.\n\n")


def _link(uow: UnitOfWork, phone: str, code: str, now: datetime) -> WhatsAppMessage:
    rec = uow.wa_codes.valid(code, now)
    if rec is None:
        return WhatsAppMessage(to=phone, text="This code is not valid or it expired. Make a new code in the app.")
    contact = uow.wa_contacts.by_phone(phone)
    if rec.user_id is not None:
        user = uow.users.get(rec.user_id)
        if contact is not None and contact.user_id not in (None, rec.user_id):
            return WhatsAppMessage(to=phone, text="This number is already linked to another account.")
        old = uow.wa_contacts.by_user(rec.user_id)
        if old is not None and old.phone != phone:
            old.user_id = None  # one number for each user: the new one replaces the old one
            uow.flush()
        if contact is None:
            contact = uow.wa_contacts.add(WhatsAppContact(phone=phone))
        contact.user_id = rec.user_id
        contact.name = user.name if user else contact.name
        uow.wa_codes.delete_for_user(rec.user_id)
        text = ("✅ Your WhatsApp is linked. Each day you get one reminder when questions are due.\n\n"
                "Send START to review now, or STOP to get no more messages.")
    else:
        contact = uow.wa_contacts.get(rec.contact_id)
        if contact is None or contact.phone != phone:
            return WhatsAppMessage(to=phone, text="This code is for a different number.")
        inviter = uow.users.get(contact.added_by_id) if contact.added_by_id else None
        uow.wa_codes.delete_for_contact(contact.id)
        who = f" from {inviter.name}'s notes" if inviter else ""
        text = (f"✅ Done. You will get study questions{who}, one reminder a day.\n\n"
                "Send START to review now, or STOP to get no more messages.")
    contact.verified, contact.opted_out, contact.last_inbound_at = True, False, now
    uow.flush()
    return WhatsAppMessage(to=phone, text=text)


def respond(uow: UnitOfWork, raw_phone: str, text: str, payload: str = "",
            now: datetime | None = None) -> list[WhatsAppMessage]:
    """The replies to one incoming message. payload: the id of a tapped button (ButtonPayload), if any."""
    now = now or utcnow()
    try:
        phone = normalize_phone(raw_phone)
    except ValueError:
        return []
    command = " ".join((payload or text or "").strip().upper().split())
    link = re.fullmatch(r"LINK\s*(\d{6})", command)
    if link:
        return [_link(uow, phone, link.group(1), now)]

    contact = uow.wa_contacts.by_phone(phone)
    if contact is None or not contact.verified:
        return [WhatsAppMessage(to=phone, text="This number is not connected yet. In the app, open Settings → "
                                               "WhatsApp, or ask the person who added you for the code. "
                                               "Then send LINK and the code.")]
    contact.last_inbound_at = now
    if command in STOP_WORDS:
        contact.opted_out, contact.current_question_id = True, None
        return [_text(contact, "You will get no more messages. Send START to begin again.")]
    if command in START_WORDS:
        contact.opted_out = False
        return [_next_question(uow, contact, now)]
    if contact.opted_out:
        return [_text(contact, "You stopped the questions. Send START to begin again.")]
    if command in SHOW_WORDS:
        return [_show_answer(uow, contact, now)]
    if command in RATINGS:
        return [_rate_current(uow, contact, RATINGS[command], now)]
    return [_text(contact, HELP)]


def send_all(sender: WhatsAppSender, messages: list[WhatsAppMessage]) -> int:
    sent = 0
    for m in messages:
        try:
            sender.send(m)
            sent += 1
        except WhatsAppError:
            log.exception("WhatsApp message to %s failed", m.to)
    return sent


def handle_incoming(c: Container, phone: str, text: str, payload: str = "") -> None:
    """Background job for the webhook: answer one incoming message. The database work is saved before the
    slow sends, and no connection is held during them."""
    if c.whatsapp is None:
        return
    with c.unit_of_work() as uow:
        messages = [m for m in respond(uow, phone, text, payload) if m.text]
        uow.end_transaction()
    send_all(c.whatsapp, messages)


# ---- The daily reminder ------------------------------------------------------------------------------------


def send_reminders(uow: UnitOfWork, sender: WhatsAppSender | None, now: datetime | None = None) -> int:
    """Run every hour. Each confirmed contact gets one WhatsApp reminder a day, at its review hour or the first run
    after it, and only when questions are due. The reminder is a template, so it may start a conversation."""
    if sender is None:
        return 0
    now = now or utcnow()
    messages = []
    for contact in uow.wa_contacts.reachable():
        zone, hour = _zone_and_hour(contact)
        local = now.astimezone(zone)
        if local.hour < hour or contact.last_reminder_on == local.date():
            continue
        count = due_total(uow, contact, now)
        if count == 0:
            continue
        noun = "question" if count == 1 else "questions"
        contact.last_reminder_on = local.date()  # marked before the send: a second run does not send it again
        messages.append(WhatsAppMessage(
            to=contact.phone, kind="reminder", variables={"1": str(count)}, hint="Reply START to begin.",
            text=f"📚 Time to review! You have {count} {noun} today."))
    uow.end_transaction()
    return send_all(sender, messages)
