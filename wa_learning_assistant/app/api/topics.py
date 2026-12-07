"""/api/topics: your topic tree, your recent topics, and new topics."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.api.deps import ContainerDep, UowDep, UserDep
from app.api.schemas import TopicCreate, TopicOut
from app.services import topics

router = APIRouter(prefix="/topics", tags=["topics"])


@router.get("", response_model=list[TopicOut])
def list_topics(uow: UowDep, user: UserDep):
    counts = topics.note_counts(uow, user.id)
    return [TopicOut.of(t, counts.get(t.id, 0))
            for t in sorted(topics.all_topics(uow, user.id), key=lambda t: t.path)]


@router.get("/recent", response_model=list[TopicOut])
def recent_topics(uow: UowDep, c: ContainerDep, user: UserDep):
    counts = topics.note_counts(uow, user.id)
    return [TopicOut.of(t, counts.get(t.id, 0)) for t in topics.recent(uow, user.id, c.cfg.recent_topics)]


@router.post("", response_model=TopicOut, status_code=status.HTTP_201_CREATED)
def create_topic(body: TopicCreate, uow: UowDep, user: UserDep):
    try:
        topic = topics.get_or_create(uow, user.id, body.path)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    return TopicOut.of(topic, topics.note_count(uow, topic))
