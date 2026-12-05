from __future__ import annotations

from sqlalchemy import select

from app.models import Word
from app.repositories.base import SqlRepository


class WordRepository(SqlRepository[Word]):
    model = Word

    def owned(self, user_id: str, word_id: int) -> Word | None:
        word = self.get(word_id)
        return word if word is not None and word.user_id == user_id else None

    def find(self, user_id: str, topic_id: int, key: str) -> Word | None:
        return self.session.scalars(select(Word).where(Word.user_id == user_id, Word.topic_id == topic_id,
                                                       Word.key == key)).first()

    def for_topics(self, user_id: str, topic_ids: list[int]) -> list[Word]:
        """In alphabetical order."""
        q = select(Word).where(Word.user_id == user_id, Word.topic_id.in_(topic_ids))
        return list(self.session.scalars(q.order_by(Word.key, Word.id)))
