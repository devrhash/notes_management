"""Push subscriptions, and sending one notification to every device of a user."""
from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.interfaces import Notifier, PushMessage, PushTarget, SubscriptionGone
from app.models import Note, PushSubscription
from app.textformat import plain_text

log = logging.getLogger(__name__)


def subscribe(db: Session, user_id: str, endpoint: str, p256dh: str, auth: str,
              user_agent: str = "") -> PushSubscription:
    """A device belongs to the user who signed in on it last, so a shared device moves to the new user."""
    sub = db.scalars(select(PushSubscription).where(PushSubscription.endpoint == endpoint)).first()
    if sub is None:
        sub = PushSubscription(endpoint=endpoint)
        db.add(sub)
    sub.user_id, sub.p256dh, sub.auth, sub.user_agent = user_id, p256dh, auth, user_agent[:255]
    db.flush()
    return sub


def unsubscribe(db: Session, user_id: str, endpoint: str) -> None:
    sub = db.scalars(select(PushSubscription).where(PushSubscription.endpoint == endpoint,
                                                    PushSubscription.user_id == user_id)).first()
    if sub is not None:
        db.delete(sub)


def notify_user(db: Session, notifier: Notifier, user_id: str, message: PushMessage) -> int:
    """Send to each device of one user; drop devices the push service no longer knows. Return how many got it."""
    sent = 0
    for sub in list(db.scalars(select(PushSubscription).where(PushSubscription.user_id == user_id))):
        try:
            notifier.send(PushTarget(sub.endpoint, sub.p256dh, sub.auth), message)
            sent += 1
        except SubscriptionGone:
            log.info("Removing expired push subscription %s", sub.id)
            db.delete(sub)
        except Exception:
            log.exception("Push to subscription %s failed", sub.id)
    return sent


def ask_topic_message(note: Note) -> PushMessage:
    if note.text:
        heard = _short(plain_text(note.text), 140)
        body = f"I heard: “{heard}”\nWhich topic is it for?"
    elif note.status == "failed":
        body = "I could not transcribe this one, but the audio is saved. Which topic is it for?"
    else:
        body = "I could not hear any speech, but the audio is saved. Which topic is it for?"
    return PushMessage(title="New voice note", body=body, url=f"/inbox/{note.id}", tag=f"note-{note.id}",
                       data={"noteId": note.id})


def _short(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def shared_message(note: Note, owner_name: str) -> PushMessage:
    about = f": “{_short(plain_text(note.text), 100)}”" if note.text else ""
    return PushMessage(title="A note was shared with you", body=f"{owner_name} shared a note{about}",
                       url=f"/notes/{note.id}", tag=f"share-{note.id}", data={"noteId": note.id})


def comment_message(note: Note, author_name: str, text: str) -> PushMessage:
    return PushMessage(title="New comment", body=f"{author_name}: {_short(text, 140)}",
                       url=f"/notes/{note.id}", tag=f"comment-{note.id}", data={"noteId": note.id})
