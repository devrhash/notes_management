"""Push subscriptions, and sending one notification to every device of a user."""
from __future__ import annotations

import logging

from app.interfaces import Notifier, PushMessage, PushTarget, SubscriptionGone
from app.models import Note, PushSubscription
from app.repositories import UnitOfWork
from app.textformat import plain_text

log = logging.getLogger(__name__)


def subscribe(uow: UnitOfWork, user_id: str, endpoint: str, p256dh: str, auth: str,
              user_agent: str = "") -> PushSubscription:
    """A device belongs to the user who signed in on it last, so a shared device moves to the new user."""
    sub = uow.push_subscriptions.by_endpoint(endpoint)
    if sub is None:
        sub = uow.push_subscriptions.add(PushSubscription(endpoint=endpoint))
    sub.user_id, sub.p256dh, sub.auth, sub.user_agent = user_id, p256dh, auth, user_agent[:255]
    uow.flush()
    return sub


def unsubscribe(uow: UnitOfWork, user_id: str, endpoint: str) -> None:
    sub = uow.push_subscriptions.by_endpoint(endpoint, user_id=user_id)
    if sub is not None:
        uow.push_subscriptions.delete(sub)


def notify_user(uow: UnitOfWork, notifier: Notifier, user_id: str, message: PushMessage) -> int:
    """Send to each device of one user; drop devices the push service no longer knows. Return how many got it.
    It ends the current transaction first: the work before it is saved, and no connection is held while the push
    services answer. The devices that are gone are deleted in the next transaction."""
    return notify_many(uow, notifier, [user_id], message)


def notify_many(uow: UnitOfWork, notifier: Notifier, user_ids: list[str], message: PushMessage) -> int:
    """notify_user for each of these users, with one database read before the slow sends."""
    targets = [(sub.id, PushTarget(sub.endpoint, sub.p256dh, sub.auth))
               for user_id in user_ids for sub in uow.push_subscriptions.for_user(user_id)]
    uow.end_transaction()
    sent, gone = 0, []
    for sub_id, target in targets:
        try:
            notifier.send(target, message)
            sent += 1
        except SubscriptionGone:
            log.info("Removing expired push subscription %s", sub_id)
            gone.append(sub_id)
        except Exception:
            log.exception("Push to subscription %s failed", sub_id)
    for sub_id in gone:
        sub = uow.push_subscriptions.get(sub_id)
        if sub is not None:
            uow.push_subscriptions.delete(sub)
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
