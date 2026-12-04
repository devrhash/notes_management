"""Study questions: make them from notes (the nightly job and the "Make questions now" button), ask them
with spaced repetition (FSRS), and send the daily review reminder."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fsrs import Card, Rating, Scheduler
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import questions as rules
from app.interfaces import Notifier, PushMessage, QuestionError, QuestionMaker, QuestionsUnavailable
from app.models import Note, NoteChunk, NoteStatus, Question, ReviewLog, User, utcnow
from app.services import push

log = logging.getLogger(__name__)

# Fuzzing spreads reviews over nearby days, so many cards do not fall on the same day.
_scheduler = Scheduler(enable_fuzzing=True)
_preview = Scheduler(enable_fuzzing=False)  # for the "next time" labels on the rating buttons


@dataclass
class SyncResult:
    added: int = 0
    retired: int = 0


# ---- Making questions -------------------------------------------------------------------------------------


def sync_note(db: Session, maker: QuestionMaker | None, note: Note, now: datetime | None = None) -> SyncResult:
    """Bring the note's questions in step with its text. Parts already read keep their questions and reviews;
    only new parts go to the AI; questions of removed parts are retired. Raise QuestionError on failure
    (parts finished before the failure are kept; the rest is tried again next time)."""
    if maker is None:
        raise QuestionsUnavailable("No question provider is set in config.yaml")
    now = now or utcnow()
    result = SyncResult()
    parts = {rules.chunk_hash(text): text for text in rules.split_note(note.text)}
    done = {c.hash: c for c in db.scalars(select(NoteChunk).where(NoteChunk.note_id == note.id))}

    for h, chunk in done.items():
        if h not in parts:
            db.delete(chunk)
            for q in db.scalars(select(Question).where(Question.note_id == note.id, Question.chunk_hash == h,
                                                       Question.active.is_(True))):
                q.active = False
                result.retired += 1
    db.commit()

    for h, text in parts.items():
        if h in done:
            continue
        for g in rules.valid_questions(maker.generate(text), text):
            card = Card(due=now)
            db.add(Question(note_id=note.id, user_id=note.user_id, chunk_hash=h, kind=g.kind, prompt=g.prompt,
                            answer=g.answer, evidence=g.evidence, due=card.due, fsrs_card=card.to_json()))
            result.added += 1
        db.add(NoteChunk(note_id=note.id, hash=h))  # read, even when it gave no questions
        db.commit()

    note.questions_hash = note.content_hash
    db.commit()
    return result


def notes_to_process(db: Session, limit: int = 500) -> list[Note]:
    """Notes whose text changed since their questions were made. Notes still in the Inbox (no topic) wait,
    because you often correct a transcript there first."""
    q = (select(Note).where(Note.status == NoteStatus.READY, Note.topic_id.is_not(None),
                            Note.content_hash != Note.questions_hash, Note.text != "")
         .order_by(Note.created_at).limit(limit))
    return list(db.scalars(q))


def run_nightly(db: Session, maker: QuestionMaker | None) -> SyncResult:
    total = SyncResult()
    if maker is None:
        log.warning("No question provider in config.yaml: nightly questions skipped")
        return total
    for note in notes_to_process(db):
        try:
            r = sync_note(db, maker, note)
        except QuestionsUnavailable:
            log.warning("GEMINI_API_KEY is not set: nightly questions skipped")
            db.rollback()
            break
        except QuestionError as e:
            log.error("Questions for note %s failed, will try again next night: %s", note.id, e)
            db.rollback()
            continue
        total.added += r.added
        total.retired += r.retired
    log.info("Nightly questions: %s added, %s retired", total.added, total.retired)
    return total


# ---- Reviews ----------------------------------------------------------------------------------------------


def user_zone(user: User) -> ZoneInfo:
    try:
        return ZoneInfo(user.timezone or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def end_of_local_day(user: User, now: datetime) -> datetime:
    """Questions due before the user's midnight count as "today", so the morning list is the whole day."""
    zone = user_zone(user)
    local = now.astimezone(zone)
    return datetime.combine(local.date() + timedelta(days=1), time.min, tzinfo=zone).astimezone(now.tzinfo)


def _due_query(user: User, now: datetime):
    return select(Question).where(Question.user_id == user.id, Question.active.is_(True),
                                  Question.due < end_of_local_day(user, now))


def due_questions(db: Session, user: User, now: datetime, limit: int = 50) -> list[Question]:
    return list(db.scalars(_due_query(user, now).order_by(Question.due, Question.id).limit(limit)))


def due_count(db: Session, user: User, now: datetime) -> int:
    return db.scalar(select(func.count()).select_from(_due_query(user, now).subquery())) or 0


def active_count(db: Session, user: User) -> int:
    return db.scalar(select(func.count()).where(Question.user_id == user.id, Question.active.is_(True))) or 0


def preview_intervals(q: Question, now: datetime) -> dict[int, int]:
    """Seconds until the question comes back, for each rating (1 Again … 4 Easy)."""
    card = Card.from_json(q.fsrs_card)
    return {r.value: max(0, int((_preview.review_card(card, r, now)[0].due - now).total_seconds())) for r in Rating}


def owned_question(db: Session, user: User, question_id: int) -> Question | None:
    q = db.get(Question, question_id)
    return q if q is not None and q.user_id == user.id else None


def review(db: Session, q: Question, rating: int, now: datetime, duration_ms: int | None = None) -> Question:
    card, _ = _scheduler.review_card(Card.from_json(q.fsrs_card), Rating(rating), now)
    q.fsrs_card, q.due = card.to_json(), card.due
    db.add(ReviewLog(question_id=q.id, user_id=q.user_id, rating=rating, duration_ms=duration_ms, reviewed_at=now))
    return q


# ---- The daily reminder -----------------------------------------------------------------------------------


def send_review_reminders(db: Session, notifier: Notifier, now: datetime | None = None) -> int:
    """Run every hour. Each user gets one push a day, at their review hour or the first run after it, and only
    when questions are due. Returns how many users got a reminder."""
    now = now or utcnow()
    sent = 0
    for user in db.scalars(select(User)):
        local = now.astimezone(user_zone(user))
        if local.hour < user.review_hour or user.last_review_push_on == local.date():
            continue
        count = due_count(db, user, now)
        if count == 0:
            continue
        noun = "question" if count == 1 else "questions"
        push.notify_user(db, notifier, user.id, PushMessage(
            title="Time to review", body=f"You have {count} {noun} to review today.", url="/review", tag="review"))
        user.last_review_push_on = local.date()
        db.commit()
        sent += 1
    return sent
