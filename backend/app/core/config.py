from functools import lru_cache

from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    public_base_url: str = "http://localhost:8000"
    backend_cors_origins: str = "http://localhost:5173"

    openai_api_key: str | None = None
    translation_model: str = "gpt-4o"
    summary_model: str = "gpt-4o"

    stt_provider: str = "mock"
    whisper_model: str = "large-v3"
    openai_transcribe_model: str = "gpt-4o-transcribe"

    diarization_provider: str = "mock"
    pyannote_auth_token: str | None = None

    database_url: str | None = None

    s3_bucket: str | None = None
    aws_region: str = "us-east-1"
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]

    @property
    def public_ws_base_url(self) -> str:
        if self.public_base_url.startswith("https://"):
            return "wss://" + self.public_base_url.removeprefix("https://")
        if self.public_base_url.startswith("http://"):
            return "ws://" + self.public_base_url.removeprefix("http://")
        return self.public_base_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
