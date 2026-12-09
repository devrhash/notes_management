"""Load config.yaml (which providers to use) and environment variables (secrets)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent.parent


class ProviderConfig(BaseModel):
    """One capability's provider choice. Extra keys are passed to the adapter as options."""

    model_config = ConfigDict(extra="allow")
    provider: str
    fallback: ProviderConfig | None = None

    def options(self) -> dict[str, Any]:
        return dict(self.model_extra or {})


class AppConfig(BaseModel):
    recent_topics: int = Field(9, ge=1, le=50)  # topics offered first when you answer "Which topic?"
    max_upload_mb: int = Field(25, ge=1, le=200)


class Secrets(BaseModel):
    supabase_url: str = ""  # https://<project>.supabase.co: the sign-in tokens are checked against its keys
    supabase_jwt_secret: str = ""  # only for projects that still sign tokens with the legacy shared secret
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = ""  # mailto: or https: contact for the push services
    deepgram_api_key: str = ""
    s3_endpoint_url: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    # WhatsApp through Twilio (all optional: without them the app has no WhatsApp). See app/adapters/whatsapp.py.
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = ""  # the app's WhatsApp number, for example +14155238886 (the Twilio sandbox)
    twilio_content_question: str = ""  # Content SID (HX…) of the "Show answer" button template
    twilio_content_answer: str = ""  # Content SID of the Again / Hard / Good button template
    twilio_content_reminder: str = ""  # Content SID of the approved "Start review" template
    twilio_webhook_url: str = ""  # the public webhook URL, if the server sees a different one (a proxy)

    @classmethod
    def from_env(cls) -> Secrets:
        return cls(**{name: os.environ.get(name.upper(), "") for name in cls.model_fields})


class Settings(BaseModel):
    transcriber: ProviderConfig
    storage: ProviderConfig
    notifier: ProviderConfig
    mind_map: ProviderConfig | None = None  # None: hand-made mind maps only
    questions: ProviderConfig | None = None  # None: no study questions
    word_details: ProviderConfig | None = None  # None: no word look-up for highlighted words
    database_url: str
    app: AppConfig = AppConfig()
    secrets: Secrets = Secrets()
    frontend_dist: Path | None = ROOT / "frontend" / "dist"  # served at / when it exists


def normalize_db_url(url: str) -> str:
    """Supabase and most hosts give postgres:// or postgresql://; SQLAlchemy needs the psycopg (v3) driver name."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


def load_settings(config_path: Path | None = None) -> Settings:
    load_dotenv(ROOT / ".env")
    raw = yaml.safe_load((config_path or ROOT / "config.yaml").read_text(encoding="utf-8"))
    db_env = (raw.get("database") or {}).get("url_env", "DATABASE_URL")
    default_db = f"sqlite:///{ROOT / 'data' / 'app.db'}"
    return Settings(
        transcriber=raw["transcriber"],
        storage=raw["storage"],
        notifier=raw["notifier"],
        mind_map=raw.get("mind_map"),
        questions=raw.get("questions"),
        word_details=raw.get("word_details"),
        database_url=normalize_db_url(os.environ.get(db_env) or default_db),
        app=raw.get("app") or {},
        secrets=Secrets.from_env(),
    )
