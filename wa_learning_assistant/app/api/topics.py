"""/api/topics: your topic tree, your recent topics, and new topics."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app import topics
from app.api.deps import ContainerDep, DbDep, UserDep
from app.api.schemas import TopicCreate, TopicOut

router = APIRouter(prefix="/topics", tags=["topics"])


@router.get("", response_model=list[TopicOut])
def list_topics(db: DbDep, user: UserDep):
    return [TopicOut.of(db, t) for t in sorted(topics.all_topics(db, user.id), key=lambda t: t.path)]


@router.get("/recent", response_model=list[TopicOut])
def recent_topics(db: DbDep, c: ContainerDep, user: UserDep):
    return [TopicOut.of(db, t) for t in topics.recent(db, user.id, c.cfg.recent_topics)]


@router.post("", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(body: TopicCreate, db: DbDep, user: UserDep):
    try:
        topic = topics.get_or_create(db, user.id, body.path)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    db.commit()
    return TopicOut.of(db, topic)
