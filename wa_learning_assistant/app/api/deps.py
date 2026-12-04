"""Shared FastAPI dependencies: the container, a database session per request, and the token check."""
from __future__ import annotations

import hmac
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.container import Container


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_db(c: Annotated[Container, Depends(get_container)]) -> Iterator[Session]:
    """Routes that write call db.commit() before they reply, so the next request sees the change."""
    with c.session_factory() as db:
        yield db


def require_token(c: Annotated[Container, Depends(get_container)],
                  authorization: Annotated[str, Header()] = "") -> None:
    """Only the owner uses this app: every request must carry 'Authorization: Bearer <APP_TOKEN>'."""
    sent = authorization.removeprefix("Bearer ").strip()
    if not c.app_token or not sent or not hmac.compare_digest(sent.encode(), c.app_token.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or wrong token",
                            headers={"WWW-Authenticate": "Bearer"})


ContainerDep = Annotated[Container, Depends(get_container)]
DbDep = Annotated[Session, Depends(get_db)]
