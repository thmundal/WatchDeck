from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "watchdeck"
    host: str = "127.0.0.1"
    port: int = 8420
    default_region: str = "NO"
    tmdb_api_key: str = ""
    db_path: Path = BACKEND_DIR / "watchdeck.db"
    frontend_dist: Path = REPO_DIR / "frontend" / "dist"
    plugins_dir: Path = BACKEND_DIR / "plugins"
    cache_ttl_seconds: int = 6 * 60 * 60
    http_timeout_seconds: float = 15.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
