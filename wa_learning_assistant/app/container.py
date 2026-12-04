"""The adapters and settings the API and the background jobs share. Built once at startup."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import sessionmaker

from app.config import AppConfig, Settings
from app.interfaces import Notifier, Storage, Transcriber
from app.models import make_session_factory
from app.registry import build_notifier, build_storage, build_transcriber


@dataclass
class Container:
    session_factory: sessionmaker
    storage: Storage
    transcriber: Transcriber
    notifier: Notifier
    cfg: AppConfig
    app_token: str
    vapid_public_key: str


def build_container(settings: Settings) -> Container:
    return Container(
        session_factory=make_session_factory(settings.database_url),
        storage=build_storage(settings.storage, settings.secrets),
        transcriber=build_transcriber(settings.transcriber, settings.secrets),
        notifier=build_notifier(settings.notifier, settings.secrets),
        cfg=settings.app,
        app_token=settings.secrets.app_token,
        vapid_public_key=settings.secrets.vapid_public_key,
    )
