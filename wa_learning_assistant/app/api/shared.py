"""/api/shared: the Shared folder, the notes that other users shared with you."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import UowDep, UserDep
from app.api.schemas import NoteOut
from app.services import sharing

router = APIRouter(prefix="/shared", tags=["sharing"])


@router.get("", response_model=list[NoteOut])
def shared_with_me(uow: UowDep, user: UserDep, limit: Annotated[int, Query(ge=1, le=500)] = 100):
    return [NoteOut.of(n, user, shared_at=s.created_at) for n, s in sharing.shared_with(uow, user, limit)]
