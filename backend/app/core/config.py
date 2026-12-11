"""
Application configuration.

All settings come from environment variables (or backend/.env for local dev).
Field names map to env vars case-insensitively, e.g. `openai_api_key` <- OPENAI_API_KEY.
"""
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

import structlog
from pydantic_settings import BaseSettings

from .cache_config import CacheConfig

logger = structlog.get_logger(__name__)


def _find_env_file() -> str:
    """Find a .env file for local dev. Returns "" when none exists (Docker passes real env vars)."""
    candidates = [
        Path(".env"),                                   # cwd (Docker mounts /app/.env)
        Path(__file__).resolve().parents[2] / ".env",   # backend/.env
    ]
    for path in candidates:
        if path.is_file():
            return str(path.resolve())
    return ""


class Settings(BaseSettings):
    """Application settings."""

    app_name: str = "Procurement Chatbot"
    debug: bool = False
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # LLM
    openai_api_key: str = ""
    openai_sql_model: str = "gpt-4o"
    openai_format_model: str = "gpt-4o-mini"
    openai_model: str = "gpt-4"                 # model Vanna uses (OPENAI_MODEL)
    embedding_model: str = "text-embedding-3-small"

    # Database. DATABASE_URL wins; the parts are only used to build a URL when it is unset.
    database_url: str = ""
    database_host: str = "postgres"
    database_port: int = 5432
    database_name: str = "procurement_db"
    database_user: str = "procurement_user"
    database_password: str = "procurement_pass"
    # Hard cap for any LLM-generated query, in milliseconds
    sql_statement_timeout_ms: int = 20000

    # Vanna
    vanna_chromadb_path: Optional[str] = None

    # HTTP / auth
    cors_origins: str = "http://localhost:3001,http://127.0.0.1:3001"
    cookie_secure: bool = False                 # set true when served over HTTPS
    session_expiry_hours: int = 24

    # Dashboard: the seeded demo data covers 2025
    dashboard_year: int = 2025

    model_config = {
        "env_file": _find_env_file(),
        "case_sensitive": False,
        "extra": "ignore",
    }

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql://{self.database_user}:{self.database_password}"
            f"@{self.database_host}:{self.database_port}/{self.database_name}"
        )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip() and o.strip() != "*"]

    @property
    def cache(self) -> CacheConfig:
        return CacheConfig()


@lru_cache
def get_settings() -> Settings:
    """Load settings once per process."""
    settings = Settings()
    if settings.openai_api_key:
        logger.info("openai_api_key_loaded", key_length=len(settings.openai_api_key))
    else:
        logger.warning("openai_api_key_not_loaded")
    return settings
