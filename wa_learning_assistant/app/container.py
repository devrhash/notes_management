"""The adapters and settings the API and the background jobs share. Built once at startup."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import sessionmaker

from app.config import AppConfig, Settings
from app.interfaces import (
    MindMapper,
    Notifier,
    QuestionMaker,
    Storage,
    TokenVerifier,
    Transcriber,
    WhatsAppSender,
    WordExplainer,
)
from app.models import make_session_factory
from app.registry import (
    build_mind_mapper,
    build_notifier,
    build_question_maker,
    build_storage,
    build_token_verifier,
    build_transcriber,
    build_whatsapp,
    build_word_explainer,
)
from app.repositories import UnitOfWork, UnitOfWorkFactory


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
    word_explainer: WordExplainer | None = None  # None: no word look-up
    whatsapp: WhatsAppSender | None = None  # None: no WhatsApp (the TWILIO_* settings are not set)
    whatsapp_number: str = ""  # the app's WhatsApp number, shown to users: they send "LINK <code>" to it
    whatsapp_webhook_url: str = ""  # the public URL Twilio calls, when it differs from the URL the server sees

    def unit_of_work(self) -> UnitOfWork:
        """A new session and its repositories. Use it in a with block, so the session closes."""
        return UnitOfWorkFactory(self.session_factory)()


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
        word_explainer=build_word_explainer(settings.word_details, settings.secrets),
        whatsapp=build_whatsapp(settings.secrets),
        whatsapp_number=settings.secrets.twilio_whatsapp_from.removeprefix("whatsapp:"),
        whatsapp_webhook_url=settings.secrets.twilio_webhook_url,
    )
