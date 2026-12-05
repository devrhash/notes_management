from __future__ import annotations

from sqlalchemy import func, select

from app.models import Note, Topic
from app.repositories.base import SqlRepository


class TopicRepository(SqlRepository[Topic]):
    model = Topic

    def owned(self, user_id: str, topic_id: int) -> Topic | None:
        topic = self.get(topic_id)
        return topic if topic is not None and topic.user_id == user_id else None

    def child(self, user_id: str, parent: Topic | None, title: str) -> Topic | None:
        parent_filter = Topic.parent_id.is_(None) if parent is None else Topic.parent_id == parent.id
        return self.session.scalars(select(Topic).where(Topic.user_id == user_id, Topic.title == title,
                                                        parent_filter)).first()

    def for_user(self, user_id: str) -> list[Topic]:
        return list(self.session.scalars(select(Topic).where(Topic.user_id == user_id)))

    def recent(self, user_id: str, limit: int) -> list[Topic]:
        q = select(Topic).where(Topic.user_id == user_id, Topic.last_used_at.is_not(None))
        return list(self.session.scalars(q.order_by(Topic.last_used_at.desc(), Topic.id.desc()).limit(limit)))

    def note_count(self, topic_ids: list[int]) -> int:
        return self.session.scalar(select(func.count()).where(Note.topic_id.in_(topic_ids))) or 0
