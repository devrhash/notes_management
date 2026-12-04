"""Push subscriptions, and sending one notification to every subscribed device."""
from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.interfaces import Notifier, PushMessage, PushTarget, SubscriptionGone
from app.models import Note, PushSubscription

log = logging.getLogger(__name__)


def subscribe(db: Session, endpoint: str, p256dh: str, auth: str, user_agent: str = "") -> PushSubscription:
    sub = db.scalars(select(PushSubscription).where(PushSubscription.endpoint == endpoint)).first()
    if sub is None:
        sub = PushSubscription(endpoint=endpoint)
        db.add(sub)
    sub.p256dh, sub.auth, sub.user_agent = p256dh, auth, user_agent[:255]
    db.flush()
    return sub


def unsubscribe(db: Session, endpoint: str) -> None:
    sub = db.scalars(select(PushSubscription).where(PushSubscription.endpoint == endpoint)).first()
    if sub is not None:
        db.delete(sub)


def notify_all(db: Session, notifier: Notifier, message: PushMessage) -> int:
    """Send to each device; drop devices the push service no longer knows. Return how many got it."""
    sent = 0
    for sub in list(db.scalars(select(PushSubscription))):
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
        heard = note.text if len(note.text) <= 140 else note.text[:139] + "…"
        body = f"I heard: “{heard}”\nWhich topic is it for?"
    elif note.status == "failed":
        body = "I could not transcribe this one, but the audio is saved. Which topic is it for?"
    else:
        body = "I could not hear any speech, but the audio is saved. Which topic is it for?"
    return PushMessage(title="New voice note", body=body, url=f"/inbox/{note.id}", tag=f"note-{note.id}",
                       data={"noteId": note.id})
