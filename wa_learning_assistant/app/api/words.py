"""/api/words: highlight a word in a note to get its details from the AI, open it again (each opening counts
a visit), list the words of a topic, and remove a word."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import ContainerDep, UowDep, UserDep
from app.api.schemas import WordIn, WordOut
from app.interfaces import WordLookupError, WordLookupUnavailable
from app.models import User, Word
from app.services import sharing, topics
from app.services import words as svc

router = APIRouter(tags=["words"])


def _owned(uow, user: User, word_id: int) -> Word:
    word = svc.get(uow, user.id, word_id)
    if word is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Word not found")
    return word


@router.post("/words", response_model=WordOut, status_code=status.HTTP_201_CREATED)
def look_up_word(body: WordIn, uow: UowDep, c: ContainerDep, user: UserDep, response: Response):
    """Highlight a word in your note. A new word gets its details from the AI (201). A word that the topic already
    has gets a visit and no new AI call (200). Owner only: words are kept under your topic of the note."""
    try:
        note = sharing.owned_note(uow, user, body.note_id)
    except sharing.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found") from None
    except sharing.Forbidden as e:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(e)) from None
    try:
        word, created = svc.look_up(uow, c.word_explainer, note, body.term)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    except WordLookupUnavailable as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None
    except WordLookupError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from None
    if not created:
        response.status_code = status.HTTP_200_OK
    return WordOut.of(word)


@router.get("/words/{word_id}", response_model=WordOut)
def get_word(word_id: int, uow: UowDep, user: UserDep):
    """Read a word. This does not count a visit."""
    return WordOut.of(_owned(uow, user, word_id))


@router.post("/words/{word_id}/visits", response_model=WordOut)
def visit_word(word_id: int, uow: UowDep, user: UserDep):
    """You opened the word (a click on it in a note or in a word list). Adds one to its visit count."""
    word = svc.visit(uow, _owned(uow, user, word_id))
    return WordOut.of(word)


@router.delete("/words/{word_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_word(word_id: int, uow: UowDep, user: UserDep):
    svc.delete(uow, _owned(uow, user, word_id))


@router.get("/topics/{topic_id}/words", response_model=list[WordOut])
def topic_words(topic_id: int, uow: UowDep, user: UserDep, subtopics: bool = True):
    """The words of your topic, alphabetical, with their visit counts. subtopics=false: this topic only."""
    topic = topics.get(uow, user.id, topic_id)
    if topic is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Topic not found")
    return [WordOut.of(w) for w in svc.for_topic(uow, topic, subtopics=subtopics)]
