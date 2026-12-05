"""The base of every repository. A repository is the only code that builds queries for its table."""
from __future__ import annotations

from typing import Any, ClassVar, Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Base

T = TypeVar("T", bound=Base)


class SqlRepository(Generic[T]):
    model: ClassVar[type[Base]]

    def __init__(self, session: Session):
        self.session = session

    def get(self, id: Any) -> T | None:
        return self.session.get(self.model, id)

    def add(self, entity: T) -> T:
        self.session.add(entity)
        return entity

    def delete(self, entity: T) -> None:
        self.session.delete(entity)

    def count(self) -> int:
        return self.session.scalar(select(func.count()).select_from(self.model)) or 0
