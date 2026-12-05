"""The users table: the row made at first sign-in, and the settings of one user."""
from __future__ import annotations

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.exc import IntegrityError

from app.interfaces import Identity
from app.models import User
from app.repositories import UnitOfWork


def sign_in(uow: UnitOfWork, who: Identity) -> User:
    """Make the users row at first sign-in; keep the email and name in step with Supabase after that."""
    user = uow.users.get(who.user_id)
    if user is None:
        # An old row can hold this email if the person deleted and remade the Supabase account.
        old = uow.users.by_email(who.email)
        if old is not None:
            old.email = f"replaced+{old.id}@invalid"
            uow.flush()
        user = uow.users.add(User(id=who.user_id, email=who.email, display_name=who.display_name))
        try:
            uow.flush()
        except IntegrityError:  # two first requests at the same time: the other one made the row
            uow.rollback()  # nothing before this in the request, so nothing else is lost
            user = uow.users.get(who.user_id)
            if user is None:
                raise
    elif user.email != who.email or (who.display_name and user.display_name != who.display_name):
        user.email = who.email
        user.display_name = who.display_name or user.display_name
    return user


def update_settings(user: User, timezone: str | None = None, review_hour: int | None = None) -> User:
    """Raise ValueError for an unknown time zone."""
    if timezone is not None:
        try:
            ZoneInfo(timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Unknown time zone") from None
        user.timezone = timezone
    if review_hour is not None:
        user.review_hour = review_hour
    return user
