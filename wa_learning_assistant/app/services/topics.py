"""Topic tree of one user: create by path ("physics/optics"), list, list recent, count notes."""
from __future__ import annotations

import re

from app.models import Topic, utcnow
from app.repositories import UnitOfWork


def normalise_path(raw: str) -> list[str]:
    parts = [re.sub(r"\s+", " ", p).strip().lower() for p in re.split(r"[/>›]", raw)]
    parts = [p[:80] for p in parts if p]
    if not parts:
        raise ValueError("Topic name is empty")
    return parts


def get_or_create(uow: UnitOfWork, user_id: str, raw_path: str) -> Topic:
    parent: Topic | None = None
    for title in normalise_path(raw_path):
        topic = uow.topics.child(user_id, parent, title)
        if topic is None:
            topic = uow.topics.add(Topic(user_id=user_id, title=title, parent=parent))
            uow.flush()
        parent = topic
    assert parent is not None
    return parent


def get(uow: UnitOfWork, user_id: str, topic_id: int) -> Topic | None:
    return uow.topics.owned(user_id, topic_id)


def touch(topic: Topic) -> None:
    topic.last_used_at = utcnow()


def recent(uow: UnitOfWork, user_id: str, limit: int) -> list[Topic]:
    return uow.topics.recent(user_id, limit)


def all_topics(uow: UnitOfWork, user_id: str) -> list[Topic]:
    return uow.topics.for_user(user_id)


def subtree_ids(topic: Topic) -> list[int]:
    ids, stack = [], [topic]
    while stack:
        node = stack.pop()
        ids.append(node.id)
        stack.extend(node.children)
    return ids


def note_count(uow: UnitOfWork, topic: Topic) -> int:
    """Notes in this topic and in all topics below it."""
    return uow.topics.note_count(subtree_ids(topic))


def note_counts(uow: UnitOfWork, user_id: str) -> dict[int, int]:
    """For each topic of the user: the notes in it and in all topics below it.

    Two queries for any number of topics: the topics, and the direct counts (GROUP BY). Each direct count is then
    added to its topic and to every topic above it. The walk uses parent_id, so no relationship is loaded lazily."""
    parent_of = {t.id: t.parent_id for t in uow.topics.for_user(user_id)}
    totals = dict.fromkeys(parent_of, 0)
    for topic_id, count in uow.topics.direct_note_counts(user_id).items():
        node: int | None = topic_id
        while node is not None and node in totals:
            totals[node] += count
            node = parent_of[node]
    return totals
