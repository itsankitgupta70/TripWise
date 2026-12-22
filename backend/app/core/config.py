"""Centralized environment-driven configuration via Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "TripWise AI Backend"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # Explicit CORS origins (never wildcard in production)
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database
    database_url: str = Field(
        default="postgresql+psycopg://tripwise:tripwise_local_dev@localhost:5432/tripwise",
        description="SQLAlchemy PostgreSQL connection URI using psycopg v3 driver.",
    )

    # Locked project defaults (Phase 01.2)
    default_currency: str = Field(default="INR", min_length=3, max_length=3)
    default_contingency_percent: int = Field(default=5, ge=0, le=25)

    # LLM provider chain (config fields only — no LLM calls in Phase 05)
    llm_provider_order: str = "groq,gemini,openrouter,nvidia_nim"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    openrouter_api_key: str = ""
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    nvidia_nim_api_key: str = ""
    nvidia_nim_model: str = "meta/llama-3.1-70b-instruct"

    # Embedding provider configuration (approved Phase 01.2)
    embedding_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    embedding_model: str = "nomic-embed-text"
    embedding_dim: int = Field(default=768, ge=1)

    # Optional external APIs (future phases)
    tavily_api_key: str = ""
    pexels_api_key: str = ""

    @field_validator("default_currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("embedding_dim")
    @classmethod
    def validate_embedding_dim(cls, value: int) -> int:
        if value != 768:
            raise ValueError(
                "EMBEDDING_DIM must match approved schema vector(768) "
                "until a new Alembic migration alters the column."
            )
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def provider_priority_list(self) -> list[str]:
        return [p.strip().lower() for p in self.llm_provider_order.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
