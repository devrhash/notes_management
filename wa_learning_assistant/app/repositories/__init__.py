"""Repositories: the only layer that talks to the database. One repository for each table."""
from app.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory

__all__ = ["UnitOfWork", "UnitOfWorkFactory"]
