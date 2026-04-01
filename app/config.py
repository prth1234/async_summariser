from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: Literal["development", "staging", "production"] = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_workers: int = 4
    secret_key: str = Field(min_length=16)

    database_url: str
    sync_database_url: str

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    cache_ttl_seconds: int = 86_400

    llm_provider: Literal["openai", "ollama"] = "openai"

    openai_api_key: str = "sk-placeholder"
    openai_model: str = "gpt-4o-mini"
    openai_max_tokens: int = 1024
    openai_temperature: float = 0.3
    llm_request_timeout_seconds: int = 60

    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2"

    fetcher_timeout_seconds: int = 15
    fetcher_max_content_bytes: int = 2 * 1024 * 1024
    max_text_input_chars: int = 50_000

    celery_worker_concurrency: int = 4
    celery_task_soft_time_limit: int = 90
    celery_task_time_limit: int = 120

    @field_validator("openai_temperature")
    @classmethod
    def _validate_temperature(cls, v: float) -> float:
        if not 0.0 <= v <= 2.0:
            raise ValueError("openai_temperature must be between 0.0 and 2.0")
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings: Settings = get_settings()
