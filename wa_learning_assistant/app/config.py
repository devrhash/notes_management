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
    app_token: str = ""  # the password the web app sends with each request
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = ""  # mailto: or https: contact for the push services
    deepgram_api_key: str = ""
    s3_endpoint_url: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""

    @classmethod
    def from_env(cls) -> Secrets:
        return cls(**{name: os.environ.get(name.upper(), "") for name in cls.model_fields})


class Settings(BaseModel):
    transcriber: ProviderConfig
    storage: ProviderConfig
    notifier: ProviderConfig
    database_url: str
    app: AppConfig = AppConfig()
    secrets: Secrets = Secrets()
    frontend_dist: Path | None = ROOT / "frontend" / "dist"  # served at / when it exists


def load_settings(config_path: Path | None = None) -> Settings:
    load_dotenv(ROOT / ".env")
    raw = yaml.safe_load((config_path or ROOT / "config.yaml").read_text(encoding="utf-8"))
    db_env = (raw.get("database") or {}).get("url_env", "DATABASE_URL")
    default_db = f"sqlite:///{ROOT / 'data' / 'app.db'}"
    return Settings(
        transcriber=raw["transcriber"],
        storage=raw["storage"],
        notifier=raw["notifier"],
        database_url=os.environ.get(db_env) or default_db,
        app=raw.get("app") or {},
        secrets=Secrets.from_env(),
    )
