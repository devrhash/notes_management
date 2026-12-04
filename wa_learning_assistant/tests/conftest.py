from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.adapters.storage import LocalStorage
from app.config import AppConfig, ProviderConfig, Settings
from app.container import Container
from app.interfaces import (
    GeneratedQuestion,
    Identity,
    InvalidToken,
    MindMapError,
    PushMessage,
    PushTarget,
    QuestionError,
    SubscriptionGone,
    TranscriptionError,
)
from app.main import create_app
from app.models import make_session_factory

ALICE = {"Authorization": "Bearer alice-token"}
BOB = {"Authorization": "Bearer bob-token"}
CAROL = {"Authorization": "Bearer carol-token"}
AUTH = ALICE  # the default client signs in as Alice


TEST_USERS = {
    "alice-token": Identity("u-alice", "alice@example.com", "Alice"),
    "bob-token": Identity("u-bob", "bob@example.com", "Bob"),
    "carol-token": Identity("u-carol", "carol@example.com"),
}


class FakeVerifier:
    """Stands in for Supabase: each test token belongs to one person."""

    def verify(self, token: str) -> Identity:
        try:
            return TEST_USERS[token]
        except KeyError:
            raise InvalidToken("unknown test token") from None


class FakeNotifier:
    def __init__(self):
        self.sent: list[tuple[PushTarget, PushMessage]] = []
        self.gone: set[str] = set()

    def send(self, target, message):
        if target.endpoint in self.gone:
            raise SubscriptionGone(target.endpoint)
        self.sent.append((target, message))

    @property
    def last(self) -> PushMessage:
        return self.sent[-1][1]

    def endpoints(self) -> list[str]:
        return [t.endpoint for t, _ in self.sent]


class FakeTranscriber:
    def __init__(self, text="lens power is one over focal length", fail=False):
        self.text, self.fail = text, fail

    def transcribe(self, audio, mime_type):
        if self.fail:
            raise TranscriptionError("boom")
        return self.text


class FakeMindMapper:
    def __init__(self, edges=None, fail=False):
        self.edges = edges if edges is not None else [("A", "B"), ("B", "C"), ("C", "A"), ("C", "D")]
        self.fail = fail
        self.seen: list[str] = []

    def generate(self, text):
        self.seen.append(text)
        if self.fail:
            raise MindMapError("quota")
        return self.edges


class FakeQuestionMaker:
    """Makes one good question for each sentence of the part (its evidence is that sentence),
    plus one invented question that the evidence check must remove."""

    def __init__(self, fail=False):
        self.fail = fail
        self.calls: list[str] = []

    def generate(self, text):
        self.calls.append(text)
        if self.fail:
            raise QuestionError("quota")
        sentences = [s.strip() for s in text.replace("\n", " ").split(".") if len(s.split()) >= 3]
        made = [GeneratedQuestion("qa", f"What about: {s[:40]}?", s.split()[-1], s) for s in sentences]
        return [*made, GeneratedQuestion("qa", "Invented?", "x", "this sentence is not in the note at all")]


@pytest.fixture
def question_maker():
    return FakeQuestionMaker()


@pytest.fixture
def notifier():
    return FakeNotifier()


@pytest.fixture
def transcriber():
    return FakeTranscriber()


@pytest.fixture
def mind_mapper():
    return FakeMindMapper()


@pytest.fixture
def container(tmp_path, notifier, transcriber, mind_mapper, question_maker):
    return Container(
        session_factory=make_session_factory(f"sqlite:///{tmp_path / 'test.db'}"),
        storage=LocalStorage(tmp_path / "media"),
        transcriber=transcriber,
        notifier=notifier,
        token_verifier=FakeVerifier(),
        mind_mapper=mind_mapper,
        question_maker=question_maker,
        cfg=AppConfig(recent_topics=3, max_upload_mb=1),
        vapid_public_key="BPublicKey",
    )


@pytest.fixture
def settings(tmp_path):
    return Settings(
        transcriber=ProviderConfig(provider="faster_whisper"),
        storage=ProviderConfig(provider="local", path=str(tmp_path / "media")),
        notifier=ProviderConfig(provider="console"),
        database_url=f"sqlite:///{tmp_path / 'db.sqlite'}",
        frontend_dist=None,
    )


@pytest.fixture
def client(settings, container):
    with TestClient(create_app(settings, container), headers=AUTH) as c:
        yield c


def subscribe(client, endpoint="https://push.example/abc", headers=None):
    r = client.post("/api/push/subscriptions", json={"endpoint": endpoint, "keys": {"p256dh": "p", "auth": "a"}},
                    headers=headers)
    assert r.status_code == 204


def sign_in(client, headers):
    """A user exists in our table only after the first request (like a first sign-in)."""
    assert client.get("/api/me", headers=headers).status_code == 200
