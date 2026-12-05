"""Shared FastAPI dependencies: the container, a unit of work (session + repositories) per request,
and the signed-in user."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from app.container import Container
from app.interfaces import InvalidToken
from app.models import User
from app.repositories import UnitOfWork
from app.services import users


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_uow(c: Annotated[Container, Depends(get_container)]) -> Iterator[UnitOfWork]:
    """One transaction for each request. It commits when the route returns, and rolls back when the route raises
    (an HTTPException too). Routes and services do not commit. See app/repositories/unit_of_work.py."""
    with c.unit_of_work() as uow:
        yield uow


# scope="function": the commit runs when the route function ends, BEFORE the reply is sent. With the default
# scope it runs after the reply, so the browser could get "success" for a change that then fails to save.
UowDep = Annotated[UnitOfWork, Depends(get_uow, scope="function")]


def current_user(c: Annotated[Container, Depends(get_container)], uow: UowDep,
                 authorization: Annotated[str, Header()] = "") -> User:
    """Every private request must carry 'Authorization: Bearer <Supabase access token>'."""
    try:
        who = c.token_verifier.verify(authorization.removeprefix("Bearer ").strip())
    except InvalidToken:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or expired sign-in",
                            headers={"WWW-Authenticate": "Bearer"}) from None
    return users.sign_in(uow, who)


ContainerDep = Annotated[Container, Depends(get_container)]
UserDep = Annotated[User, Depends(current_user)]
