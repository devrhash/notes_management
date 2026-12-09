"""Request and response bodies of the JSON API."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app import mindmap
from app.models import Note, NoteComment, NoteShare, Question, Topic, User, WhatsAppSubscription, Word
from app.services.search import SearchHit
from app.services.words import details_of
from app.textformat import MAX_NOTE_MARKDOWN


def _as_utc(value: datetime | None) -> datetime | None:
    """SQLite drops the time zone; every stored time is UTC, so put it back for the browser."""
    return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]


class UserOut(BaseModel):
    id: str
    email: str
    name: str

    @classmethod
    def of(cls, u: User) -> UserOut:
        return cls(id=u.id, email=u.email, name=u.name)


class MindMapOut(BaseModel):
    """The arrow lines, and the same map as nodes and edges for drawing."""

    text: str
    nodes: list[str]
    edges: list[tuple[str, str]]

    @classmethod
    def of(cls, text: str) -> MindMapOut:
        try:
            m = mindmap.parse(text)
        except ValueError:  # stored text is always checked; this is only a guard
            return cls(text=text, nodes=[], edges=[])
        return cls(text=text, nodes=m.nodes, edges=m.edges)


class NoteOut(BaseModel):
    id: int
    text: str
    source: str
    status: str
    # The owner's topic; None for a note that someone shared with you (their topics are private).
    topic_id: int | None
    topic_path: str | None
    has_audio: bool
    audio_mime: str | None
    created_at: UtcDatetime
    is_owner: bool
    owner: UserOut
    mind_map: MindMapOut
    shared_at: UtcDatetime | None = None  # only in the Shared folder list

    @classmethod
    def of(cls, n: Note, viewer: User, shared_at: datetime | None = None) -> NoteOut:
        mine = n.user_id == viewer.id
        return cls(id=n.id, text=n.text, source=n.source, status=n.status,
                   topic_id=n.topic_id if mine else None,
                   topic_path=n.topic.path if mine and n.topic else None, has_audio=n.audio_key is not None,
                   audio_mime=n.audio_mime, created_at=n.created_at, is_owner=mine, owner=UserOut.of(n.user),
                   mind_map=MindMapOut.of(n.mind_map), shared_at=shared_at)


class NoteUpdate(BaseModel):
    text: str | None = Field(None, max_length=MAX_NOTE_MARKDOWN, description="Markdown")
    topic: str | None = Field(None, min_length=1, max_length=400, description="Topic path, e.g. physics/optics")
    mind_map: str | None = Field(None, max_length=20_000, description='Arrow lines: "A -> B", "C -> A, D"')


class MeUpdate(BaseModel):
    timezone: str | None = Field(None, max_length=64, description='IANA name, e.g. "Asia/Kolkata"')
    review_hour: int | None = Field(None, ge=0, le=23, description="Local hour of the daily review reminder")


class MeOut(UserOut):
    timezone: str
    review_hour: int


class QuestionOut(BaseModel):
    id: int
    note_id: int
    kind: str
    prompt: str
    answer: str
    evidence: str
    due: UtcDatetime

    @classmethod
    def of(cls, q: Question) -> QuestionOut:
        return cls(id=q.id, note_id=q.note_id, kind=q.kind, prompt=q.prompt, answer=q.answer, evidence=q.evidence,
                   due=q.due)


class ReviewItemOut(QuestionOut):
    """A due question, with the time until it comes back for each rating ("1": Again … "4": Easy), in seconds."""

    intervals: dict[int, int]
    note_topic: str | None


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=4, description="1 Again, 2 Hard, 3 Good, 4 Easy")
    duration_ms: int | None = Field(None, ge=0, le=3_600_000)


class ReviewStatsOut(BaseModel):
    due_today: int
    total: int


class QuestionSyncOut(BaseModel):
    added: int
    retired: int
    total: int


class ShareIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)


class ShareOut(BaseModel):
    user: UserOut
    created_at: UtcDatetime

    @classmethod
    def of(cls, s: NoteShare) -> ShareOut:
        return cls(user=UserOut.of(s.recipient), created_at=s.created_at)


class CommentIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class CommentOut(BaseModel):
    id: int
    note_id: int
    author: UserOut
    text: str
    created_at: UtcDatetime
    can_delete: bool

    @classmethod
    def of(cls, c: NoteComment, viewer: User) -> CommentOut:
        return cls(id=c.id, note_id=c.note_id, author=UserOut.of(c.author), text=c.text, created_at=c.created_at,
                   can_delete=viewer.id in (c.author_id, c.note.user_id))


class TopicOut(BaseModel):
    id: int
    title: str
    path: str
    parent_id: int | None
    note_count: int
    last_used_at: UtcDatetime | None

    @classmethod
    def of(cls, t: Topic, note_count: int) -> TopicOut:
        return cls(id=t.id, title=t.title, path=t.path, parent_id=t.parent_id,
                   note_count=note_count, last_used_at=t.last_used_at)


class TopicCreate(BaseModel):
    path: str = Field(min_length=1, max_length=400)


class SearchHitOut(BaseModel):
    """One note that matches a search. highlights: the (start, end) of each match in the snippet."""

    note_id: int
    title: str
    snippet: str
    highlights: list[tuple[int, int]]
    matches: int
    topic_id: int | None
    topic_path: str | None
    has_audio: bool
    created_at: UtcDatetime

    @classmethod
    def of(cls, h: SearchHit) -> SearchHitOut:
        n = h.note
        return cls(note_id=n.id, title=h.title, snippet=h.snippet, highlights=h.highlights, matches=h.matches,
                   topic_id=n.topic_id, topic_path=n.topic.path if n.topic else None,
                   has_audio=n.audio_key is not None, created_at=n.created_at)


class WordIn(BaseModel):
    note_id: int
    term: str = Field(min_length=1, max_length=200, description="The highlighted text")


class WordOut(BaseModel):
    """A highlighted word and the details from the AI (general knowledge, not from the note)."""

    id: int
    term: str
    topic_id: int
    topic_path: str
    visit_count: int
    created_at: UtcDatetime
    last_visited_at: UtcDatetime | None
    summary: str
    explanation: str
    examples: list[str]
    related: list[str]

    @classmethod
    def of(cls, w: Word) -> WordOut:
        d = details_of(w)
        return cls(id=w.id, term=w.term, topic_id=w.topic_id, topic_path=w.topic.path, visit_count=w.visit_count,
                   created_at=w.created_at, last_visited_at=w.last_visited_at, summary=d.summary,
                   explanation=d.explanation, examples=list(d.examples), related=list(d.related))


class PushKeys(BaseModel):
    p256dh: str = Field(max_length=255)
    auth: str = Field(max_length=255)


class PushSubscriptionIn(BaseModel):
    """The JSON that the browser's PushSubscription.toJSON() returns."""

    endpoint: str = Field(max_length=1024)
    keys: PushKeys


