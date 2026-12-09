"""One database session and the repositories that share it. Services get a UnitOfWork, never a Session:
the repositories call the database, the services call the repositories, the API calls the services.

Transactions (the same rules in the API and in the background jobs):
- Open a UnitOfWork in a with block. At the end of the block it commits; on an exception it rolls back.
  The API opens one for each request (app/api/deps.py), so routes and services never commit.
- Everything in one block is one transaction: writes that must succeed together are safe without more code.
- Never keep a transaction open during a slow call (an LLM, a push service, storage, transcription).
  Copy the values that the call needs, call end_transaction(), then make the call. The tests check this.
- rollback() is only for the recovery after an error, for example a unique constraint that failed."""
from __future__ import annotations

from typing import Any, Self

from sqlalchemy.orm import Session, sessionmaker

from app.repositories.notes import (
    NoteChunkRepository,
    NoteCommentRepository,
    NoteRepository,
    NoteShareRepository,
)
from app.repositories.push_subscriptions import PushSubscriptionRepository
from app.repositories.questions import QuestionRepository, ReviewLogRepository
from app.repositories.topics import TopicRepository
from app.repositories.users import UserRepository
from app.repositories.whatsapp import (
    WhatsAppCardRepository,
    WhatsAppCodeRepository,
    WhatsAppContactRepository,
    WhatsAppSubscriptionRepository,
)
from app.repositories.words import WordRepository


class UnitOfWork:
    def __init__(self, session: Session):
        self.session = session
        self.users = UserRepository(session)
        self.topics = TopicRepository(session)
        self.notes = NoteRepository(session)
        self.shares = NoteShareRepository(session)
        self.comments = NoteCommentRepository(session)
        self.chunks = NoteChunkRepository(session)
        self.questions = QuestionRepository(session)
        self.review_logs = ReviewLogRepository(session)
        self.push_subscriptions = PushSubscriptionRepository(session)
        self.words = WordRepository(session)
        self.wa_contacts = WhatsAppContactRepository(session)
        self.wa_codes = WhatsAppCodeRepository(session)
        self.wa_subscriptions = WhatsAppSubscriptionRepository(session)
        self.wa_cards = WhatsAppCardRepository(session)

    def flush(self) -> None:
        self.session.flush()

    def end_transaction(self) -> None:
        """Save the work so far and give the connection back to the pool. Call it before a slow call.
        The next query starts a new transaction (and takes a connection again) by itself."""
        self.session.commit()

    def rollback(self) -> None:
        """Throw away the changes since the last end of a transaction. Only for the recovery after an error."""
        self.session.rollback()

    def refresh(self, entity: Any) -> None:
        self.session.refresh(entity)

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: type[BaseException] | None, *exc: object) -> None:
        """Commit when the block ends normally; roll back when it ends with an exception."""
        try:
            if exc_type is None:
                self.session.commit()
            else:
                self.session.rollback()
        finally:
            self.close()


class UnitOfWorkFactory:
    """Makes a new UnitOfWork (a new session) for each request or job."""

    def __init__(self, session_factory: sessionmaker):
        self.session_factory = session_factory

    def __call__(self) -> UnitOfWork:
        return UnitOfWork(self.session_factory())
