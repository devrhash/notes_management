"""/api/topics: the topic tree, the recent topics, and new topics."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app import topics
from app.api.deps import ContainerDep, DbDep
from app.api.schemas import TopicCreate, TopicOut

router = APIRouter(prefix="/topics", tags=["topics"])


@router.get("", response_model=list[TopicOut])
def list_topics(db: DbDep):
    return [TopicOut.of(db, t) for t in sorted(topics.all_topics(db), key=lambda t: t.path)]


@router.get("/recent", response_model=list[TopicOut])
def recent_topics(db: DbDep, c: ContainerDep):
    return [TopicOut.of(db, t) for t in topics.recent(db, c.cfg.recent_topics)]


@router.post("", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(body: TopicCreate, db: DbDep):
    try:
        topic = topics.get_or_create(db, body.path)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    db.commit()
    return TopicOut.of(db, topic)
