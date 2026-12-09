"""The capability interfaces. The rest of the app only talks to these; adapters fill them."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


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


class LLMError(Exception):
    """The model call failed or the reply is not JSON of the requested form."""


class LLMUnavailable(LLMError):
    """The API key of the selected provider is not set on the server."""


class LLM(Protocol):
    """One large language model provider (Gemini, Claude, OpenAI). Picked by LLMFactory from config.yaml."""

    def generate_json(self, instructions: str, text: str, schema: dict[str, Any]) -> dict[str, Any]:
        """Send the instructions and the text; return the reply as a JSON object that matches the schema
        (standard JSON Schema). Raise LLMUnavailable without a key, LLMError on any other failure."""


class WordLookupError(Exception):
    pass


class WordLookupUnavailable(WordLookupError):
    """No provider or no API key is set up on the server."""


@dataclass(frozen=True)
class WordDetails:
    """What the AI says about a highlighted word. It comes from general knowledge, not from the notes."""

    summary: str  # one sentence: what the word means
    explanation: str  # a few sentences with the most useful facts
    examples: tuple[str, ...] = ()
    related: tuple[str, ...] = ()  # related words or ideas


class WordExplainer(Protocol):
    def explain(self, term: str, topic: str) -> WordDetails:
        """Explain a word or a short phrase. topic (e.g. "physics/optics") helps to pick the correct meaning.
        Raise WordLookupError on failure."""


class WhatsAppError(Exception):
    """The WhatsApp provider (Twilio) did not accept the message."""


@dataclass(frozen=True)
class WhatsAppMessage:
    """One outgoing WhatsApp message.

    kind picks the button template of the provider: "question" (a Show answer button), "answer" (rating buttons),
    "reminder" (a Start review button; an approved template, so it can start a conversation), or "text".
    Without a template for the kind, the provider sends text + "\n\n" + hint, and the person replies by typing."""

    to: str  # E.164, for example +919876543210
    text: str
    kind: str = "text"
    hint: str = ""  # the typed-reply instructions, only for a message without buttons
    variables: dict[str, str] = field(default_factory=dict)  # template values; default {"1": text}


class WhatsAppSender(Protocol):
    def send(self, message: WhatsAppMessage) -> None:
        """Send one message. Raise WhatsAppError on failure."""

    def valid_signature(self, url: str, params: dict[str, str], signature: str) -> bool:
        """True when an incoming webhook request really comes from the provider."""
