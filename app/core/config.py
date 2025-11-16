# app/core/config.py
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from app.core.constants.config import ConfigValue


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ConfigValue.ENV_FILE, extra="ignore")
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"
    
    # JWT
    JWT_SECRET: str = "change-this-secret-key-in-production-min-32-chars"
    JWT_ALGORITHM: str = ConfigValue.JWT_ALGORITHM_HS256
    JWT_EXPIRATION_MINUTES: int = 30
    
    # App
    DEBUG: bool = False
    PROJECT_NAME: str = "FastAPI Test"
    VERSION: str = "1.0.0"
    
    # CORS
    CORS_ORIGINS: list[str] = ["*"]
    
    # Logging
    LOG_LEVEL: str = ConfigValue.LOG_LEVEL_INFO
    
    # Pagination
    PAGINATION_MAX_LIMIT: int = 100


@lru_cache
def get_settings() -> Settings:
    return Settings()

