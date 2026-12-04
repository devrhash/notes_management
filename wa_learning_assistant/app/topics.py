"""Topic tree of one user: create by path ("physics/optics"), find by name, list recent."""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Note, Topic, utcnow


def normalise_path(raw: str) -> list[str]:
    parts = [re.sub(r"\s+", " ", p).strip().lower() for p in re.split(r"[/>›]", raw)]
    parts = [p[:80] for p in parts if p]
    if not parts:
        raise ValueError("Topic name is empty")
    return parts


def get_or_create(db: Session, user_id: str, raw_path: str) -> Topic:
    parent: Topic | None = None
    for title in normalise_path(raw_path):
        q = select(Topic).where(Topic.user_id == user_id, Topic.title == title,
                                Topic.parent_id.is_(None) if parent is None else Topic.parent_id == parent.id)
        topic = db.scalars(q).first()
        if topic is None:
            topic = Topic(user_id=user_id, title=title, parent=parent)
            db.add(topic)
            db.flush()
        parent = topic
    assert parent is not None
    return parent


def get(db: Session, user_id: str, topic_id: int) -> Topic | None:
    topic = db.get(Topic, topic_id)
    return topic if topic is not None and topic.user_id == user_id else None


def touch(topic: Topic) -> None:
    topic.last_used_at = utcnow()


def recent(db: Session, user_id: str, limit: int) -> list[Topic]:
    q = select(Topic).where(Topic.user_id == user_id, Topic.last_used_at.is_not(None))
    return list(db.scalars(q.order_by(Topic.last_used_at.desc(), Topic.id.desc()).limit(limit)))


def all_topics(db: Session, user_id: str) -> list[Topic]:
    return list(db.scalars(select(Topic).where(Topic.user_id == user_id)))


def find(db: Session, user_id: str, query: str) -> list[Topic]:
    """Exact path first, then exact title, then titles containing the words."""
    q = "/".join(normalise_path(query))
    topics = all_topics(db, user_id)
    for match in (lambda t: t.path == q, lambda t: t.title == q.split("/")[-1], lambda t: q in t.path):
        hits = [t for t in topics if match(t)]
        if hits:
            return hits
    return []


def subtree_ids(topic: Topic) -> list[int]:
    ids, stack = [], [topic]
    while stack:
        node = stack.pop()
        ids.append(node.id)
        stack.extend(node.children)
    return ids


def note_count(db: Session, topic: Topic) -> int:
    return len(db.scalars(select(Note.id).where(Note.topic_id.in_(subtree_ids(topic)))).all())


def tree_text(db: Session, user_id: str) -> str:
    """The topic tree as indented text, with note counts."""
    roots = sorted((t for t in all_topics(db, user_id) if t.parent_id is None), key=lambda t: t.title)
    lines: list[str] = []

    def walk(t: Topic, depth: int) -> None:
        own = len(db.scalars(select(Note.id).where(Note.topic_id == t.id)).all())
        lines.append(f"{'   ' * depth}• {t.title} ({own})")
        for c in sorted(t.children, key=lambda c: c.title):
            walk(c, depth + 1)

    for r in roots:
        walk(r, 0)
    return "\n".join(lines)
