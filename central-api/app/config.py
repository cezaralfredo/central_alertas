from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
LOCAL_ENV = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_ENV), str(LOCAL_ENV)),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    central_host: str = "0.0.0.0"
    central_port: int = 8000
    secret_key: str = "dev-secret-qos-tec-fortaleza"
    database_url: str = "sqlite:///./qostec_noc.db"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    require_auth: bool = True
    default_admin_username: str = "admin"
    default_admin_password: str = "qos@2026"
    watchdog_timeout_seconds: int = 180
    watchdog_interval_seconds: int = 60

    # Primary LLM configuration
    llm_provider: str = "openrouter"
    llm_api_key: str = ""
    llm_model: str = "meta-llama/llama-3.3-70b-instruct"
    llm_base_url: str = ""

    # Optional fallback LLM configuration
    llm_fallback_provider: str = ""
    llm_fallback_api_key: str = ""
    llm_fallback_model: str = ""
    llm_fallback_base_url: str = ""

    # Telegram Bot
    telegram_bot_token: str = ""
    telegram_allowed_chat_ids: str = ""

    # Embedded WAHA (WhatsApp HTTP API) & TypeSafe JEV
    waha_base_url: str = "http://waha:3000"
    waha_api_key: str = "qos-waha-internal-2026"
    waha_default_session: str = "default"
    typesafe_api_key: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowed_telegram_chats(self) -> List[str]:
        return [c.strip() for c in self.telegram_allowed_chat_ids.split(",") if c.strip()]


settings = Settings()
