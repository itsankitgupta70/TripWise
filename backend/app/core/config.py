"""Centralized environment-driven configuration via Pydantic Settings."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET_KEY = "change-me-in-production-use-secure-random-key"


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

    # Authentication & Security
    jwt_secret_key: str = Field(
        default=DEFAULT_JWT_SECRET_KEY,
        description=(
            "JWT signing secret; staging and production require a non-default value "
            "of at least 32 bytes."
        ),
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=15, ge=1, le=60)
    refresh_token_expire_days: int = Field(default=30, ge=1, le=90)
    guest_session_expire_days: int = Field(default=7, ge=1, le=30)
    csrf_token_expire_hours: int = Field(default=24, ge=1, le=168)
    password_min_length: int = Field(default=8, ge=8, le=128)
    password_require_uppercase: bool = True
    password_require_lowercase: bool = True
    password_require_digit: bool = True
    password_require_special: bool = False
    login_rate_limit_per_minute: int = Field(default=10, ge=1, le=100)
    registration_rate_limit_per_hour: int = Field(default=5, ge=1, le=50)

    # LLM provider chain (single-key OR multi-key comma list OR numbered _1, _2, ...)
    llm_provider_order: str = "cloudflare,groq,gemini,openrouter,nvidia_nim,cohere,sambanova,bytez,huggingface"
    groq_api_key: str = ""
    groq_api_keys: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    gemini_api_key: str = ""
    gemini_api_keys: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    openrouter_api_key: str = ""
    openrouter_api_keys: str = ""
    openrouter_model: str = "openrouter/free"
    nvidia_nim_api_key: str = ""
    nvidia_nim_api_keys: str = ""
    nvidia_nim_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    cloudflare_account_id: str = ""
    cloudflare_api_token: str = ""
    cloudflare_api_tokens: str = ""
    cloudflare_model: str = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    sambanova_enabled: bool = True
    sambanova_api_key: str = ""
    sambanova_api_keys: str = ""
    sambanova_base_url: str = "https://api.sambanova.ai/v1"
    sambanova_model: str = "gpt-oss-120b"
    cohere_enabled: bool = True
    cohere_api_key: str = ""
    cohere_api_keys: str = ""
    cohere_base_url: str = "https://api.cohere.com/compatibility/v1"
    cohere_model: str = "command-a-03-2025"
    bytez_enabled: bool = True
    bytez_api_key: str = ""
    bytez_api_keys: str = ""
    bytez_base_url: str = "https://api.bytez.com/models/v2/openai/v1"
    bytez_model: str = "Qwen/Qwen2.5-7B-Instruct"
    hf_token: str = ""
    hf_tokens: str = ""
    hf_model: str = "openai/gpt-oss-120b"
    hf_provider: str = "auto"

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

    @model_validator(mode="after")
    def validate_jwt_secret_key(self) -> "Settings":
        if self.app_env in {"staging", "production"}:
            secret = self.jwt_secret_key.strip()
            if secret == DEFAULT_JWT_SECRET_KEY or len(secret.encode("utf-8")) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY must be a non-default secret of at least 32 bytes "
                    "in staging and production."
                )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def provider_priority_list(self) -> list[str]:
        return [p.strip().lower() for p in self.llm_provider_order.split(",") if p.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def secure_cookies(self) -> bool:
        return self.is_production

    def get_provider_key_entries(self, provider: str) -> list[tuple[str, str]]:
        """Collect `(key, source)` pairs for a provider (deduplicated, deterministic order).

        Sources: `"csv"`, `"numbered"`, or `"single"`.
        """
        name = provider.strip().lower()
        single_map = {
            "groq": (self.groq_api_key, self.groq_api_keys, "GROQ_API_KEY_"),
            "gemini": (self.gemini_api_key, self.gemini_api_keys, "GEMINI_API_KEY_"),
            "openrouter": (self.openrouter_api_key, self.openrouter_api_keys, "OPENROUTER_API_KEY_"),
            "nvidia_nim": (self.nvidia_nim_api_key, self.nvidia_nim_api_keys, "NVIDIA_NIM_API_KEY_"),
            "cloudflare": (self.cloudflare_api_token, self.cloudflare_api_tokens, "CLOUDFLARE_API_TOKEN_"),
            "sambanova": (self.sambanova_api_key, self.sambanova_api_keys, "SAMBANOVA_API_KEY_"),
            "cohere": (self.cohere_api_key, self.cohere_api_keys, "COHERE_API_KEY_"),
            "bytez": (self.bytez_api_key, self.bytez_api_keys, "BYTEZ_API_KEY_"),
            "huggingface": (self.hf_token, self.hf_tokens, "HF_TOKEN_"),
        }
        if name not in single_map:
            return []
        single_key, csv_keys, prefix = single_map[name]
        collected: list[tuple[str, str]] = []
        seen: set[str] = set()

        _PLACEHOLDERS = {
            "key1", "key2", "key3", "key4", "key5",
            "your_api_key", "your-api-key", "your_api_token", "replace_me", "placeholder",
        }

        def _add(raw: str, source: str) -> None:
            clean = raw.strip()
            if clean and clean.lower() not in _PLACEHOLDERS and clean not in seen:
                seen.add(clean)
                collected.append((clean, source))

        # 1. Comma-separated list
        for part in (csv_keys or "").split(","):
            _add(part, "csv")

        # 2. Numbered keys from process env & `.env`
        numbered: list[tuple[int, str]] = []
        for k, v in os.environ.items():
            if k.upper().startswith(prefix) and v.strip():
                suffix = k[len(prefix) :]
                if suffix.isdigit():
                    numbered.append((int(suffix), v.strip()))

        env_file = self.model_config.get("env_file")
        if env_file and isinstance(env_file, (str, Path)) and Path(env_file).is_file():
            for line in Path(env_file).read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                ek, ev = stripped.split("=", 1)
                ek_up = ek.strip().upper()
                if ek_up.startswith(prefix) and ev.strip():
                    suffix = ek_up[len(prefix) :]
                    if suffix.isdigit():
                        numbered.append((int(suffix), ev.strip()))

        for _, val in sorted(numbered, key=lambda pair: pair[0]):
            _add(val, "numbered")

        # 3. Backward-compatible single key
        _add(single_key or "", "single")

        return collected

    def get_provider_keys(self, provider: str) -> list[str]:
        """Collect all configured keys for a provider (deduplicated, order preserved)."""
        return [key for key, _ in self.get_provider_key_entries(provider)]

    def get_cloudflare_account_for_token(self, token: str) -> str:
        """Resolve the Cloudflare Account ID paired with a specific API token.

        Supports `CLOUDFLARE_ACCOUNT_ID_N` + `CLOUDFLARE_API_TOKEN_N` pairs (env or `.env`),
        falling back to default `CLOUDFLARE_ACCOUNT_ID`.
        """
        clean_tok = (token or "").strip()
        if not clean_tok:
            return (self.cloudflare_account_id or "").strip()

        raw_vars: dict[str, str] = {}
        env_file = self.model_config.get("env_file")
        if env_file and isinstance(env_file, (str, Path)) and Path(env_file).is_file():
            for line in Path(env_file).read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                ek, ev = stripped.split("=", 1)
                raw_vars[ek.strip().upper()] = ev.strip()
        for k, v in os.environ.items():
            raw_vars[k.upper()] = v.strip()

        for k, v in raw_vars.items():
            if k.startswith("CLOUDFLARE_API_TOKEN_") and v == clean_tok:
                suffix = k[len("CLOUDFLARE_API_TOKEN_") :]
                if suffix.isdigit():
                    acct = raw_vars.get(f"CLOUDFLARE_ACCOUNT_ID_{suffix}", "").strip()
                    if acct:
                        return acct

        return (self.cloudflare_account_id or "").strip()


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
