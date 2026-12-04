"""/api/notes: upload a voice or text note, list the inbox, answer "Which topic?", fix, play, delete."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, Response, UploadFile, status

from app.api.deps import ContainerDep, DbDep
from app.api.schemas import NoteOut, NoteUpdate
from app.models import Note
from app.services import notes as svc

router = APIRouter(prefix="/notes", tags=["notes"])


def _get(db, note_id: int) -> Note:
    note = db.get(Note, note_id)
    if note is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found")
    return note


@router.post("", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
async def create_note(db: DbDep, c: ContainerDep, background: BackgroundTasks,
                      audio: Annotated[UploadFile | None, File()] = None,
                      text: Annotated[str | None, Form(max_length=20_000)] = None,
                      topic: Annotated[str | None, Form(max_length=400)] = None):
    """Send either `audio` (a voice note) or `text`. Without `topic`, every device is asked for one."""
    if audio is not None:
        mime = audio.content_type or ""
        if not svc.base_mime(mime).startswith("audio/"):
            raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "The file is not audio")
        limit = c.cfg.max_upload_mb * 1024 * 1024
        data = await audio.read(limit + 1)
        if len(data) > limit:
            raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, f"Audio is over {c.cfg.max_upload_mb} MB")
        if not data:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The audio file is empty")
        note = svc.save_voice_note(db, c.storage, data, mime, topic)
        db.commit()
        # Reply at once; transcription can take many seconds. The push notification follows.
        background.add_task(svc.transcribe_and_notify, c, note.id)
        return NoteOut.of(note)
    if text and text.strip():
        note = svc.save_text_note(db, text, topic)
        db.commit()
        return NoteOut.of(note)
    raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Send an audio file or some text")


@router.get("", response_model=list[NoteOut])
def list_notes(db: DbDep, topic_id: int | None = None, pending: bool = False,
               limit: Annotated[int, Query(ge=1, le=500)] = 50):
    """`pending=true` gives the inbox: notes still waiting for a topic."""
    return [NoteOut.of(n) for n in svc.list_notes(db, topic_id=topic_id, pending=pending, limit=limit)]


@router.get("/{note_id}", response_model=NoteOut)
def get_note(note_id: int, db: DbDep):
    return NoteOut.of(_get(db, note_id))


@router.patch("/{note_id}", response_model=NoteOut)
def update_note(note_id: int, body: NoteUpdate, db: DbDep):
    """Answer the question (set `topic`) and/or correct the transcript (set `text`)."""
    try:
        note = svc.update_note(db, _get(db, note_id), text=body.text, topic_path=body.topic)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    db.commit()
    return NoteOut.of(note)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: DbDep, c: ContainerDep):
    svc.delete_note(db, c.storage, _get(db, note_id))
    db.commit()


@router.get("/{note_id}/audio")
def get_audio(note_id: int, db: DbDep, c: ContainerDep):
    note = _get(db, note_id)
    if not note.audio_key:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This note has no audio")
    return Response(c.storage.get(note.audio_key), media_type=note.audio_mime or "application/octet-stream",
                    headers={"Cache-Control": "private, max-age=86400"})
