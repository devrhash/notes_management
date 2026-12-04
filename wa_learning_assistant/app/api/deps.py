"""Shared FastAPI dependencies: the container, a database session per request, and the signed-in user."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.container import Container
from app.interfaces import Identity, InvalidToken
from app.models import User


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_db(c: Annotated[Container, Depends(get_container)]) -> Iterator[Session]:
    """Routes that write call db.commit() before they reply, so the next request sees the change."""
    with c.session_factory() as db:
        yield db


def _upsert_user(db: Session, who: Identity) -> User:
    """Make the users row at first sign-in; keep the email and name in step with Supabase after that."""
    user = db.get(User, who.user_id)
    if user is None:
        # An old row can hold this email if the person deleted and remade the Supabase account.
        old = db.scalars(select(User).where(User.email == who.email)).first()
        if old is not None:
            old.email = f"replaced+{old.id}@invalid"
            db.flush()
        user = User(id=who.user_id, email=who.email, display_name=who.display_name)
        db.add(user)
        try:
            db.commit()
        except IntegrityError:  # two first requests at the same time: the other one made the row
            db.rollback()
            user = db.get(User, who.user_id)
            if user is None:
                raise
    elif user.email != who.email or (who.display_name and user.display_name != who.display_name):
        user.email = who.email
        user.display_name = who.display_name or user.display_name
        db.commit()
    return user


def current_user(c: Annotated[Container, Depends(get_container)], db: Annotated[Session, Depends(get_db)],
                 authorization: Annotated[str, Header()] = "") -> User:
    """Every private request must carry 'Authorization: Bearer <Supabase access token>'."""
    try:
        who = c.token_verifier.verify(authorization.removeprefix("Bearer ").strip())
    except InvalidToken:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or expired sign-in",
                            headers={"WWW-Authenticate": "Bearer"}) from None
    return _upsert_user(db, who)


ContainerDep = Annotated[Container, Depends(get_container)]
DbDep = Annotated[Session, Depends(get_db)]
UserDep = Annotated[User, Depends(current_user)]
