import json

import httpx
import pytest
from py_vapid import Vapid01

from app.adapters.notifiers import WebPushNotifier
from app.adapters.storage import LocalStorage
from app.adapters.transcribers import DeepgramTranscriber, FallbackTranscriber
from app.config import ProviderConfig, Secrets
from app.interfaces import PushMessage, PushTarget, SubscriptionGone, TranscriptionError
from app.registry import build_notifier, build_transcriber
from scripts.generate_vapid_keys import main as generate_keys
from tests.conftest import FakeTranscriber


def test_deepgram_adapter_sends_multilingual_request():
    seen = {}

    def handler(request: httpx.Request):
        seen["url"], seen["auth"], seen["ctype"] = request.url, request.headers["authorization"], \
            request.headers["content-type"]
        return httpx.Response(200, json={"results": {"channels": [{"alternatives": [{"transcript": " namaste "}]}]}})

    t = DeepgramTranscriber("key", client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert t.transcribe(b"ogg", "audio/ogg; codecs=opus") == "namaste"
    assert seen["url"].params["language"] == "multi" and seen["url"].params["model"] == "nova-3"
    assert seen["auth"] == "Token key" and seen["ctype"] == "audio/ogg"


def test_deepgram_errors_become_transcription_errors():
    t = DeepgramTranscriber("key", client=httpx.Client(transport=httpx.MockTransport(
        lambda r: httpx.Response(402, json={"err": "no credit"}))))
    with pytest.raises(TranscriptionError):
        t.transcribe(b"ogg", "audio/ogg")


def test_fallback_used_when_primary_fails():
    t = FallbackTranscriber(FakeTranscriber(fail=True), FakeTranscriber(text="from fallback"))
    assert t.transcribe(b"x", "audio/ogg") == "from fallback"


def test_registry_builds_deepgram_with_fallback():
    cfg = ProviderConfig(provider="deepgram", model="nova-3", language="multi",
                         fallback={"provider": "faster_whisper", "model": "medium"})
    t = build_transcriber(cfg, Secrets(deepgram_api_key="k"))
    assert isinstance(t, FallbackTranscriber) and isinstance(t.primary, DeepgramTranscriber)


def test_registry_rejects_unknown_provider():
    with pytest.raises(ValueError, match="Unknown transcriber"):
        build_transcriber(ProviderConfig(provider="nope"), Secrets())


def test_local_storage_round_trip_and_blocks_path_escape(tmp_path):
    s = LocalStorage(tmp_path)
    s.put("voice/a.ogg", b"data", "audio/ogg")
    assert s.get("voice/a.ogg") == b"data"
    with pytest.raises(ValueError):
        s.put("../evil", b"x", "text/plain")

    s.delete("voice/a.ogg")
    s.delete("voice/a.ogg")  # a second delete is not an error
    with pytest.raises(FileNotFoundError):
        s.get("voice/a.ogg")


def _keys(capsys) -> dict[str, str]:
    generate_keys()
    return dict(line.split("=", 1) for line in capsys.readouterr().out.split())


def test_generated_vapid_keys_load_in_pywebpush(capsys):
    keys = _keys(capsys)
    assert len(keys["VAPID_PUBLIC_KEY"]) == 87  # 65-byte uncompressed P-256 point, base64url
    Vapid01.from_string(keys["VAPID_PRIVATE_KEY"])  # raises if the format is wrong


def test_registry_builds_webpush_and_needs_keys(capsys):
    with pytest.raises(ValueError, match="VAPID"):
        build_notifier(ProviderConfig(provider="webpush"), Secrets())
    keys = _keys(capsys)
    n = build_notifier(ProviderConfig(provider="webpush"),
                       Secrets(vapid_private_key=keys["VAPID_PRIVATE_KEY"], vapid_subject="mailto:a@b.c"))
    assert isinstance(n, WebPushNotifier)


def test_webpush_maps_gone_subscriptions(monkeypatch):
    import pywebpush

    class Resp:
        status_code = 410

    seen = {}

    def fake_webpush(**kw):
        seen.update(kw)
        raise pywebpush.WebPushException("gone", response=Resp())

    monkeypatch.setattr(pywebpush, "webpush", fake_webpush)
    n = WebPushNotifier(private_key="k", subject="mailto:a@b.c")
    with pytest.raises(SubscriptionGone):
        n.send(PushTarget("https://push.example/x", "p", "a"), PushMessage("T", "B", url="/inbox/1"))
    assert json.loads(seen["data"])["url"] == "/inbox/1"
    assert seen["subscription_info"]["keys"] == {"p256dh": "p", "auth": "a"}
