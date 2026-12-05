from __future__ import annotations

from sqlalchemy import select

from app.models import User
from app.repositories.base import SqlRepository


class UserRepository(SqlRepository[User]):
    model = User

    def by_email(self, email: str) -> User | None:
        return self.session.scalars(select(User).where(User.email == email)).first()

    def all(self) -> list[User]:
        return list(self.session.scalars(select(User)))
