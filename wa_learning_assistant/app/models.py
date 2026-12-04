"""Database tables: topics, notes, and the devices that get push notifications."""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("parent_id", "title"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"))
    title: Mapped[str] = mapped_column(String(80))  # stored lower-case
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    # Set when you file a note here; None for parents created only as part of a path.
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    parent: Mapped[Topic | None] = relationship(remote_side=[id], back_populates="children")
    children: Mapped[list[Topic]] = relationship(back_populates="parent")

    @property
    def path(self) -> str:
        parts, node = [], self
        while node is not None:
            parts.append(node.title)
            node = node.parent
        return "/".join(reversed(parts))


class NoteStatus:
    PROCESSING = "processing"  # voice note saved, transcription not finished
    READY = "ready"
    FAILED = "failed"  # transcription failed; the audio is saved


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"))  # None while waiting for a topic
    text: Mapped[str] = mapped_column(Text, default="")
    audio_key: Mapped[str | None] = mapped_column(String(255))
    audio_mime: Mapped[str | None] = mapped_column(String(64))
    source: Mapped[str] = mapped_column(String(16))  # typed | voice
    status: Mapped[str] = mapped_column(String(16), default=NoteStatus.READY)
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    topic: Mapped[Topic | None] = relationship()


class PushSubscription(Base):
    """A browser or installed web app that agreed to get notifications."""

    __tablename__ = "push_subscriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    endpoint: Mapped[str] = mapped_column(String(1024), unique=True)
    p256dh: Mapped[str] = mapped_column(String(255))
    auth: Mapped[str] = mapped_column(String(255))
    user_agent: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


def make_session_factory(database_url: str):
    if database_url.startswith("sqlite:///"):
        from pathlib import Path

        db_file = database_url.removeprefix("sqlite:///")
        if db_file and db_file != ":memory:":
            Path(db_file).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(database_url, future=True)
    Base.metadata.create_all(engine)  # phase 1; switch to Alembic migrations in phase 2
    return sessionmaker(engine, expire_on_commit=False)
