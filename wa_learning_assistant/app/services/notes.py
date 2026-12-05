"""Save, transcribe, file, correct and remove the notes of one user. No HTTP here; the API layer calls these."""
from __future__ import annotations

import hashlib
import logging
import uuid

from app import mindmap
from app.container import Container
from app.interfaces import MindMapError, MindMapUnavailable, Storage, TranscriptionError
from app.models import Note, NoteStatus, Topic, User, utcnow
from app.repositories import UnitOfWork
from app.services import push, topics

log = logging.getLogger(__name__)

# Browsers record webm (Chrome, Firefox) or mp4 (Safari); phones upload m4a, mp3, ogg or wav.
_EXTENSIONS = {"audio/ogg": "ogg", "audio/webm": "webm", "audio/mp4": "m4a", "audio/x-m4a": "m4a",
               "audio/aac": "aac", "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav",
               "audio/flac": "flac"}


def content_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode()).hexdigest()


def base_mime(mime_type: str) -> str:
    return mime_type.split(";")[0].strip().lower()


def _topic_or_none(uow: UnitOfWork, user: User, topic_path: str | None) -> Topic | None:
    return topics.get_or_create(uow, user.id, topic_path) if topic_path and topic_path.strip() else None


def save_text_note(uow: UnitOfWork, user: User, text: str, topic_path: str | None) -> Note:
    topic = _topic_or_none(uow, user, topic_path)
    note = uow.notes.add(Note(user_id=user.id, topic=topic, text=text.strip(), source="typed", status=NoteStatus.READY,
                content_hash=content_hash(text)))
    if topic:
        topics.touch(topic)
    uow.flush()
    return note


def save_voice_note(uow: UnitOfWork, storage: Storage, user: User, audio: bytes, mime_type: str,
                    topic_path: str | None) -> Note:
    """Store the audio and a note that waits for its transcript. Call transcribe_and_notify next."""
    ext = _EXTENSIONS.get(base_mime(mime_type), "bin")
    key = f"voice/{user.id}/{utcnow():%Y/%m}/{uuid.uuid4().hex}.{ext}"
    uow.end_transaction()  # the upload is slow: no connection held during it
    storage.put(key, audio, mime_type)
    topic = _topic_or_none(uow, user, topic_path)
    note = uow.notes.add(Note(user_id=user.id, topic=topic, text="", source="voice", status=NoteStatus.PROCESSING,
                              audio_key=key, audio_mime=mime_type))
    if topic:
        topics.touch(topic)
    uow.flush()
    return note


def transcribe_and_notify(c: Container, note_id: int) -> None:
    """Background job: transcribe one voice note, then ask the owner's devices which topic it belongs to."""
    with c.unit_of_work() as uow:
        note = uow.notes.get(note_id)
        if note is None or note.audio_key is None:
            return
        key, mime = note.audio_key, note.audio_mime or "audio/ogg"
        uow.end_transaction()  # download and transcription take seconds: no connection held during them
        text, status = "", NoteStatus.FAILED
        try:
            text, status = c.transcriber.transcribe(c.storage.get(key), mime), NoteStatus.READY
        except TranscriptionError as e:
            log.error("Transcription of note %s failed: %s", note_id, e)
        except Exception:
            log.exception("Transcription of note %s failed", note_id)
        if status == NoteStatus.READY:
            note.text = text
        note.status, note.content_hash = status, content_hash(note.text)
        if note.topic_id is None:
            # notify_user saves the transcript first (it ends the transaction before it sends).
            push.notify_user(uow, c.notifier, note.user_id, push.ask_topic_message(note))


def update_note(uow: UnitOfWork, note: Note, text: str | None = None, topic_path: str | None = None,
                mind_map: str | None = None) -> Note:
    """Raise ValueError for an empty topic or a mind map that is not correct."""
    if text is not None:
        note.text, note.content_hash = text.strip(), content_hash(text)
        if note.status == NoteStatus.FAILED:
            note.status = NoteStatus.READY  # you typed the transcript yourself
    if topic_path is not None:
        topic = topics.get_or_create(uow, note.user_id, topic_path)
        note.topic = topic
        topics.touch(topic)
    if mind_map is not None:
        note.mind_map = mindmap.normalise(mind_map)
    uow.flush()
    return note


def generate_mind_map(c: Container, uow: UnitOfWork, note: Note) -> Note:
    """Ask the AI for a first mind map. Raise MindMapError when it is not set up or fails."""
    if c.mind_mapper is None:
        raise MindMapUnavailable("No mind map provider is set in config.yaml")
    text = note.text
    if not text.strip():
        raise ValueError("The note has no text yet")
    uow.end_transaction()  # the AI call is slow: no connection held during it
    edges = c.mind_mapper.generate(text)
    if not edges:
        raise MindMapError("The AI found no links in this note")
    note.mind_map = mindmap.normalise(mindmap.to_text(edges))
    return note


def delete_note(uow: UnitOfWork, storage: Storage, note: Note) -> None:
    """Shares and comments go with the note. The row goes first; then the audio, with no connection held."""
    audio_key = note.audio_key
    uow.notes.delete(note)
    uow.end_transaction()
    if audio_key:
        try:
            storage.delete(audio_key)
        except Exception:
            log.exception("Could not delete audio %s", audio_key)


def list_notes(uow: UnitOfWork, user: User, topic_id: int | None = None, pending: bool = False,
               limit: int = 50) -> list[Note]:
    """The user's own notes, newest first. pending=True gives the notes still waiting for a topic (the inbox)."""
    topic_ids = None
    if not pending and topic_id is not None:
        topic = topics.get(uow, user.id, topic_id)
        if topic is None:
            return []
        topic_ids = topics.subtree_ids(topic)
    return uow.notes.for_user(user.id, topic_ids=topic_ids, pending=pending, limit=limit)
