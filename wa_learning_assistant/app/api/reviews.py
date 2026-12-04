"""/api/reviews: the questions due today, answering one (FSRS schedules the next time), and removing a bad one."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbDep, UserDep
from app.api.schemas import QuestionOut, ReviewIn, ReviewItemOut, ReviewStatsOut
from app.models import utcnow
from app.services import questions as svc

router = APIRouter(prefix="/reviews", tags=["reviews"])


def _own(db, user, question_id: int):
    q = svc.owned_question(db, user, question_id)
    if q is None or not q.active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found")
    return q


@router.get("/due", response_model=list[ReviewItemOut])
def due(db: DbDep, user: UserDep, limit: Annotated[int, Query(ge=1, le=200)] = 50):
    now = utcnow()
    return [ReviewItemOut(**QuestionOut.of(q).model_dump(), intervals=svc.preview_intervals(q, now),
                          note_topic=q.note.topic.path if q.note.topic else None)
            for q in svc.due_questions(db, user, now, limit)]


@router.get("/stats", response_model=ReviewStatsOut)
def stats(db: DbDep, user: UserDep):
    return ReviewStatsOut(due_today=svc.due_count(db, user, utcnow()), total=svc.active_count(db, user))


@router.post("/{question_id}", response_model=QuestionOut)
def answer(question_id: int, body: ReviewIn, db: DbDep, user: UserDep):
    q = svc.review(db, _own(db, user, question_id), body.rating, utcnow(), body.duration_ms)
    db.commit()
    return QuestionOut.of(q)


@router.post("/{question_id}/retire", status_code=status.HTTP_204_NO_CONTENT)
def retire(question_id: int, db: DbDep, user: UserDep):
    """"This question is wrong": it is not asked again."""
    _own(db, user, question_id).active = False
    db.commit()
