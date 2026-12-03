from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Smart Description API"
    cors_origins: list[str] = ["http://localhost:4173", "http://localhost:5173"]
    qdrant_url: str = "http://localhost:6333"
    data_dir: Path = Path(__file__).resolve().parents[4] / "data"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
