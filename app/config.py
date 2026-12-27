from __future__ import annotations
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), env_file_encoding="utf-8", extra="ignore")

    bot_token: str = ""
    webhook_base_url: str = ""
    webhook_secret: str = "change-me-webhook-secret"
    webhook_path: str = "/webhook"

    admin_ids: str = ""
    admin_username: str = "admin"
    admin_password: str = "change-this-strong-password"
    session_secret: str = "change-me-session-secret"

    database_url: str = "sqlite+aiosqlite:///./data/bilal.db"

    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_temperature: float = 0.6
    ai_max_tokens: int = 700
    ai_context_messages: int = 14

    site_url: str = "https://bilal-al-harbawi-sj.app.pally.site"
    site_sync_interval_minutes: int = 30

    bot_enabled: bool = True
    rate_limit_messages: int = 20
    rate_limit_window_seconds: int = 60
    order_cooldown_seconds: int = 30

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    snapshot_path: str = str(BASE_DIR / "data" / "site_snapshot.json")

    @property
    def admin_id_list(self) -> list[int]:
        out = []
        for part in self.admin_ids.replace(" ", "").split(","):
            if part.isdigit():
                out.append(int(part))
        return out

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgres")

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
