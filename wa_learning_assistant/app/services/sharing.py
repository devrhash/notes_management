"""Who can see a note, sharing single notes with other users, and comments on shared notes.

Rules:
- The owner can do everything with a note.
- A user the note is shared with can read it, play its audio, and read and write comments. Nothing more.
- Each comment notifies the other people on the note (the owner and every recipient), not its author.
"""
from __future__ import annotations

from app.interfaces import Notifier
from app.models import Note, NoteComment, NoteShare, User
from app.repositories import UnitOfWork
from app.services import push

MAX_COMMENT = 4000


class Forbidden(Exception):
    """The user can see the note but may not do this to it."""


class NotFound(Exception):
    """The note does not exist, or the user may not see it (the two look the same, so ids do not leak)."""


def readable_note(uow: UnitOfWork, user: User, note_id: int) -> Note:
    note = uow.notes.get(note_id)
    if note is None or (note.user_id != user.id and uow.shares.find(note_id, user.id) is None):
        raise NotFound
    return note


def owned_note(uow: UnitOfWork, user: User, note_id: int) -> Note:
    note = readable_note(uow, user, note_id)
    if note.user_id != user.id:
        raise Forbidden("Only the owner can do this")
    return note


def share(uow: UnitOfWork, notifier: Notifier, note: Note, owner: User, email: str) -> NoteShare:
    """Share with the user who signed in with this email. No email is sent; the note shows in their Shared folder.
    Raise ValueError when there is no such user or it is the owner."""
    recipient = uow.users.by_email(email.strip().lower())
    if recipient is None:
        raise ValueError("No user with this email. The person must sign in to the app one time first.")
    if recipient.id == owner.id:
        raise ValueError("You cannot share a note with yourself")
    existing = uow.shares.find(note.id, recipient.id)
    if existing is not None:
        return existing
    s = uow.shares.add(NoteShare(note=note, recipient=recipient))
    # notify_user saves the share first, so a slow or failed push does not lose it.
    push.notify_user(uow, notifier, recipient.id, push.shared_message(note, owner.name))
    return s


def unshare(uow: UnitOfWork, note: Note, recipient_id: str) -> None:
    s = uow.shares.find(note.id, recipient_id)
    if s is not None:
        uow.shares.delete(s)
    # The former recipient's WhatsApp number stops getting the questions of this note.
    contact = uow.wa_contacts.by_user(recipient_id)
    if contact is not None:
        sub = uow.wa_subscriptions.find(note.id, contact.id)
        if sub is not None and sub.added_by_id == recipient_id:
            uow.wa_subscriptions.delete(sub)


def shares_of(uow: UnitOfWork, note: Note) -> list[NoteShare]:
    return uow.shares.for_note(note.id)


def shared_with(uow: UnitOfWork, user: User, limit: int = 100) -> list[tuple[Note, NoteShare]]:
    """Notes other users shared with this user, the newest share first."""
    return uow.shares.shared_with(user.id, limit)


def add_comment(uow: UnitOfWork, notifier: Notifier, note: Note, author: User, text: str) -> NoteComment:
    text = text.strip()
    if not text:
        raise ValueError("The comment is empty")
    comment = uow.comments.add(NoteComment(note=note, author=author, text=text[:MAX_COMMENT]))
    people = {note.user_id} | {s.recipient_id for s in shares_of(uow, note)}
    message = push.comment_message(note, author.name, comment.text)
    # notify_user saves the comment first, so a slow or failed push does not lose it.
    push.notify_many(uow, notifier, sorted(people - {author.id}), message)
    return comment


def delete_comment(uow: UnitOfWork, note: Note, user: User, comment_id: int) -> None:
    """The author can delete a comment. The owner of the note can delete any comment on it."""
    comment = uow.comments.get(comment_id)
    if comment is None or comment.note_id != note.id:
        raise NotFound
    if user.id not in (comment.author_id, note.user_id):
        raise Forbidden("You can delete only your own comments")
    uow.comments.delete(comment)
