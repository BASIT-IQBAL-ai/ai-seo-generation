"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # OpenAI Configuration
    openai_api_key: str = "sk-your-openai-api-key"
    openai_model: str = "gpt-4o"
    openai_temperature: float = 0.7

    # SerpAPI Configuration
    serpapi_api_key: str = "your-serpapi-key"
    serpapi_base_url: str = "https://serpapi.com/search"

    # Database Configuration (optional - uses in-memory by default)
    database_url: str = ""
    use_database: bool = False

    # Application Settings
    app_env: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    # SEO Settings
    default_word_count: int = 1500
    max_revisions: int = 2
    seo_score_threshold: float = 70.0

    # API Settings
    api_v1_prefix: str = "/api/v1"

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
