"""Save, transcribe, file, correct and remove the notes of one user. No HTTP here; the API layer calls these."""
from __future__ import annotations

import hashlib
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import mindmap, topics
from app.container import Container
from app.interfaces import MindMapError, MindMapUnavailable, Storage, TranscriptionError
from app.models import Note, NoteStatus, Topic, User, utcnow
from app.services import push

log = logging.getLogger(__name__)

# Browsers record webm (Chrome, Firefox) or mp4 (Safari); phones upload m4a, mp3, ogg or wav.
_EXTENSIONS = {"audio/ogg": "ogg", "audio/webm": "webm", "audio/mp4": "m4a", "audio/x-m4a": "m4a",
               "audio/aac": "aac", "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav",
               "audio/flac": "flac"}


def content_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode()).hexdigest()


def base_mime(mime_type: str) -> str:
    return mime_type.split(";")[0].strip().lower()


def _topic_or_none(db: Session, user: User, topic_path: str | None) -> Topic | None:
    return topics.get_or_create(db, user.id, topic_path) if topic_path and topic_path.strip() else None


def save_text_note(db: Session, user: User, text: str, topic_path: str | None) -> Note:
    topic = _topic_or_none(db, user, topic_path)
    note = Note(user_id=user.id, topic=topic, text=text.strip(), source="typed", status=NoteStatus.READY,
                content_hash=content_hash(text))
    db.add(note)
    if topic:
        topics.touch(topic)
    db.flush()
    return note


def save_voice_note(db: Session, storage: Storage, user: User, audio: bytes, mime_type: str,
                    topic_path: str | None) -> Note:
    """Store the audio and a note that waits for its transcript. Call transcribe_and_notify next."""
    topic = _topic_or_none(db, user, topic_path)
    ext = _EXTENSIONS.get(base_mime(mime_type), "bin")
    key = f"voice/{user.id}/{utcnow():%Y/%m}/{uuid.uuid4().hex}.{ext}"
    storage.put(key, audio, mime_type)
    note = Note(user_id=user.id, topic=topic, text="", source="voice", status=NoteStatus.PROCESSING,
                audio_key=key, audio_mime=mime_type)
    db.add(note)
    if topic:
        topics.touch(topic)
    db.flush()
    return note


def transcribe_and_notify(c: Container, note_id: int) -> None:
    """Background job: transcribe one voice note, then ask the owner's devices which topic it belongs to."""
    with c.session_factory() as db:
        note = db.get(Note, note_id)
        if note is None or note.audio_key is None:
            return
        try:
            text = c.transcriber.transcribe(c.storage.get(note.audio_key), note.audio_mime or "audio/ogg")
            note.text, note.status = text, NoteStatus.READY
        except TranscriptionError as e:
            log.error("Transcription of note %s failed: %s", note_id, e)
            note.status = NoteStatus.FAILED
        except Exception:
            log.exception("Transcription of note %s failed", note_id)
            note.status = NoteStatus.FAILED
        note.content_hash = content_hash(note.text)
        db.commit()
        if note.topic_id is None:
            push.notify_user(db, c.notifier, note.user_id, push.ask_topic_message(note))
            db.commit()


def update_note(db: Session, note: Note, text: str | None = None, topic_path: str | None = None,
                mind_map: str | None = None) -> Note:
    """Raise ValueError for an empty topic or a mind map that is not correct."""
    if text is not None:
        note.text, note.content_hash = text.strip(), content_hash(text)
        if note.status == NoteStatus.FAILED:
            note.status = NoteStatus.READY  # you typed the transcript yourself
    if topic_path is not None:
        topic = topics.get_or_create(db, note.user_id, topic_path)
        note.topic = topic
        topics.touch(topic)
    if mind_map is not None:
        note.mind_map = mindmap.normalise(mind_map)
    db.flush()
    return note


def generate_mind_map(c: Container, note: Note) -> Note:
    """Ask the AI for a first mind map. Raise MindMapError when it is not set up or fails."""
    if c.mind_mapper is None:
        raise MindMapUnavailable("No mind map provider is set in config.yaml")
    if not note.text.strip():
        raise ValueError("The note has no text yet")
    edges = c.mind_mapper.generate(note.text)
    if not edges:
        raise MindMapError("The AI found no links in this note")
    note.mind_map = mindmap.normalise(mindmap.to_text(edges))
    return note


def delete_note(db: Session, storage: Storage, note: Note) -> None:
    """Shares and comments go with the note."""
    if note.audio_key:
        try:
            storage.delete(note.audio_key)
        except Exception:
            log.exception("Could not delete audio %s", note.audio_key)
    db.delete(note)


def list_notes(db: Session, user: User, topic_id: int | None = None, pending: bool = False,
               limit: int = 50) -> list[Note]:
    """The user's own notes, newest first. pending=True gives the notes still waiting for a topic (the inbox)."""
    q = select(Note).where(Note.user_id == user.id)
    if pending:
        q = q.where(Note.topic_id.is_(None))
    elif topic_id is not None:
        topic = topics.get(db, user.id, topic_id)
        if topic is None:
            return []
        q = q.where(Note.topic_id.in_(topics.subtree_ids(topic)))
    return list(db.scalars(q.order_by(Note.created_at.desc(), Note.id.desc()).limit(limit)))
