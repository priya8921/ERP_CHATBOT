"""
Application configuration.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional

from .cache_config import CacheConfig


def _find_env_file() -> str:
    """Find .env file in common locations. Returns empty string if not found."""
    # Try multiple possible locations
    possible_paths = [
        Path(".env"),  # Current directory (works in Docker if mounted at /app/.env)
        Path(__file__).parent.parent.parent / ".env",  # backend/.env (local dev)
        Path(__file__).parent.parent.parent.parent / "backend" / ".env",  # From project root
    ]
    
    for env_path in possible_paths:
        try:
            if env_path.exists() and env_path.is_file():
                return str(env_path.resolve())
        except (OSError, ValueError):
            continue
    
    # If not found, return empty string
    # Pydantic will then rely on environment variables (which are loaded by docker-compose env_file)
    return ""


class Settings(BaseSettings):
    """Application settings."""
    
    # Application
    app_name: str = "Procurement Chatbot"
    debug: bool = False
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # LLM
    openai_api_key: str = Field(default="", env="OPENAI_API_KEY", validation_alias="OPENAI_API_KEY")
    llm_model: str = Field(default="gpt-4", env="LLM_MODEL")
    embedding_model: str = Field(default="text-embedding-3-small", env="EMBEDDING_MODEL")
    
    # OpenAI Model Selection
    openai_sql_model: str = Field(default="gpt-4o", env="OPENAI_SQL_MODEL")
    openai_format_model: str = Field(default="gpt-4o-mini", env="OPENAI_FORMAT_MODEL")
    
    # Database
    database_url: str = ""
    database_host: Optional[str] = Field(default=None, env="DATABASE_HOST")
    database_port: Optional[int] = Field(default=5432, env="DATABASE_PORT")
    database_name: Optional[str] = Field(default="procurement_db", env="DATABASE_NAME")
    database_user: Optional[str] = Field(default="procurement_user", env="DATABASE_USER")
    database_password: Optional[str] = Field(default="procurement_pass", env="DATABASE_PASSWORD")
    
    # Vanna Configuration
    vanna_chromadb_path: Optional[str] = Field(default=None, env="VANNA_CHROMADB_PATH")
    openai_model: Optional[str] = Field(default="gpt-4", env="OPENAI_MODEL")
    
    # Cache (uses CacheConfig)
    cache: Optional[CacheConfig] = None
    
    model_config = {
        # In Docker: env_file directive loads vars into environment automatically
        # For local dev: try to find .env file, but environment variables take priority
        "env_file": _find_env_file(),
        "case_sensitive": False,
        "extra": "ignore"  # Ignore extra fields from environment variables
    }


def get_settings() -> Settings:
    """Get application settings."""
    settings = Settings()
    settings.cache = CacheConfig()
    
    # Debug: Log if API key is loaded (without exposing the key)
    if settings.openai_api_key:
        import structlog
        logger = structlog.get_logger(__name__)
        logger.info("openai_api_key_loaded", key_length=len(settings.openai_api_key), key_prefix=settings.openai_api_key[:7] + "..." if len(settings.openai_api_key) > 7 else "too_short")
    else:
        import structlog
        logger = structlog.get_logger(__name__)
        logger.warning("openai_api_key_not_loaded", 
                     env_var_exists="OPENAI_API_KEY" in os.environ,
                     env_var_length=len(os.environ.get("OPENAI_API_KEY", "")) if "OPENAI_API_KEY" in os.environ else 0)
    
    return settings

