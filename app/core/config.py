"""
Configuration management for Finny backend.
Loads environment variables and provides typed settings.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """

    # Supabase Configuration
    supabase_url: str
    supabase_key: str
    supabase_service_key: Optional[str] = None

    # OpenAI API Configuration
    openai_api_key: str

    # Application Configuration
    app_env: str = "development"
    app_port: int = 8000
    log_level: str = "INFO"

    # JWT Configuration
    jwt_secret: str = "your-secret-key-change-in-production-use-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"
    jwt_expiration_days: int = 7

    # OpenAI Model Configuration
    openai_model: str = "gpt-4o"  # GPT-4 Omni - best for function calling and intelligence
    openai_max_tokens: int = 2048  # Increased for better responses
    openai_temperature: float = 0.7

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance (singleton pattern).
    This ensures environment variables are loaded only once.
    """
    return Settings()


# Export convenience instance
settings = get_settings()
