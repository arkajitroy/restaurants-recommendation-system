"""Typed application settings. Every external key is optional at import time so
the app can start (and serve /health) without a fully populated .env; missing
credentials only fail the request that actually needs them.
"""

from __future__ import annotations

import time
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App
    app_name: str = "Restaurant Recommender API"
    app_version: str = "0.1.0"
    environment: Literal["local", "test", "production"] = "local"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173"
    request_timeout_seconds: float = Field(default=20.0, gt=0)
    max_query_length: int = Field(default=300, ge=10, le=1000)

    # Groq
    groq_api_key: SecretStr | None = None
    groq_model_synth: str = "llama-3.3-70b-versatile"
    groq_model_fast: str = "llama-3.1-8b-instant"
    groq_timeout_seconds: float = Field(default=20.0, gt=0)
    groq_max_retries: int = Field(default=2, ge=0, le=5)
    groq_synth_max_tokens: int = Field(default=1200, ge=128, le=8192)

    # Tavily
    tavily_api_key: SecretStr | None = None
    tavily_monthly_credit_cap: int = Field(default=900, ge=0)
    tavily_search_depth: Literal["basic", "advanced"] = "basic"
    tavily_max_results: int = Field(default=8, ge=1, le=20)

    # Pinecone
    pinecone_api_key: SecretStr | None = None
    pinecone_index: str = "restaurants"
    pinecone_namespace: str = "default"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"

    # Embeddings / retrieval
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = Field(default=384, ge=1)
    preload_embedding_model: bool = True
    cache_ttl_days: int = Field(default=7, ge=1, le=365)
    min_similarity: float = Field(default=0.35, ge=0.0, le=1.0)
    min_good_hits: int = Field(default=3, ge=1, le=50)
    context_limit: int = Field(default=6, ge=1, le=20)
    retrieval_top_k: int = Field(default=15, ge=1, le=100)

    # Feature flags (Phase 3)
    enable_scraper: bool = False

    @field_validator("log_level")
    @classmethod
    def _normalise_log_level(cls, value: str) -> str:
        level = value.upper()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if level not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {sorted(allowed)}")
        return level

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def json_logs(self) -> bool:
        return self.environment == "production"

    def freshness_cutoff(self) -> int:
        """Unix timestamp before which records are considered stale."""
        return int(time.time()) - self.cache_ttl_days * 86_400

    def missing_credentials(self) -> list[str]:
        missing: list[str] = []
        if self.groq_api_key is None:
            missing.append("GROQ_API_KEY")
        if self.tavily_api_key is None:
            missing.append("TAVILY_API_KEY")
        if self.pinecone_api_key is None:
            missing.append("PINECONE_API_KEY")
        return missing


@lru_cache
def get_settings() -> Settings:
    return Settings()
