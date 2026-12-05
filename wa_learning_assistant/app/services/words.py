"""Words that a user highlights in a note. The first highlight asks the AI for details; later highlights and clicks
only count a visit. Each word belongs to the topic of the note, once for each topic."""
from __future__ import annotations

import json
import re
from dataclasses import asdict

from sqlalchemy.exc import IntegrityError

from app.interfaces import WordDetails, WordExplainer, WordLookupUnavailable
from app.models import Note, Topic, Word, utcnow
from app.repositories import UnitOfWork
from app.services import topics

MAX_TERM_CHARS = 80
MAX_TERM_WORDS = 8
# Punctuation and spaces at the two ends of a selection ("lens," or "(focal length)") are not part of the word.
_EDGES = re.compile(r"^[^\w]+|[^\w]+$", re.UNICODE)


def clean_term(raw: str) -> str:
    """Raise ValueError when the selection is empty or too long to be a word or a short phrase."""
    term = _EDGES.sub("", re.sub(r"\s+", " ", raw).strip())
    if not term:
        raise ValueError("Select a word first")
    if len(term) > MAX_TERM_CHARS or len(term.split(" ")) > MAX_TERM_WORDS:
        raise ValueError(f"Select a word or a short phrase (at most {MAX_TERM_WORDS} words)")
    return term


def visit(uow: UnitOfWork, word: Word) -> Word:
    """One more visit. The database adds 1 to its own value (SET visit_count = visit_count + 1), so two visits at
    the same time both count. After the flush, word.visit_count loads the new value."""
    word.visit_count = Word.visit_count + 1
    word.last_visited_at = utcnow()
    uow.flush()
    return word


def look_up(uow: UnitOfWork, explainer: WordExplainer | None, note: Note, raw_term: str) -> tuple[Word, bool]:
    """Return the word of the note's topic and True when it is new. A word that is already there gets a visit and
    no new AI call. Raise ValueError (no topic, bad selection), WordLookupUnavailable or WordLookupError."""
    topic: Topic | None = note.topic
    if topic is None:
        raise ValueError("Choose a topic for this note first. Words are kept under the topic of the note.")
    term = clean_term(raw_term)
    key = term.lower()
    word = uow.words.find(note.user_id, topic.id, key)
    if word is not None:
        return visit(uow, word), False
    if explainer is None:
        raise WordLookupUnavailable("No word_details provider is set in config.yaml")
    user_id, topic_id, topic_path = note.user_id, topic.id, topic.path
    uow.end_transaction()  # the AI call is slow: no connection held during it
    details = explainer.explain(term, topic_path)
    word = uow.words.add(Word(user_id=user_id, topic_id=topic_id, term=term, key=key,
                              details=json.dumps(asdict(details), ensure_ascii=False), visit_count=1,
                              last_visited_at=utcnow()))
    try:
        uow.flush()
    except IntegrityError:
        # A second request for the same word finished first. Use its row. (The rollback loses nothing else:
        # the transaction began after end_transaction above.)
        uow.rollback()
        word = uow.words.find(user_id, topic_id, key)
        if word is None:
            raise
        return visit(uow, word), False
    return word, True


def details_of(word: Word) -> WordDetails:
    try:
        data = json.loads(word.details or "{}")
    except ValueError:
        data = {}
    return WordDetails(summary=str(data.get("summary", "")), explanation=str(data.get("explanation", "")),
                       examples=tuple(map(str, data.get("examples") or ())),
                       related=tuple(map(str, data.get("related") or ())))


def get(uow: UnitOfWork, user_id: str, word_id: int) -> Word | None:
    return uow.words.owned(user_id, word_id)


def for_topic(uow: UnitOfWork, topic: Topic, subtopics: bool = True) -> list[Word]:
    """The words of the topic, alphabetical. subtopics=True: also the words of all topics below it."""
    ids = topics.subtree_ids(topic) if subtopics else [topic.id]
    return uow.words.for_topics(topic.user_id, ids)


def delete(uow: UnitOfWork, word: Word) -> None:
    uow.words.delete(word)
