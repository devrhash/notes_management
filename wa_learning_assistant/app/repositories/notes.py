from __future__ import annotations

from sqlalchemy import select

from app.models import Note, NoteChunk, NoteComment, NoteShare, NoteStatus
from app.repositories.base import SqlRepository


def escape_like(term: str) -> str:
    """% and _ are wildcards in LIKE. Escape them, so a search for "50%" finds only "50%"."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class NoteRepository(SqlRepository[Note]):
    model = Note

    def for_user(self, user_id: str, topic_ids: list[int] | None = None, pending: bool = False,
                 limit: int = 50) -> list[Note]:
        """Newest first. pending=True: only notes with no topic. topic_ids: only notes in these topics."""
        q = select(Note).where(Note.user_id == user_id)
        if pending:
            q = q.where(Note.topic_id.is_(None))
        elif topic_ids is not None:
            q = q.where(Note.topic_id.in_(topic_ids))
        return list(self.session.scalars(q.order_by(Note.created_at.desc(), Note.id.desc()).limit(limit)))

    def containing_all(self, user_id: str, terms: list[str], topic_ids: list[int] | None = None,
                       limit: int = 200) -> list[Note]:
        """The user's notes whose text holds every term (case is ignored, part of a word matches), newest first."""
        q = select(Note).where(Note.user_id == user_id)
        for term in terms:
            q = q.where(Note.text.ilike(f"%{escape_like(term)}%", escape="\\"))
        if topic_ids is not None:
            q = q.where(Note.topic_id.in_(topic_ids))
        return list(self.session.scalars(q.order_by(Note.created_at.desc(), Note.id.desc()).limit(limit)))

    def needing_questions(self, limit: int = 500) -> list[Note]:
        """Filed, ready notes whose text changed since their questions were made."""
        q = (select(Note).where(Note.status == NoteStatus.READY, Note.topic_id.is_not(None),
                                Note.content_hash != Note.questions_hash, Note.text != "")
             .order_by(Note.created_at).limit(limit))
        return list(self.session.scalars(q))


class NoteShareRepository(SqlRepository[NoteShare]):
    model = NoteShare

    def find(self, note_id: int, recipient_id: str) -> NoteShare | None:
        return self.session.scalars(select(NoteShare).where(NoteShare.note_id == note_id,
                                                            NoteShare.recipient_id == recipient_id)).first()

    def for_note(self, note_id: int) -> list[NoteShare]:
        q = select(NoteShare).where(NoteShare.note_id == note_id).order_by(NoteShare.created_at)
        return list(self.session.scalars(q))

    def shared_with(self, user_id: str, limit: int = 100) -> list[tuple[Note, NoteShare]]:
        """Notes other users shared with this user, the newest share first."""
        q = (select(Note, NoteShare).join(NoteShare, NoteShare.note_id == Note.id)
             .where(NoteShare.recipient_id == user_id)
             .order_by(NoteShare.created_at.desc(), NoteShare.id.desc()).limit(limit))
        return [(n, s) for n, s in self.session.execute(q).all()]


class NoteCommentRepository(SqlRepository[NoteComment]):
    model = NoteComment


class NoteChunkRepository(SqlRepository[NoteChunk]):
    model = NoteChunk

    def for_note(self, note_id: int) -> list[NoteChunk]:
        return list(self.session.scalars(select(NoteChunk).where(NoteChunk.note_id == note_id)))
