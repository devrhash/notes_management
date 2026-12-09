"""WhatsApp contacts, their one-time link codes, their note subscriptions, and their review cards."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, delete, func, or_, select

from app.models import (
    Question,
    WhatsAppCard,
    WhatsAppCode,
    WhatsAppContact,
    WhatsAppSubscription,
)
from app.repositories.base import SqlRepository


class WhatsAppContactRepository(SqlRepository[WhatsAppContact]):
    model = WhatsAppContact

    def by_phone(self, phone: str) -> WhatsAppContact | None:
        return self.session.scalars(select(WhatsAppContact).where(WhatsAppContact.phone == phone)).first()

    def by_user(self, user_id: str) -> WhatsAppContact | None:
        return self.session.scalars(select(WhatsAppContact).where(WhatsAppContact.user_id == user_id)).first()

    def reachable(self) -> list[WhatsAppContact]:
        """The contacts that proved their number and did not send STOP: the daily reminder goes to these."""
        q = select(WhatsAppContact).where(WhatsAppContact.verified.is_(True), WhatsAppContact.opted_out.is_(False))
        return list(self.session.scalars(q.order_by(WhatsAppContact.id)))


class WhatsAppCodeRepository(SqlRepository[WhatsAppCode]):
    model = WhatsAppCode

    def valid(self, code: str, now: datetime) -> WhatsAppCode | None:
        """The code, if it exists and did not expire. The time check runs in the database (SQLite keeps no zone)."""
        return self.session.scalars(select(WhatsAppCode).where(WhatsAppCode.code == code,
                                                               WhatsAppCode.expires_at > now)).first()

    def delete_for_user(self, user_id: str) -> None:
        self.session.execute(delete(WhatsAppCode).where(WhatsAppCode.user_id == user_id))

    def delete_for_contact(self, contact_id: int) -> None:
        self.session.execute(delete(WhatsAppCode).where(WhatsAppCode.contact_id == contact_id))


class WhatsAppSubscriptionRepository(SqlRepository[WhatsAppSubscription]):
    model = WhatsAppSubscription

    def find(self, note_id: int, contact_id: int) -> WhatsAppSubscription | None:
        return self.session.scalars(select(WhatsAppSubscription).where(
            WhatsAppSubscription.note_id == note_id, WhatsAppSubscription.contact_id == contact_id)).first()

    def for_note(self, note_id: int) -> list[WhatsAppSubscription]:
        q = select(WhatsAppSubscription).where(WhatsAppSubscription.note_id == note_id)
        return list(self.session.scalars(q.order_by(WhatsAppSubscription.created_at, WhatsAppSubscription.id)))

    def subscribed(self, contact_id: int, note_id: int) -> bool:
        return self.find(note_id, contact_id) is not None


class WhatsAppCardRepository(SqlRepository[WhatsAppCard]):
    model = WhatsAppCard

    def find(self, contact_id: int, question_id: int) -> WhatsAppCard | None:
        return self.session.scalars(select(WhatsAppCard).where(
            WhatsAppCard.contact_id == contact_id, WhatsAppCard.question_id == question_id)).first()

    def _subscribed_due(self, contact_id: int, before: datetime, exclude_owner: str | None):
        """Active questions of the notes this contact subscribed to, that are new (no card) or due."""
        q = (select(Question, WhatsAppCard)
             .join(WhatsAppSubscription, and_(WhatsAppSubscription.note_id == Question.note_id,
                                              WhatsAppSubscription.contact_id == contact_id))
             .outerjoin(WhatsAppCard, and_(WhatsAppCard.question_id == Question.id,
                                           WhatsAppCard.contact_id == contact_id))
             .where(Question.active.is_(True), or_(WhatsAppCard.id.is_(None), WhatsAppCard.due < before)))
        if exclude_owner is not None:
            # The user's own questions use their own schedule (questions.fsrs_card), never a card.
            q = q.where(Question.user_id != exclude_owner)
        return q

    def subscribed_due(self, contact_id: int, before: datetime, exclude_owner: str | None,
                       limit: int) -> list[tuple[Question, WhatsAppCard | None]]:
        # A new question (no card) is due "now": it comes first, in the order it was made.
        q = self._subscribed_due(contact_id, before, exclude_owner)
        q = q.order_by(func.coalesce(WhatsAppCard.due, Question.created_at), Question.id).limit(limit)
        return [(question, card) for question, card in self.session.execute(q).all()]

    def subscribed_due_count(self, contact_id: int, before: datetime, exclude_owner: str | None) -> int:
        sub = self._subscribed_due(contact_id, before, exclude_owner).with_only_columns(Question.id).subquery()
        return self.session.scalar(select(func.count()).select_from(sub)) or 0
