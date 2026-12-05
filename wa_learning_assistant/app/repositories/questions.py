from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select

from app.models import Question, ReviewLog
from app.repositories.base import SqlRepository


class QuestionRepository(SqlRepository[Question]):
    model = Question

    def owned(self, user_id: str, question_id: int) -> Question | None:
        q = self.get(question_id)
        return q if q is not None and q.user_id == user_id else None

    def active_for_chunk(self, note_id: int, chunk_hash: str) -> list[Question]:
        return list(self.session.scalars(select(Question).where(
            Question.note_id == note_id, Question.chunk_hash == chunk_hash, Question.active.is_(True))))

    def _due(self, user_id: str, before: datetime):
        return select(Question).where(Question.user_id == user_id, Question.active.is_(True),
                                      Question.due < before)

    def due(self, user_id: str, before: datetime, limit: int = 50) -> list[Question]:
        return list(self.session.scalars(self._due(user_id, before).order_by(Question.due, Question.id).limit(limit)))

    def due_count(self, user_id: str, before: datetime) -> int:
        return self.session.scalar(select(func.count()).select_from(self._due(user_id, before).subquery())) or 0

    def active_count(self, user_id: str) -> int:
        return self.session.scalar(select(func.count()).where(Question.user_id == user_id,
                                                              Question.active.is_(True))) or 0


class ReviewLogRepository(SqlRepository[ReviewLog]):
    model = ReviewLog
