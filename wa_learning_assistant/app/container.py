"""The adapters and settings the API and the background jobs share. Built once at startup."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import sessionmaker

from app.config import AppConfig, Settings
from app.interfaces import MindMapper, Notifier, QuestionMaker, Storage, TokenVerifier, Transcriber
from app.models import make_session_factory
from app.registry import (
    build_mind_mapper,
    build_notifier,
    build_question_maker,
    build_storage,
    build_token_verifier,
    build_transcriber,
)


@dataclass
class Container:
    session_factory: sessionmaker
    storage: Storage
    transcriber: Transcriber
    notifier: Notifier
    token_verifier: TokenVerifier
    mind_mapper: MindMapper | None
    question_maker: QuestionMaker | None
    cfg: AppConfig
    vapid_public_key: str


def build_container(settings: Settings) -> Container:
    return Container(
        session_factory=make_session_factory(settings.database_url),
        storage=build_storage(settings.storage, settings.secrets),
        transcriber=build_transcriber(settings.transcriber, settings.secrets),
        notifier=build_notifier(settings.notifier, settings.secrets),
        token_verifier=build_token_verifier(settings.secrets),
        mind_mapper=build_mind_mapper(settings.mind_map, settings.secrets),
        question_maker=build_question_maker(settings.questions, settings.secrets),
        cfg=settings.app,
        vapid_public_key=settings.secrets.vapid_public_key,
    )
