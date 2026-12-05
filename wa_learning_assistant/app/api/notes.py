"""/api/notes: upload a voice or text note, list the inbox, answer "Which topic?", fix, play, delete,
the mind map, sharing with other users, and comments."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, Response, UploadFile, status

from app.api.deps import ContainerDep, UowDep, UserDep
from app.api.schemas import (
    CommentIn,
    CommentOut,
    NoteOut,
    NoteUpdate,
    QuestionOut,
    QuestionSyncOut,
    ShareIn,
    ShareOut,
)
from app.interfaces import MindMapError, MindMapUnavailable, QuestionError, QuestionsUnavailable
from app.models import Note, User
from app.services import notes as svc
from app.services import questions as question_svc
from app.services import sharing
from app.textformat import MAX_NOTE_MARKDOWN

router = APIRouter(prefix="/notes", tags=["notes"])


def _readable(uow, user: User, note_id: int) -> Note:
    try:
        return sharing.readable_note(uow, user, note_id)
    except sharing.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found") from None


def _owned(uow, user: User, note_id: int) -> Note:
    try:
        return sharing.owned_note(uow, user, note_id)
    except sharing.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Note not found") from None
    except sharing.Forbidden as e:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(e)) from None


@router.post("", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
async def create_note(uow: UowDep, c: ContainerDep, user: UserDep, background: BackgroundTasks,
                      audio: Annotated[UploadFile | None, File()] = None,
                      text: Annotated[str | None, Form(max_length=MAX_NOTE_MARKDOWN)] = None,
                      topic: Annotated[str | None, Form(max_length=400)] = None):
    """Send either `audio` (a voice note) or `text`. Without `topic`, your devices are asked for one."""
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
        note = svc.save_voice_note(uow, c.storage, user, data, mime, topic)
        # The note is saved before the reply (see app/api/deps.py), so the background job finds it.
        # Reply at once; transcription can take many seconds. The push notification follows.
        background.add_task(svc.transcribe_and_notify, c, note.id)
        return NoteOut.of(note, user)
    if text and text.strip():
        note = svc.save_text_note(uow, user, text, topic)
        return NoteOut.of(note, user)
    raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Send an audio file or some text")


@router.get("", response_model=list[NoteOut])
def list_notes(uow: UowDep, user: UserDep, topic_id: int | None = None, pending: bool = False,
               limit: Annotated[int, Query(ge=1, le=500)] = 50):
    """Your own notes. `pending=true` gives the inbox: notes still waiting for a topic."""
    return [NoteOut.of(n, user) for n in svc.list_notes(uow, user, topic_id=topic_id, pending=pending, limit=limit)]


@router.get("/{note_id}", response_model=NoteOut)
def get_note(note_id: int, uow: UowDep, user: UserDep):
    """Your note, or a note that someone shared with you."""
    return NoteOut.of(_readable(uow, user, note_id), user)


@router.patch("/{note_id}", response_model=NoteOut)
def update_note(note_id: int, body: NoteUpdate, uow: UowDep, user: UserDep):
    """Answer the question (set `topic`), correct the transcript (set `text`), or edit the mind map. Owner only."""
    note = _owned(uow, user, note_id)
    try:
        note = svc.update_note(uow, note, text=body.text, topic_path=body.topic, mind_map=body.mind_map)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    return NoteOut.of(note, user)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, uow: UowDep, c: ContainerDep, user: UserDep):
    svc.delete_note(uow, c.storage, _owned(uow, user, note_id))


@router.get("/{note_id}/audio")
def get_audio(note_id: int, uow: UowDep, c: ContainerDep, user: UserDep):
    note = _readable(uow, user, note_id)
    if not note.audio_key:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This note has no audio")
    key = note.audio_key
    uow.end_transaction()  # the download can be slow: no connection held during it
    return Response(c.storage.get(key), media_type=note.audio_mime or "application/octet-stream",
                    headers={"Cache-Control": "private, max-age=86400"})


@router.post("/{note_id}/mind-map/generate", response_model=NoteOut)
def generate_mind_map(note_id: int, uow: UowDep, c: ContainerDep, user: UserDep):
    """Ask the AI (Gemini) for a first mind map from the note text. It replaces the current map. Owner only."""
    note = _owned(uow, user, note_id)
    try:
        svc.generate_mind_map(c, uow, note)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    except MindMapUnavailable as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None
    except MindMapError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from None
    return NoteOut.of(note, user)


@router.get("/{note_id}/questions", response_model=list[QuestionOut])
def list_questions(note_id: int, uow: UowDep, user: UserDep):
    """The study questions of your note (the ones still in use). Owner only."""
    note = _owned(uow, user, note_id)
    return [QuestionOut.of(q) for q in sorted(note.questions, key=lambda q: q.id) if q.active]


@router.post("/{note_id}/questions/generate", response_model=QuestionSyncOut)
def generate_questions(note_id: int, uow: UowDep, c: ContainerDep, user: UserDep):
    """"Make questions now": the same work as the nightly job, for this note only. Owner only."""
    note = _owned(uow, user, note_id)
    if note.status != "ready" or not note.text.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The note has no text yet")
    try:
        result = question_svc.sync_note(uow, c.question_maker, note)
    except QuestionsUnavailable as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None
    except QuestionError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from None
    uow.refresh(note)
    return QuestionSyncOut(added=result.added, retired=result.retired,
                           total=sum(1 for q in note.questions if q.active))


@router.get("/{note_id}/shares", response_model=list[ShareOut])
def list_shares(note_id: int, uow: UowDep, user: UserDep):
    """The users this note is shared with. Owner only."""
    return [ShareOut.of(s) for s in sharing.shares_of(uow, _owned(uow, user, note_id))]


@router.post("/{note_id}/shares", response_model=ShareOut, status_code=status.HTTP_201_CREATED)
def share_note(note_id: int, body: ShareIn, uow: UowDep, c: ContainerDep, user: UserDep):
    """Share with the user who signs in with `email`. It shows in their Shared folder and sends them a push."""
    note = _owned(uow, user, note_id)
    try:
        s = sharing.share(uow, c.notifier, note, user, body.email)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    return ShareOut.of(s)


@router.delete("/{note_id}/shares/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def unshare_note(note_id: int, user_id: str, uow: UowDep, user: UserDep):
    sharing.unshare(uow, _owned(uow, user, note_id), user_id)


@router.get("/{note_id}/comments", response_model=list[CommentOut])
def list_comments(note_id: int, uow: UowDep, user: UserDep):
    return [CommentOut.of(cm, user) for cm in _readable(uow, user, note_id).comments]


@router.post("/{note_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(note_id: int, body: CommentIn, uow: UowDep, c: ContainerDep, user: UserDep):
    """The owner and every user the note is shared with can comment. The others get a push."""
    note = _readable(uow, user, note_id)
    try:
        comment = sharing.add_comment(uow, c.notifier, note, user, body.text)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    return CommentOut.of(comment, user)


@router.delete("/{note_id}/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(note_id: int, comment_id: int, uow: UowDep, user: UserDep):
    note = _readable(uow, user, note_id)
    try:
        sharing.delete_comment(uow, note, user, comment_id)
    except sharing.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Comment not found") from None
    except sharing.Forbidden as e:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(e)) from None
