"""The capability interfaces. The rest of the app only talks to these; adapters fill them."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


class TranscriptionError(Exception):
    pass


class SubscriptionGone(Exception):
    """The push service says this subscription no longer exists. Remove it."""


class Transcriber(Protocol):
    def transcribe(self, audio: bytes, mime_type: str) -> str:
        """Return the text of a voice note. Raise TranscriptionError on failure."""


class Storage(Protocol):
    def put(self, key: str, data: bytes, content_type: str) -> str:
        """Store bytes under key; return the key."""

    def get(self, key: str) -> bytes:
        """Return the bytes stored under key."""

    def delete(self, key: str) -> None:
        """Remove the bytes stored under key. No error if they are not there."""


@dataclass(frozen=True)
class PushTarget:
    """One browser or phone that agreed to get notifications (a Web Push subscription)."""

    endpoint: str
    p256dh: str
    auth: str


@dataclass(frozen=True)
class PushMessage:
    title: str
    body: str
    url: str = "/"  # the page the app opens when you tap the notification
    tag: str = ""  # a new message with the same tag replaces the old one on the device
    data: dict = field(default_factory=dict)


class Notifier(Protocol):
    def send(self, target: PushTarget, message: PushMessage) -> None:
        """Deliver one notification. Raise SubscriptionGone if the target no longer exists."""


class InvalidToken(Exception):
    """The sign-in token is missing, expired, or not signed by our auth provider."""


@dataclass(frozen=True)
class Identity:
    """Who sent the request, as the auth provider says."""

    user_id: str
    email: str
    display_name: str = ""


class TokenVerifier(Protocol):
    def verify(self, token: str) -> Identity:
        """Check the token's signature and expiry. Raise InvalidToken if it is not good."""


class MindMapError(Exception):
    pass


class MindMapUnavailable(MindMapError):
    """No provider or no API key is set up on the server."""


class MindMapper(Protocol):
    def generate(self, text: str) -> list[tuple[str, str]]:
        """Read a note and return the links between its ideas as (from, to) pairs. Raise MindMapError on failure."""


class QuestionError(Exception):
    pass


class QuestionsUnavailable(QuestionError):
    """No provider or no API key is set up on the server."""


@dataclass(frozen=True)
class GeneratedQuestion:
    kind: str  # "qa" or "cloze"
    prompt: str
    answer: str
    evidence: str  # the exact sentence of the note that gives the answer


class QuestionMaker(Protocol):
    def generate(self, text: str) -> list[GeneratedQuestion]:
        """Read one part of a note and return study questions. Raise QuestionError on failure."""
