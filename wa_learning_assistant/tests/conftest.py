from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.adapters.storage import LocalStorage
from app.config import AppConfig, ProviderConfig, Settings
from app.container import Container
from app.interfaces import PushMessage, PushTarget, SubscriptionGone, TranscriptionError
from app.main import create_app
from app.models import make_session_factory

TOKEN = "test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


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


class FakeTranscriber:
    def __init__(self, text="lens power is one over focal length", fail=False):
        self.text, self.fail = text, fail

    def transcribe(self, audio, mime_type):
        if self.fail:
            raise TranscriptionError("boom")
        return self.text


@pytest.fixture
def notifier():
    return FakeNotifier()


@pytest.fixture
def transcriber():
    return FakeTranscriber()


@pytest.fixture
def container(tmp_path, notifier, transcriber):
    return Container(
        session_factory=make_session_factory(f"sqlite:///{tmp_path / 'test.db'}"),
        storage=LocalStorage(tmp_path / "media"),
        transcriber=transcriber,
        notifier=notifier,
        cfg=AppConfig(recent_topics=3, max_upload_mb=1),
        app_token=TOKEN,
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


def subscribe(client, endpoint="https://push.example/abc"):
    r = client.post("/api/push/subscriptions", json={"endpoint": endpoint, "keys": {"p256dh": "p", "auth": "a"}})
    assert r.status_code == 204
