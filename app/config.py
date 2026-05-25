from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

_settings_cache: "Settings | None" = None
_settings_mtime: float | None = None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
    )

    app_name: str = "Restoran Rezervasyon Asistanı"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = False

    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_api_version: str = "v21.0"

    openai_api_key: str = ""
    llm_model: str = "openai:gpt-4o-mini"

    @property
    def whatsapp_configured(self) -> bool:
        return bool(self.whatsapp_access_token and self.whatsapp_phone_number_id)

    @property
    def llm_configured(self) -> bool:
        return bool(self.openai_api_key)


def get_settings() -> Settings:
    global _settings_cache, _settings_mtime

    mtime = ENV_FILE.stat().st_mtime if ENV_FILE.exists() else 0.0
    if _settings_cache is None or _settings_mtime != mtime:
        _settings_cache = Settings()
        _settings_mtime = mtime

    return _settings_cache


settings = get_settings()
