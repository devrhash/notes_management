"""/api/search: find your notes by the words in their text."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import UowDep, UserDep
from app.api.schemas import SearchHitOut
from app.services import search as svc

router = APIRouter(tags=["search"])


@router.get("/search", response_model=list[SearchHitOut])
def search_notes(uow: UowDep, user: UserDep, q: Annotated[str, Query(min_length=1, max_length=svc.MAX_QUERY_CHARS)],
                 topic_id: int | None = None, limit: Annotated[int, Query(ge=1, le=50)] = 20):
    """Your own notes that hold every word of `q` (case is ignored; "words in quotes" must stand together),
    the best match first. `topic_id`: only that topic and the topics below it."""
    try:
        hits = svc.search(uow, user, q, topic_id=topic_id, limit=limit)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    return [SearchHitOut.of(h) for h in hits]
