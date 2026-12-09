"""Build adapters from config. Adding a provider = one adapter class + one entry here."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.adapters.auth import SupabaseTokenVerifier
from app.adapters.llms import LLMFactory
from app.adapters.mindmappers import LLMMindMapper
from app.adapters.notifiers import ConsoleNotifier, WebPushNotifier
from app.adapters.questionmakers import LLMQuestionMaker
from app.adapters.storage import LocalStorage, S3Storage
from app.adapters.transcribers import DeepgramTranscriber, FallbackTranscriber, FasterWhisperTranscriber
from app.adapters.whatsapp import TwilioWhatsApp
from app.adapters.wordexplainers import LLMWordExplainer
from app.config import ProviderConfig, Secrets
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


def build_mind_mapper(cfg: ProviderConfig | None, secrets: Secrets) -> MindMapper | None:
    """The provider (gemini | claude | openai) comes from config.yaml; LLMFactory picks the adapter."""
    return LLMMindMapper(LLMFactory.from_config(cfg, secrets)) if cfg else None


def build_question_maker(cfg: ProviderConfig | None, secrets: Secrets) -> QuestionMaker | None:
    if cfg is None:
        return None
    llm = LLMFactory.from_config(cfg, secrets, skip=("max_per_chunk",))
    return LLMQuestionMaker(llm, max_per_chunk=cfg.options().get("max_per_chunk", 5))


def build_word_explainer(cfg: ProviderConfig | None, secrets: Secrets) -> WordExplainer | None:
    """Explains the words that you highlight in a note. The provider comes from config.yaml."""
    return LLMWordExplainer(LLMFactory.from_config(cfg, secrets)) if cfg else None


def build_token_verifier(secrets: Secrets) -> TokenVerifier:
    return SupabaseTokenVerifier(supabase_url=secrets.supabase_url, jwt_secret=secrets.supabase_jwt_secret)


def build_whatsapp(secrets: Secrets) -> WhatsAppSender | None:
    """WhatsApp through Twilio, only when its three settings are there. Without them the app has no WhatsApp."""
    if not (secrets.twilio_account_sid and secrets.twilio_auth_token and secrets.twilio_whatsapp_from):
        return None
    return TwilioWhatsApp(secrets.twilio_account_sid, secrets.twilio_auth_token, secrets.twilio_whatsapp_from,
                          {"question": secrets.twilio_content_question, "answer": secrets.twilio_content_answer,
                           "reminder": secrets.twilio_content_reminder})
