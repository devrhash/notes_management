"""Request and response bodies of the JSON API."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field
from sqlalchemy.orm import Session

from app import topics
from app.models import Note, Topic


def _as_utc(value: datetime | None) -> datetime | None:
    """SQLite drops the time zone; every stored time is UTC, so put it back for the browser."""
    return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]


class NoteOut(BaseModel):
    id: int
    text: str
    source: str
    status: str
    topic_id: int | None
    topic_path: str | None
    has_audio: bool
    audio_mime: str | None
    created_at: UtcDatetime

    @classmethod
    def of(cls, n: Note) -> NoteOut:
        return cls(id=n.id, text=n.text, source=n.source, status=n.status, topic_id=n.topic_id,
                   topic_path=n.topic.path if n.topic else None, has_audio=n.audio_key is not None,
                   audio_mime=n.audio_mime, created_at=n.created_at)


class NoteUpdate(BaseModel):
    text: str | None = Field(None, max_length=20_000)
    topic: str | None = Field(None, min_length=1, max_length=400, description="Topic path, e.g. physics/optics")


class TopicOut(BaseModel):
    id: int
    title: str
    path: str
    parent_id: int | None
    note_count: int
    last_used_at: UtcDatetime | None

    @classmethod
    def of(cls, db: Session, t: Topic) -> TopicOut:
        return cls(id=t.id, title=t.title, path=t.path, parent_id=t.parent_id,
                   note_count=topics.note_count(db, t), last_used_at=t.last_used_at)


class TopicCreate(BaseModel):
    path: str = Field(min_length=1, max_length=400)


class PushKeys(BaseModel):
    p256dh: str = Field(max_length=255)
    auth: str = Field(max_length=255)


class PushSubscriptionIn(BaseModel):
    """The JSON that the browser's PushSubscription.toJSON() returns."""

    endpoint: str = Field(max_length=1024)
    keys: PushKeys


class PushEndpoint(BaseModel):
    endpoint: str = Field(max_length=1024)


class PublicKeyOut(BaseModel):
    public_key: str


class SentOut(BaseModel):
    sent: int