class PushEndpoint(BaseModel):
    endpoint: str = Field(max_length=1024)


class PublicKeyOut(BaseModel):
    public_key: str


class SentOut(BaseModel):
    sent: int


# ---- WhatsApp ------------------------------------------------------------------------------------------------


class WhatsAppLinkedOut(BaseModel):
    phone: str
    opted_out: bool


class WhatsAppStatusOut(BaseModel):
    available: bool  # False: the server has no Twilio settings
    number: str  # the app's WhatsApp number: send "LINK <code>" to it
    linked: WhatsAppLinkedOut | None


class WhatsAppCodeOut(BaseModel):
    code: str
    message: str  # what to send, for example "LINK 123456"
    number: str
    expires_at: UtcDatetime


class WhatsAppNumberIn(BaseModel):
    phone: str = Field(min_length=8, max_length=32, description="With the country code, e.g. +919876543210")
    name: str = Field("", max_length=120)


class WhatsAppSubscriberOut(BaseModel):
    contact_id: int
    name: str
    phone: str
    confirmed: bool  # the person sent LINK <code> from the number
    stopped: bool  # the person sent STOP
    is_me: bool  # the signed-in user's own linked number
    created_at: UtcDatetime

    @classmethod
    def of(cls, s: WhatsAppSubscription, user: User) -> WhatsAppSubscriberOut:
        c = s.contact
        return cls(contact_id=c.id, name=c.name or (c.user.name if c.user else ""), phone=c.phone,
                   confirmed=c.verified, stopped=c.opted_out, is_me=c.user_id == user.id, created_at=s.created_at)


class WhatsAppAddedOut(BaseModel):
    subscriber: WhatsAppSubscriberOut
    code: WhatsAppCodeOut | None  # None: the number is already confirmed
