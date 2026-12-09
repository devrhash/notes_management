"""Database tables: users, their topics and notes, shares and comments, study questions and reviews,
highlighted words, and the devices that get push notifications."""
from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class User(Base):
    """One person. The id is the Supabase Auth user id (the token's "sub"); the row is made at first sign-in."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)  # stored lower-case
    display_name: Mapped[str] = mapped_column(String(120), default="")
    # For the daily review notification: the web app sends the browser's time zone (e.g. "Asia/Kolkata").
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", server_default="UTC")
    review_hour: Mapped[int] = mapped_column(Integer, default=8, server_default="8")  # local hour, 0-23
    last_review_push_on: Mapped[date | None] = mapped_column(Date)  # local date; one reminder a day
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    @property
    def name(self) -> str:
        return self.display_name or self.email


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (UniqueConstraint("user_id", "parent_id", "title"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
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
    # Every note list of a user sorts by created_at (newest first).
    __table_args__ = (Index("ix_notes_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # None while waiting for a topic
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"), index=True)
    text: Mapped[str] = mapped_column(Text, default="")
    audio_key: Mapped[str | None] = mapped_column(String(255))
    audio_mime: Mapped[str | None] = mapped_column(String(64))
    source: Mapped[str] = mapped_column(String(16))  # typed | voice
    status: Mapped[str] = mapped_column(String(16), default=NoteStatus.READY)
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    # The mind map as arrow lines ("A -> B", "C -> A, D"). See app/mindmap.py.
    mind_map: Mapped[str] = mapped_column(Text, default="")
    # content_hash when questions were last made. Different from content_hash: the nightly job makes new ones.
    questions_hash: Mapped[str] = mapped_column(String(64), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User] = relationship()
    topic: Mapped[Topic | None] = relationship()
    shares: Mapped[list[NoteShare]] = relationship(back_populates="note", cascade="all, delete-orphan")
    comments: Mapped[list[NoteComment]] = relationship(back_populates="note", cascade="all, delete-orphan",
                                                       order_by="NoteComment.created_at")
    # SQLite does not enforce ON DELETE CASCADE, so the ORM deletes these with the note.
    chunks: Mapped[list[NoteChunk]] = relationship(cascade="all, delete-orphan")
    questions: Mapped[list[Question]] = relationship(back_populates="note", cascade="all, delete-orphan")
    whatsapp_subscriptions: Mapped[list[WhatsAppSubscription]] = relationship(back_populates="note",
                                                                              cascade="all, delete-orphan")


class NoteShare(Base):
    """The owner of a note let another user read it and comment on it. It shows in that user's Shared folder."""

    __tablename__ = "note_shares"
    __table_args__ = (UniqueConstraint("note_id", "recipient_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    note_id: Mapped[int] = mapped_column(ForeignKey("notes.id", ondelete="CASCADE"), index=True)
    recipient_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    note: Mapped[Note] = relationship(back_populates="shares")
    recipient: Mapped[User] = relationship()


class NoteComment(Base):
    """A comment by the owner or by a user the note is shared with."""

    __tablename__ = "note_comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    note_id: Mapped[int] = mapped_column(ForeignKey("notes.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    note: Mapped[Note] = relationship(back_populates="comments")
    author: Mapped[User] = relationship()


class NoteChunk(Base):
    """A part of a note that the question job already read (even if it gave no questions). Only parts with a new
    hash go to the AI again, so a small edit does not throw away the questions and reviews of the other parts."""

    __tablename__ = "note_chunks"
    __table_args__ = (UniqueConstraint("note_id", "hash"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    note_id: Mapped[int] = mapped_column(ForeignKey("notes.id", ondelete="CASCADE"), index=True)
    hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class QuestionKind:
    QA = "qa"  # a question and its answer
    CLOZE = "cloze"  # a sentence with ___ for the missing words


class Question(Base):
    """A study question for the owner of a note, with its spaced-repetition state (FSRS)."""

    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    note_id: Mapped[int] = mapped_column(ForeignKey("notes.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    chunk_hash: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(16))
    prompt: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    evidence: Mapped[str] = mapped_column(Text)  # the sentence of the note that gives the answer
    # False when its part of the note changed or was removed, or you marked it wrong. Kept for the history.
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    due: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    fsrs_card: Mapped[str] = mapped_column(Text)  # fsrs.Card as JSON
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    note: Mapped[Note] = relationship(back_populates="questions")
    logs: Mapped[list[ReviewLog]] = relationship(cascade="all, delete-orphan")
    # The review state of each WhatsApp contact that gets this question (not the owner: see fsrs_card above).
    whatsapp_cards: Mapped[list[WhatsAppCard]] = relationship(cascade="all, delete-orphan")


class ReviewLog(Base):
    """One answer. FSRS can use this history later to fit its parameters to you."""

    __tablename__ = "review_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    rating: Mapped[int] = mapped_column(Integer)  # 1 Again, 2 Hard, 3 Good, 4 Easy
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Word(Base):
    """A word or a short phrase that the user highlighted in a note, kept under the topic of that note.
    The details come from the AI (general knowledge, not the note). visit_count: how many times the user opened it."""

    __tablename__ = "words"
    __table_args__ = (UniqueConstraint("user_id", "topic_id", "key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"), index=True)
    term: Mapped[str] = mapped_column(String(80))  # as the user highlighted it
    key: Mapped[str] = mapped_column(String(80))  # the term in lower case: one word for each topic
    details: Mapped[str] = mapped_column(Text, default="{}")  # WordDetails as JSON
    visit_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_visited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    topic: Mapped[Topic] = relationship()


class PushSubscription(Base):
    """A browser or installed web app that agreed to get notifications for one user."""

    __tablename__ = "push_subscriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    endpoint: Mapped[str] = mapped_column(String(1024), unique=True)
    p256dh: Mapped[str] = mapped_column(String(255))
    auth: Mapped[str] = mapped_column(String(255))
    user_agent: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ---- WhatsApp (Twilio) -------------------------------------------------------------------------------------


class WhatsAppContact(Base):
    """One WhatsApp number that gets study questions. Two kinds:
    - linked to a user (user_id set): the user's own number. It gets the user's own due questions, and the
      questions of shared notes that the user subscribed to.
    - a number that an owner added (user_id empty): a person without an account. It gets only the questions of
      the notes that the owner subscribed it to.
    Nothing is sent until the person proves the number: they send "LINK <code>" from it (see WhatsAppCode)."""

    __tablename__ = "whatsapp_contacts"

    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True)  # E.164, for example +919876543210
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    name: Mapped[str] = mapped_column(String(120), default="")
    added_by_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    opted_out: Mapped[bool] = mapped_column(Boolean, default=False)  # the person sent STOP
    # For a contact without an account; a linked contact uses the time zone and hour of its user.
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    review_hour: Mapped[int] = mapped_column(Integer, default=8)
    last_reminder_on: Mapped[date | None] = mapped_column(Date)  # local date: one reminder a day
    # The question on the screen now: "Show answer" and the rating buttons apply to it.
    current_question_id: Mapped[int | None] = mapped_column(Integer)
    answer_shown: Mapped[bool] = mapped_column(Boolean, default=False)
    # WhatsApp allows free-form messages and buttons only for 24 hours after the person's last message.
    last_inbound_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User | None] = relationship(foreign_keys=[user_id])
    subscriptions: Mapped[list[WhatsAppSubscription]] = relationship(back_populates="contact",
                                                                     cascade="all, delete-orphan")
    cards: Mapped[list[WhatsAppCard]] = relationship(back_populates="contact", cascade="all, delete-orphan")


class WhatsAppCode(Base):
    """A one-time code. The person sends "LINK <code>" to the app's WhatsApp number from their phone.
    user_id set: link the sending number to this user. contact_id set: confirm the number the owner added
    (it must come from that number)."""

    __tablename__ = "whatsapp_codes"

    code: Mapped[str] = mapped_column(String(12), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    contact_id: Mapped[int | None] = mapped_column(ForeignKey("whatsapp_contacts.id", ondelete="CASCADE"),
                                                   index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WhatsAppSubscription(Base):
    """A contact gets the questions of this note: the existing ones and the ones made later."""

    __tablename__ = "whatsapp_subscriptions"
    __table_args__ = (UniqueConstraint("note_id", "contact_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    note_id: Mapped[int] = mapped_column(ForeignKey("notes.id", ondelete="CASCADE"), index=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey("whatsapp_contacts.id", ondelete="CASCADE"), index=True)
    added_by_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    note: Mapped[Note] = relationship(back_populates="whatsapp_subscriptions")
    contact: Mapped[WhatsAppContact] = relationship(back_populates="subscriptions")


class WhatsAppCard(Base):
    """The spaced-repetition state of one question for one contact. A question without a card is new: it is due
    at once. Each person has their own schedule, so the owner's reviews do not change it."""

    __tablename__ = "whatsapp_cards"
    __table_args__ = (UniqueConstraint("contact_id", "question_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey("whatsapp_contacts.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    fsrs_card: Mapped[str] = mapped_column(Text)  # fsrs.Card as JSON
    due: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    reviews: Mapped[int] = mapped_column(Integer, default=0)
    last_rating: Mapped[int | None] = mapped_column(Integer)  # 1 Again, 2 Hard, 3 Good, 4 Easy
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    contact: Mapped[WhatsAppContact] = relationship(back_populates="cards")


def _check_schema(engine) -> None:
    """create_all makes missing tables but does not add columns. Stop with a clear message on an old schema."""
    insp = inspect(engine)
    for table in ("notes", "topics", "push_subscriptions"):
        if insp.has_table(table) and "user_id" not in {c["name"] for c in insp.get_columns(table)}:
            raise RuntimeError(
                f"The table '{table}' is from the single-user version (no user_id column). "
                "Drop the old tables (notes, topics, push_subscriptions) or delete data/app.db, then start again.")


# Columns added after the first release. create_all does not change existing tables, so they are added here.
# Only add columns that have a default, so old rows stay correct.
_ADDED_COLUMNS = [
    ("users", "timezone", "VARCHAR(64) NOT NULL DEFAULT 'UTC'"),
    ("users", "review_hour", "INTEGER NOT NULL DEFAULT 8"),
    ("users", "last_review_push_on", "DATE"),
    ("notes", "questions_hash", "VARCHAR(64) NOT NULL DEFAULT ''"),
]


def _add_missing_columns(engine) -> None:
    insp = inspect(engine)
    with engine.begin() as conn:
        for table, column, ddl in _ADDED_COLUMNS:
            if insp.has_table(table) and column not in {c["name"] for c in insp.get_columns(table)}:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))


# Indexes added after the first release. create_all makes indexes only with a new table, so they are added here.
# "IF NOT EXISTS" works on SQLite and Postgres, so a new database (where create_all made them) is not changed.
_ADDED_INDEXES = [
    ("ix_notes_topic_id", "notes", "topic_id"),
    ("ix_notes_user_id_created_at", "notes", "user_id, created_at"),
]


def _add_missing_indexes(engine) -> None:
    with engine.begin() as conn:
        for name, table, columns in _ADDED_INDEXES:
            conn.execute(text(f"CREATE INDEX IF NOT EXISTS {name} ON {table} ({columns})"))


def make_session_factory(database_url: str):
    if database_url.startswith("sqlite:///"):
        from pathlib import Path

        db_file = database_url.removeprefix("sqlite:///")
        if db_file and db_file != ":memory:":
            Path(db_file).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(database_url, future=True, pool_pre_ping=True)
    _check_schema(engine)
    _add_missing_columns(engine)
    Base.metadata.create_all(engine)  # phase 1; switch to Alembic migrations in phase 2
    _add_missing_indexes(engine)
    return sessionmaker(engine, expire_on_commit=False)
