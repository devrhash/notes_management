"""Study questions: make them from notes (the nightly job and the "Make questions now" button), ask them
with spaced repetition (FSRS), and send the daily review reminder."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fsrs import Card, Rating, Scheduler

from app import questions as rules
from app.interfaces import Notifier, PushMessage, QuestionError, QuestionMaker, QuestionsUnavailable
from app.models import Note, NoteChunk, Question, ReviewLog, User, utcnow
from app.repositories import UnitOfWork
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


def sync_note(uow: UnitOfWork, maker: QuestionMaker | None, note: Note, now: datetime | None = None) -> SyncResult:
    """Bring the note's questions in step with its text. Parts already read keep their questions and reviews;
    only new parts go to the AI; questions of removed parts are retired. Raise QuestionError on failure
    (parts finished before the failure are kept; the rest is tried again next time)."""
    if maker is None:
        raise QuestionsUnavailable("No question provider is set in config.yaml")
    now = now or utcnow()
    result = SyncResult()
    parts = {rules.chunk_hash(text): text for text in rules.split_note(note.text)}
    done = {c.hash: c for c in uow.chunks.for_note(note.id)}

    for h, chunk in done.items():
        if h not in parts:
            uow.chunks.delete(chunk)
            for q in uow.questions.active_for_chunk(note.id, h):
                q.active = False
                result.retired += 1
    note_id, user_id = note.id, note.user_id

    for h, text in parts.items():
        if h in done:
            continue
        # Save the work so far (each finished part stays saved if a later part fails), and hold no connection
        # during the AI call.
        uow.end_transaction()
        generated = maker.generate(text)
        for g in rules.valid_questions(generated, text):
            card = Card(due=now)
            uow.questions.add(Question(note_id=note_id, user_id=user_id, chunk_hash=h, kind=g.kind,
                                       prompt=g.prompt, answer=g.answer, evidence=g.evidence, due=card.due,
                                       fsrs_card=card.to_json()))
            result.added += 1
        uow.chunks.add(NoteChunk(note_id=note_id, hash=h))  # read, even when it gave no questions

    note.questions_hash = note.content_hash
    uow.flush()
    return result


def notes_to_process(uow: UnitOfWork, limit: int = 500) -> list[Note]:
    """Notes whose text changed since their questions were made. Notes still in the Inbox (no topic) wait,
    because you often correct a transcript there first."""
    return uow.notes.needing_questions(limit)


def run_nightly(uow: UnitOfWork, maker: QuestionMaker | None) -> SyncResult:
    total = SyncResult()
    if maker is None:
        log.warning("No question provider in config.yaml: nightly questions skipped")
        return total
    for note in notes_to_process(uow):
        try:
            r = sync_note(uow, maker, note)
        except QuestionsUnavailable:
            log.warning("The LLM API key is not set: nightly questions skipped")
            uow.rollback()
            break
        except QuestionError as e:
            log.error("Questions for note %s failed, will try again next night: %s", note.id, e)
            uow.rollback()
            continue
        uow.end_transaction()  # this note is done: a failure in the next note does not undo it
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


def due_questions(uow: UnitOfWork, user: User, now: datetime, limit: int = 50) -> list[Question]:
    return uow.questions.due(user.id, end_of_local_day(user, now), limit)


def due_count(uow: UnitOfWork, user: User, now: datetime) -> int:
    return uow.questions.due_count(user.id, end_of_local_day(user, now))


def active_count(uow: UnitOfWork, user: User) -> int:
    return uow.questions.active_count(user.id)


def preview_intervals(q: Question, now: datetime) -> dict[int, int]:
    """Seconds until the question comes back, for each rating (1 Again … 4 Easy)."""
    card = Card.from_json(q.fsrs_card)
    return {r.value: max(0, int((_preview.review_card(card, r, now)[0].due - now).total_seconds())) for r in Rating}


def owned_question(uow: UnitOfWork, user: User, question_id: int) -> Question | None:
    return uow.questions.owned(user.id, question_id)


def review(uow: UnitOfWork, q: Question, rating: int, now: datetime, duration_ms: int | None = None) -> Question:
    card, _ = _scheduler.review_card(Card.from_json(q.fsrs_card), Rating(rating), now)
    q.fsrs_card, q.due = card.to_json(), card.due
    uow.review_logs.add(ReviewLog(question_id=q.id, user_id=q.user_id, rating=rating, duration_ms=duration_ms,
                                  reviewed_at=now))
    return q


def schedule(card_json: str | None, rating: int, now: datetime) -> tuple[str, datetime]:
    """The next state of a card after one answer: (the card as JSON, its next due time). None: a new card."""
    card = Card.from_json(card_json) if card_json else Card(due=now)
    card, _ = _scheduler.review_card(card, Rating(rating), now)
    return card.to_json(), card.due


def retire(q: Question) -> None:
    """The user said the question is wrong: it is not asked again. It stays for the history."""
    q.active = False


# ---- The daily reminder -----------------------------------------------------------------------------------


def send_review_reminders(uow: UnitOfWork, notifier: Notifier, now: datetime | None = None) -> int:
    """Run every hour. Each user gets one push a day, at their review hour or the first run after it, and only
    when questions are due. Returns how many users got a reminder."""
    now = now or utcnow()
    sent = 0
    for user in uow.users.all():
        local = now.astimezone(user_zone(user))
        if local.hour < user.review_hour or user.last_review_push_on == local.date():
            continue
        count = due_count(uow, user, now)
        if count == 0:
            continue
        noun = "question" if count == 1 else "questions"
        # Marked before the send, and saved by notify_user before it sends: a second run cannot send it again.
        user.last_review_push_on = local.date()
        push.notify_user(uow, notifier, user.id, PushMessage(
            title="Time to review", body=f"You have {count} {noun} to review today.", url="/review", tag="review"))
        sent += 1
    return sent
