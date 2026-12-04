"""Build adapters from config. Adding a provider = one adapter class + one entry here."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.adapters.notifiers import ConsoleNotifier, WebPushNotifier
from app.adapters.storage import LocalStorage, S3Storage
from app.adapters.transcribers import DeepgramTranscriber, FallbackTranscriber, FasterWhisperTranscriber
from app.config import ProviderConfig, Secrets
from app.interfaces import Notifier, Storage, Transcriber

Factory = Callable[[dict[str, Any], Secrets], Any]

TRANSCRIBERS: dict[str, Factory] = {
    "deepgram": lambda o, s: DeepgramTranscriber(api_key=s.deepgram_api_key, **o),
    "faster_whisper": lambda o, s: FasterWhisperTranscriber(**o),
}

STORAGES: dict[str, Factory] = {
    "local": lambda o, s: LocalStorage(**o),
    "s3": lambda o, s: S3Storage(endpoint_url=s.s3_endpoint_url, access_key_id=s.s3_access_key_id,
                                 secret_access_key=s.s3_secret_access_key, **o),
}

NOTIFIERS: dict[str, Factory] = {
    "webpush": lambda o, s: WebPushNotifier(private_key=s.vapid_private_key, subject=s.vapid_subject, **o),
    "console": lambda o, s: ConsoleNotifier(),
}


def _build(table: dict[str, Factory], cfg: ProviderConfig, secrets: Secrets, kind: str):
    try:
        factory = table[cfg.provider]
    except KeyError:
        raise ValueError(f"Unknown {kind} provider '{cfg.provider}'. Choices: {', '.join(table)}") from None
    return factory(cfg.options(), secrets)


def build_transcriber(cfg: ProviderConfig, secrets: Secrets) -> Transcriber:
    primary = _build(TRANSCRIBERS, cfg, secrets, "transcriber")
    if cfg.fallback:
        return FallbackTranscriber(primary, build_transcriber(cfg.fallback, secrets))
    return primary


def build_storage(cfg: ProviderConfig, secrets: Secrets) -> Storage:
    return _build(STORAGES, cfg, secrets, "storage")


def build_notifier(cfg: ProviderConfig, secrets: Secrets) -> Notifier:
    return _build(NOTIFIERS, cfg, secrets, "notifier")
