"""Who can see a note, sharing single notes with other users, and comments on shared notes.

Rules:
- The owner can do everything with a note.
- A user the note is shared with can read it, play its audio, and read and write comments. Nothing more.
- Each comment notifies the other people on the note (the owner and every recipient), not its author.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.interfaces import Notifier
from app.models import Note, NoteComment, NoteShare, User
from app.services import push

MAX_COMMENT = 4000


class Forbidden(Exception):
    """The user can see the note but may not do this to it."""


class NotFound(Exception):
    """The note does not exist, or the user may not see it (the two look the same, so ids do not leak)."""


def share_for(db: Session, note_id: int, user_id: str) -> NoteShare | None:
    return db.scalars(select(NoteShare).where(NoteShare.note_id == note_id,
                                              NoteShare.recipient_id == user_id)).first()


def readable_note(db: Session, user: User, note_id: int) -> Note:
    note = db.get(Note, note_id)
    if note is None or (note.user_id != user.id and share_for(db, note_id, user.id) is None):
        raise NotFound
    return note


def owned_note(db: Session, user: User, note_id: int) -> Note:
    note = readable_note(db, user, note_id)
    if note.user_id != user.id:
        raise Forbidden("Only the owner can do this")
    return note


def share(db: Session, notifier: Notifier, note: Note, owner: User, email: str) -> NoteShare:
    """Share with the user who signed in with this email. No email is sent; the note shows in their Shared folder.
    Raise ValueError when there is no such user or it is the owner."""
    recipient = db.scalars(select(User).where(User.email == email.strip().lower())).first()
    if recipient is None:
        raise ValueError("No user with this email. The person must sign in to the app one time first.")
    if recipient.id == owner.id:
        raise ValueError("You cannot share a note with yourself")
    existing = share_for(db, note.id, recipient.id)
    if existing is not None:
        return existing
    s = NoteShare(note=note, recipient=recipient)
    db.add(s)
    db.commit()
    push.notify_user(db, notifier, recipient.id, push.shared_message(note, owner.name))
    db.commit()  # expired subscriptions were removed
    return s


def unshare(db: Session, note: Note, recipient_id: str) -> None:
    s = share_for(db, note.id, recipient_id)
    if s is not None:
        db.delete(s)


def shares_of(db: Session, note: Note) -> list[NoteShare]:
    return list(db.scalars(select(NoteShare).where(NoteShare.note_id == note.id).order_by(NoteShare.created_at)))


def shared_with(db: Session, user: User, limit: int = 100) -> list[tuple[Note, NoteShare]]:
    """Notes other users shared with this user, the newest share first."""
    q = (select(Note, NoteShare).join(NoteShare, NoteShare.note_id == Note.id)
         .where(NoteShare.recipient_id == user.id)
         .order_by(NoteShare.created_at.desc(), NoteShare.id.desc()).limit(limit))
    return [(n, s) for n, s in db.execute(q).all()]


def add_comment(db: Session, notifier: Notifier, note: Note, author: User, text: str) -> NoteComment:
    text = text.strip()
    if not text:
        raise ValueError("The comment is empty")
    comment = NoteComment(note=note, author=author, text=text[:MAX_COMMENT])
    db.add(comment)
    db.commit()
    people = {note.user_id} | {s.recipient_id for s in shares_of(db, note)}
    message = push.comment_message(note, author.name, comment.text)
    for user_id in people - {author.id}:
        push.notify_user(db, notifier, user_id, message)
    db.commit()
    return comment


def delete_comment(db: Session, note: Note, user: User, comment_id: int) -> None:
    """The author can delete a comment. The owner of the note can delete any comment on it."""
    comment = db.get(NoteComment, comment_id)
    if comment is None or comment.note_id != note.id:
        raise NotFound
    if user.id not in (comment.author_id, note.user_id):
        raise Forbidden("You can delete only your own comments")
    db.delete(comment)
