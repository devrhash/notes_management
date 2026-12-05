from __future__ import annotations

from sqlalchemy import select

from app.models import PushSubscription
from app.repositories.base import SqlRepository


class PushSubscriptionRepository(SqlRepository[PushSubscription]):
    model = PushSubscription

    def by_endpoint(self, endpoint: str, user_id: str | None = None) -> PushSubscription | None:
        q = select(PushSubscription).where(PushSubscription.endpoint == endpoint)
        if user_id is not None:
            q = q.where(PushSubscription.user_id == user_id)
        return self.session.scalars(q).first()

    def for_user(self, user_id: str) -> list[PushSubscription]:
        return list(self.session.scalars(select(PushSubscription).where(PushSubscription.user_id == user_id)))
